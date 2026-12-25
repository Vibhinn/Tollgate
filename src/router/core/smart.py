from __future__ import annotations

from typing import TYPE_CHECKING

from src.utils.config import ROUTING_TABLE

if TYPE_CHECKING:
    from src.llm import LLMRepositoryFactory
    from src.app.ports import RankingRepositoryInterface

CATEGORY_MODEL_PREFERENCE = {
    "SIMPLE": ["claude-haiku-5-5", "gemini-helium", "gpt-6-luna"],
    "CODE": ["claude-sonnet-5-6", "gpt-6.2-sol", "gemini-4-hydrogen"],
    "REASONING": ["claude-fable-5-2", "gemini-4-carbon", "gpt-6.2-sol"],
    "CREATIVE": ["claude-opus-5-6", "gpt-6.2-sol", "gemini-4-neon"],
}


async def resolve_smart_model(
    category: str, llm_repo_factory: LLMRepositoryFactory, ranking_repo: RankingRepositoryInterface
) -> str | None:
    configured_models = [
        model_name for model_name in CATEGORY_MODEL_PREFERENCE.get(category, [])
        if model_name in ROUTING_TABLE and llm_repo_factory.get_repo(ROUTING_TABLE[model_name]["provider"]) is not None
    ]

    available_models = await ranking_repo.filter_available(configured_models)
    return available_models[0] if available_models else None
