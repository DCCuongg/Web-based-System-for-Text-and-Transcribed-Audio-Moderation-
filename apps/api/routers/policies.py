from fastapi import APIRouter
from moderation_core.policies import CYBER_POLICY_REGISTRY, POLICY_VERSION
from moderation_core.strategies import STRATEGY_REGISTRY, get_strategy

from apps.api.core.config import get_settings

router = APIRouter(prefix="/api/v1/policies", tags=["Policies & Strategies"])
settings = get_settings()


@router.get("")
async def get_policies_and_strategies():
    strategies_info = []
    for name in STRATEGY_REGISTRY:
        strat = get_strategy(name)
        strategies_info.append({"name": strat.strategy_name, "prompt_version": strat.prompt_version})

    return {
        "policy_version": POLICY_VERSION,
        "default_model": settings.DEFAULT_MODERATION_MODEL,
        "fallback_model": settings.FALLBACK_MODERATION_MODEL,
        "strategies": strategies_info,
        "policies": CYBER_POLICY_REGISTRY,
    }