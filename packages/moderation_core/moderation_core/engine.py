import time
import json
from typing import Optional
from openai import OpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from moderation_core.schemas import ContentPayload, ModerationResult, ViolationSeverity
from moderation_core.strategies.base import BasePromptStrategy
from moderation_core.strategies.cot import ChainOfThoughtStrategy


class ModerationEngine:
    """Engine điều phối phân tích, gọi LLM và xác thực JSON schema."""

    def __init__(
        self,
        strategy: Optional[BasePromptStrategy] = None,
        model_name: str = "gpt-4o-mini",
        client: Optional[OpenAI] = None
    ):
        self.strategy = strategy or ChainOfThoughtStrategy()
        self.model_name = model_name
        self.client = client or OpenAI()

    def set_strategy(self, strategy: BasePromptStrategy):
        self.strategy = strategy

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=6))
    def evaluate(self, payload: ContentPayload) -> ModerationResult:
        start_time = time.perf_counter()
        
        system_prompt = self.strategy.build_system_prompt()
        user_prompt = self.strategy.build_user_prompt(payload)

        response = self.client.chat.completions.create(
            model=self.model_name,
            response_format={"type": "json_object"},
            temperature=0.1,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
        )

        elapsed_ms = (time.perf_counter() - start_time) * 1000
        raw_content = response.choices[0].message.content

        # Xác thực Schema đầu ra bằng Pydantic
        data = json.loads(raw_content)
        result = ModerationResult(**data)
        result.processing_time_ms = round(elapsed_ms, 2)

        # Hậu kiểm tra tính nhất quán của severity
        if result.violations and result.max_severity == ViolationSeverity.SAFE:
            if any(v.severity == ViolationSeverity.CRIMINAL for v in result.violations):
                result.max_severity = ViolationSeverity.CRIMINAL
            elif any(v.severity == ViolationSeverity.ADMINISTRATIVE for v in result.violations):
                result.max_severity = ViolationSeverity.ADMINISTRATIVE

        return result