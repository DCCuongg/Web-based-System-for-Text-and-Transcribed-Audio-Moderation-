from typing import Dict, Type
from moderation_core.strategies.base import BasePromptStrategy
from moderation_core.strategies.cot import ChainOfThoughtStrategy
from moderation_core.strategies.cot_v2 import ReasoningFirstCoTStrategy
from moderation_core.strategies.few_shot import FewShotStrategy
from moderation_core.strategies.zero_shot import ZeroShotStrategy

STRATEGY_REGISTRY: Dict[str, Type[BasePromptStrategy]] = {
    "zero_shot": ZeroShotStrategy,
    "few_shot": FewShotStrategy,
    "cot": ChainOfThoughtStrategy,
    "cot_v2": ReasoningFirstCoTStrategy,
}


def get_strategy(strategy_name: str) -> BasePromptStrategy:
    cls = STRATEGY_REGISTRY.get(strategy_name.lower())
    if not cls:
        raise ValueError(
            f"Chiến lược '{strategy_name}' không hỗ trợ. Các lựa chọn hợp lệ: {list(STRATEGY_REGISTRY.keys())}"
        )
    return cls()


__all__ = [
    "BasePromptStrategy",
    "ZeroShotStrategy",
    "FewShotStrategy",
    "ChainOfThoughtStrategy",
    "ReasoningFirstCoTStrategy",
    "STRATEGY_REGISTRY",
    "get_strategy",
]
