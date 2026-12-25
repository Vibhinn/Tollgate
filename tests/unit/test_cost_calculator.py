from unittest.mock import AsyncMock, MagicMock

from src.router.core.cost import get_cheapest_model


def make_factory(configured_providers):
    factory = MagicMock()
    factory.get_repo = lambda provider: object() if provider in configured_providers else None
    return factory


def make_ranking_repo(unavailable=frozenset()):
    ranking_repo = AsyncMock()
    ranking_repo.filter_available.side_effect = lambda model_names: [m for m in model_names if m not in unavailable]
    return ranking_repo


async def test_picks_cheapest_by_average_of_input_and_output_price():
    factory = make_factory({"openai", "anthropic", "gemini"})

    result = await get_cheapest_model(factory, make_ranking_repo())

    # gpt-6-luna: (0.10 + 0.40) / 2 = 0.25, cheapest in PRICING_TABLE
    assert result == "gpt-6-luna"


async def test_among_gemini_models_helium_is_cheapest():
    factory = make_factory({"gemini"})

    result = await get_cheapest_model(factory, make_ranking_repo())

    # gemini-helium (0.30 + 1.50) / 2 = 0.90, cheapest Gemini model
    assert result == "gemini-helium"


async def test_only_considers_configured_providers():
    factory = make_factory({"anthropic"})

    result = await get_cheapest_model(factory, make_ranking_repo())

    # cheapest Anthropic model by (input+output)/2 is claude-haiku-5-5: (0.10+0.50)/2 = 0.30
    assert result == "claude-haiku-5-5"


async def test_returns_none_when_no_provider_is_configured():
    factory = make_factory(set())

    result = await get_cheapest_model(factory, make_ranking_repo())

    assert result is None


async def test_excludes_models_marked_unavailable():
    factory = make_factory({"gemini"})

    result = await get_cheapest_model(factory, make_ranking_repo(unavailable={"gemini-helium"}))

    # next cheapest after gemini-helium is excluded: gemini-3.5-flash-lite (1.40)
    assert result == "gemini-3.5-flash-lite"


async def test_returns_none_when_every_configured_model_is_unavailable():
    factory = make_factory({"gemini"})
    all_gemini = {"gemini-4-neon", "gemini-4-hydrogen", "gemini-4-carbon", "gemini-helium", "gemini-3.5-flash-lite"}

    result = await get_cheapest_model(factory, make_ranking_repo(unavailable=all_gemini))

    assert result is None
