import json
import os
import re
import time
from typing import Any, Dict, Optional, Tuple

import tiktoken
from tenacity import retry, stop_after_attempt, wait_exponential
from openai import BadRequestError, OpenAI
from moderation_core.policies.cyber_laws import POLICY_VERSION
from moderation_core.schemas import (
    ContentPayload,
    ModerationResult,
    SuggestedAction,
    TokenUsage,
    ViolationSeverity,
)
from moderation_core.strategies.base import BasePromptStrategy
from moderation_core.strategies.cot import ChainOfThoughtStrategy

# Bảng giá tham chiếu (USD / 1M tokens) phục vụ ước tính chi phí benchmark
MODEL_PRICING_PER_1M: Dict[str, Tuple[float, float]] = {
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4o": (2.50, 10.00),
    "gpt-4.1-mini": (0.40, 1.60),
    "gpt-4.1-nano": (0.10, 0.40),
    "gemini-2.5-flash": (0.15, 0.60),
    "gemini-2.0-flash": (0.10, 0.40),
    "gemini-1.5-flash": (0.075, 0.30),
}

GEMINI_OPENAI_COMPAT_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"


def _estimate_tokens_fallback(text: str) -> int:
    try:
        enc = tiktoken.get_encoding("cl100k_base")
        return len(enc.encode(text))
    except Exception:
        return max(1, len(text) // 4)


def _calculate_cost_usd(model_name: str, prompt_tokens: int, completion_tokens: int) -> float:
    model_key = model_name.lower()
    in_price, out_price = (0.15, 0.60)
    for prefix, prices in MODEL_PRICING_PER_1M.items():
        if model_key.startswith(prefix):
            in_price, out_price = prices
            break
    cost = (prompt_tokens / 1_000_000) * in_price + (completion_tokens / 1_000_000) * out_price
    return round(cost, 8)


def _extract_json_object(raw_text: str) -> Dict[str, Any]:
    """Trích xuất an toàn JSON ngay cả khi mô hình bọc trong markdown ```json."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return json.loads(cleaned)


class ModerationEngine:
    """Engine điều phối đa nhà cung cấp LLM (OpenAI & Gemini), thống kê token và hậu kiểm JSON."""

    def __init__(
        self,
        strategy: Optional[BasePromptStrategy] = None,
        model_name: str = "gpt-4o-mini",
        fallback_model: Optional[str] = None,
        client: Optional[Any] = None,
        gemini_client: Optional[Any] = None,
    ):
        self.strategy = strategy or ChainOfThoughtStrategy()
        self.model_name = model_name
        self.fallback_model = fallback_model
        self._openai_client = client
        self._gemini_client = gemini_client

    def set_strategy(self, strategy: BasePromptStrategy):
        self.strategy = strategy

    def _get_client_for_model(self, model_name: str) -> OpenAI:
        # Nếu đã cấu hình OPENAI_BASE_URL (ví dụ 9Router: http://localhost:20128/v1),
        # định tuyến TẤT CẢ model (bao gồm cả gemini-*) qua cổng này.
        if os.getenv("OPENAI_BASE_URL"):
            if self._openai_client is None:
                self._openai_client = OpenAI()  # Tự đọc OPENAI_API_KEY & OPENAI_BASE_URL
            return self._openai_client

        if model_name.lower().startswith("gemini"):
            if self._gemini_client is not None:
                return self._gemini_client
            gemini_key = os.getenv("GEMINI_API_KEY")
            if not gemini_key:
                raise ValueError("Thiếu biến môi trường GEMINI_API_KEY để gọi mô hình Gemini.")
            self._gemini_client = OpenAI(
                api_key=gemini_key,
                base_url=GEMINI_OPENAI_COMPAT_BASE_URL,
            )
            return self._gemini_client

        if self._openai_client is None:
            self._openai_client = OpenAI()
        return self._openai_client

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=6), reraise=True)
    def _call_llm(self, model_name: str, system_prompt: str, user_prompt: str) -> Tuple[str, int, int]:
        client = self._get_client_for_model(model_name)
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        try:
            response = client.chat.completions.create(
                model=model_name,
                response_format={"type": "json_object"},
                temperature=0.1,
                messages=messages,
            )
        except BadRequestError:
            # Fallback cho các provider/combo sau 9Router không hỗ trợ response_format
            response = client.chat.completions.create(
                model=model_name,
                temperature=0.1,
                messages=messages,
            )

        raw_content = response.choices[0].message.content or "{}"

        usage = getattr(response, "usage", None)
        if usage is not None:
            prompt_tokens = getattr(usage, "prompt_tokens", 0) or 0
            completion_tokens = getattr(usage, "completion_tokens", 0) or 0
        else:
            prompt_tokens = _estimate_tokens_fallback(system_prompt + user_prompt)
            completion_tokens = _estimate_tokens_fallback(raw_content)

        return raw_content, prompt_tokens, completion_tokens

    def _reconcile_result(self, result: ModerationResult) -> ModerationResult:
        """Hậu kiểm tất định đảm bảo không tự mâu thuẫn giữa violations, severity và action."""
        if not result.violations:
            result.is_violation = False
            result.max_severity = ViolationSeverity.SAFE
            if result.suggested_action not in (
                SuggestedAction.ALLOW.value,
                SuggestedAction.AGE_GATE_18.value,
            ):
                result.suggested_action = SuggestedAction.ALLOW.value
            return result

        result.is_violation = True
        if any(v.severity == ViolationSeverity.CRIMINAL for v in result.violations):
            result.max_severity = ViolationSeverity.CRIMINAL
            if result.suggested_action == SuggestedAction.ALLOW.value:
                result.suggested_action = SuggestedAction.BLOCK_AND_REPORT.value
        elif any(v.severity == ViolationSeverity.ADMINISTRATIVE for v in result.violations):
            result.max_severity = ViolationSeverity.ADMINISTRATIVE
            if result.suggested_action == SuggestedAction.ALLOW.value:
                result.suggested_action = SuggestedAction.WARNING_BANNER.value

        return result

    def evaluate(self, payload: ContentPayload) -> ModerationResult:
        start_time = time.perf_counter()

        system_prompt = self.strategy.build_system_prompt()
        user_prompt = self.strategy.build_user_prompt(payload)

        active_model = self.model_name
        try:
            raw_content, prompt_tokens, completion_tokens = self._call_llm(
                active_model, system_prompt, user_prompt
            )
        except Exception:
            if not self.fallback_model or self.fallback_model == active_model:
                raise
            active_model = self.fallback_model
            raw_content, prompt_tokens, completion_tokens = self._call_llm(
                active_model, system_prompt, user_prompt
            )

        elapsed_ms = (time.perf_counter() - start_time) * 1000
        data = _extract_json_object(raw_content)

        result = ModerationResult(**data)
        result = self._reconcile_result(result)
        result.processing_time_ms = round(elapsed_ms, 2)
        result.model_used = active_model
        result.strategy_used = self.strategy.strategy_name
        result.prompt_version = self.strategy.prompt_version
        result.policy_version = POLICY_VERSION
        result.token_usage = TokenUsage(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            estimated_cost_usd=_calculate_cost_usd(active_model, prompt_tokens, completion_tokens),
        )

        return result