import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

from moderation_core.engine import ModerationEngine
from moderation_core.policies import CYBER_POLICY_REGISTRY
from moderation_core.schemas import (
    ContentPayload,
    SuggestedAction,
    ViolationCategory,
    ViolationSeverity,
)
from moderation_core.strategies import get_strategy


def _mock_openai_client(response_json: dict) -> MagicMock:
    client = MagicMock()
    completion = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(response_json, ensure_ascii=False)))],
        usage=SimpleNamespace(prompt_tokens=320, completion_tokens=95),
    )
    client.chat.completions.create.return_value = completion
    return client


def test_policy_registry_covers_all_11_categories():
    expected_flags = {c.value for c in ViolationCategory if c != ViolationCategory.SAFE}
    assert set(CYBER_POLICY_REGISTRY.keys()) == expected_flags
    for flag, rule in CYBER_POLICY_REGISTRY.items():
        assert "legal_boundary" in rule, f"Thiếu ranh giới pháp lý tại {flag}"


def test_all_strategies_build_prompts():
    payload = ContentPayload(text="Sản phẩm tốt nhất Việt Nam", context_type="ad_voiceover")
    for name in ("zero_shot", "few_shot", "cot"):
        strategy = get_strategy(name)
        assert strategy.prompt_version == "v1.0"
        assert "VIOLATION_ADMIN_ADVERTISING" in strategy.build_system_prompt()
        assert payload.text in strategy.build_user_prompt(payload)


def test_engine_deterministic_reconciliation_and_tokens():
    # Giả lập LLM trả về danh sách vi phạm hình sự nhưng lại để nhầm max_severity="SAFE" và action="ALLOW"
    inconsistent_llm_output = {
        "is_violation": False,
        "max_severity": "SAFE",
        "violations": [
            {
                "category": "CRIME_NATIONAL_SECURITY",
                "severity": "CRIMINAL",
                "legal_reference": "Điều 117 BLHS 2015",
                "flagged_snippets": ["lật đổ chính quyền"],
                "reasoning": "Kích động lật đổ",
                "confidence": 0.99,
            }
        ],
        "suggested_action": "ALLOW",
    }
    engine = ModerationEngine(
        strategy=get_strategy("cot"),
        model_name="gpt-4o-mini",
        client=_mock_openai_client(inconsistent_llm_output),
    )
    result = engine.evaluate(ContentPayload(text="test"))

    assert result.is_violation is True
    assert result.max_severity == ViolationSeverity.CRIMINAL
    assert result.suggested_action == SuggestedAction.BLOCK_AND_REPORT.value
    assert result.token_usage.total_tokens == 415
    assert result.token_usage.estimated_cost_usd > 0


def test_ground_truth_dataset_integrity():
    dataset_path = Path("benchmarks/datasets/ground_truth.json")
    data = json.loads(dataset_path.read_text(encoding="utf-8"))
    assert len(data) == 36
    valid_categories = {c.value for c in ViolationCategory}
    covered = set()
    for row in data:
        cat = row["expected"]["expected_category"]
        assert cat in valid_categories
        covered.add(cat)
    assert covered == valid_categories