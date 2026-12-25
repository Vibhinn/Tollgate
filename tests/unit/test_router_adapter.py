from unittest.mock import AsyncMock, MagicMock

import pytest

from src.app.adapters.router_adapter import RouterAdapter


@pytest.fixture
def adapter():
    job_queue_manager = AsyncMock()
    ranking_repo = AsyncMock()
    ranking_repo.filter_available.side_effect = lambda model_names: list(model_names)
    intelligence = AsyncMock()
    llm_repo_factory = MagicMock()
    return (
        RouterAdapter(job_queue_manager, ranking_repo, intelligence, llm_repo_factory),
        job_queue_manager,
        ranking_repo,
        intelligence,
        llm_repo_factory,
    )


async def test_get_best_model_maps_cheap_to_cheapest_configured_model_by_pricing(adapter, monkeypatch):
    router_adapter, _, ranking_repo, _, llm_repo_factory = adapter
    # gpt-6-luna ((0.10+0.40)/2 = 0.25) is cheapest OpenAI model
    llm_repo_factory.get_repo = lambda provider: object() if provider == "openai" else None

    result = await router_adapter.get_best_model("cheap")

    assert result == "gpt-6-luna"
    ranking_repo.get_top_available.assert_not_awaited()


async def test_get_best_model_excludes_unavailable_models_from_cheap_pricing(adapter):
    router_adapter, _, ranking_repo, _, llm_repo_factory = adapter
    llm_repo_factory.get_repo = lambda provider: object() if provider == "openai" else None
    ranking_repo.filter_available.side_effect = lambda model_names: [m for m in model_names if m != "gpt-6-luna"]

    result = await router_adapter.get_best_model("cheap")

    # gpt-6-luna is cheapest but marked unavailable, so the next cheapest OpenAI model wins
    assert result == "gpt-6.1-terra"


async def test_get_best_model_maps_fast_to_latency_ranking_of_configured_models_only(adapter):
    router_adapter, _, ranking_repo, _, llm_repo_factory = adapter
    llm_repo_factory.get_repo = lambda provider: object() if provider == "gemini" else None
    ranking_repo.get_top_available.return_value = "gemini-4-neon"

    result = await router_adapter.get_best_model("fast")

    key, candidates = ranking_repo.get_top_available.await_args.args
    assert key == "model:ranking:latency"
    assert set(candidates) == {"gemini-4-neon", "gemini-4-hydrogen", "gemini-4-carbon", "gemini-helium", "gemini-3.5-flash-lite"}
    assert result == "gemini-4-neon"


async def test_get_best_model_returns_none_for_unmapped_requirement(adapter):
    router_adapter, _, ranking_repo, _, _ = adapter

    result = await router_adapter.get_best_model("smart")

    assert result is None
    ranking_repo.get_top_available.assert_not_awaited()


async def test_mark_model_unavailable_delegates_to_ranking_repo(adapter):
    router_adapter, _, ranking_repo, _, _ = adapter

    await router_adapter.mark_model_unavailable("gpt-4o-mini", 600)

    ranking_repo.mark_unavailable.assert_awaited_once_with("gpt-4o-mini", 600)


async def test_identify_model_intelligently_resolves_the_category_to_a_configured_model(adapter):
    """Regression test: classify() returns a semantic category (e.g.
    "REASONING"), not a routable model name - identify_model_intelligently
    must translate it into a real, configured model before returning."""
    router_adapter, _, _, intelligence, llm_repo_factory = adapter
    intelligence.classify.return_value = "REASONING"
    llm_repo_factory.get_repo = lambda provider: object() if provider == "anthropic" else None

    result = await router_adapter.identify_model_intelligently("solve this equation")

    intelligence.classify.assert_awaited_once_with("solve this equation")
    assert result == "claude-fable-5-2"


async def test_identify_model_intelligently_skips_unconfigured_preferences_for_the_category(adapter):
    router_adapter, _, _, intelligence, llm_repo_factory = adapter
    intelligence.classify.return_value = "REASONING"
    # claude-fable-5-2 (anthropic) is preferred first for REASONING but isn't configured here
    llm_repo_factory.get_repo = lambda provider: object() if provider == "openai" else None

    result = await router_adapter.identify_model_intelligently("solve this equation")

    assert result == "gpt-6.2-sol"


async def test_identify_model_intelligently_skips_a_blocklisted_preference(adapter):
    router_adapter, _, ranking_repo, intelligence, llm_repo_factory = adapter
    intelligence.classify.return_value = "REASONING"
    llm_repo_factory.get_repo = lambda provider: object()
    ranking_repo.filter_available.side_effect = lambda model_names: [m for m in model_names if m != "claude-fable-5-2"]

    result = await router_adapter.identify_model_intelligently("solve this equation")

    assert result == "gemini-4-carbon"


async def test_identify_model_intelligently_returns_none_when_nothing_in_the_category_is_available(adapter):
    router_adapter, _, _, intelligence, llm_repo_factory = adapter
    intelligence.classify.return_value = "REASONING"
    llm_repo_factory.get_repo = lambda provider: None

    result = await router_adapter.identify_model_intelligently("solve this equation")

    assert result is None


async def test_add_job_to_queue_delegates_to_job_queue_manager(adapter):
    router_adapter, job_queue_manager, _, _, _ = adapter

    await router_adapter.add_job_to_queue("analytics", {"model_name": "gpt-4o"})

    job_queue_manager.create_job.assert_awaited_once_with("analytics", {"model_name": "gpt-4o"})
