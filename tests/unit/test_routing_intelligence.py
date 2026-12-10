import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

from src.app.intelligence.intelligence import (
    RoutingIntelligenceLayer,
    _CLASSIFICATION_QUESTIONS,
)


def make_laya_result(category: str):
    return {"answers": {"category": {"choice": category}}}


def make_layer(embedding_repo=None, vector_cache_repo=None, classify_response=None, classify_concurrency=1):
    # Bypass __init__ so unit tests never load the real Laya weights from disk/Hub.
    layer = RoutingIntelligenceLayer.__new__(RoutingIntelligenceLayer)
    layer.embedding_model_repo = embedding_repo or AsyncMock()
    layer.vector_cache_repo = vector_cache_repo or AsyncMock()
    layer.agent = MagicMock()
    layer._available = True
    layer._classify_semaphore = asyncio.Semaphore(classify_concurrency)
    if classify_response is not None:
        layer.agent.predict.return_value = make_laya_result(classify_response)
    return layer


async def test_classify_returns_a_cache_hit_as_the_plain_category_string():
    """classify() must hand back the category string itself - downstream
    consumers (resolve_smart_model) crash on anything else."""
    embedding_repo = AsyncMock()
    embedding_repo.create_vector_embeddings.return_value = "embedding-vector"
    vector_cache_repo = AsyncMock()
    vector_cache_repo.search.return_value = "REASONING"
    layer = make_layer(embedding_repo, vector_cache_repo)

    result = await layer.classify("solve this equation")

    assert result == "REASONING"
    layer.agent.predict.assert_not_called()


async def test_classify_returns_a_plain_string_on_a_cache_miss_and_caches_it():
    embedding_repo = AsyncMock()
    embedding_repo.create_vector_embeddings.return_value = "embedding-vector"
    vector_cache_repo = AsyncMock()
    vector_cache_repo.search.return_value = None
    layer = make_layer(embedding_repo, vector_cache_repo, classify_response="CREATIVE")

    result = await layer.classify("write me a poem")

    assert result == "CREATIVE"
    layer.agent.predict.assert_called_once_with("write me a poem", _CLASSIFICATION_QUESTIONS)
    vector_cache_repo.save.assert_awaited_once_with(
        "embedding-vector", "intelligence_classifier_cache", "write me a poem", "CREATIVE"
    )


async def test_classify_still_works_when_vector_cache_is_unavailable():
    embedding_repo = AsyncMock()
    embedding_repo.create_vector_embeddings.return_value = "embedding-vector"
    vector_cache_repo = AsyncMock()
    vector_cache_repo.search.side_effect = RuntimeError("qdrant down")
    layer = make_layer(embedding_repo, vector_cache_repo, classify_response="CODE")

    result = await layer.classify("fix this traceback")

    assert result == "CODE"
    layer.agent.predict.assert_called_once_with("fix this traceback", _CLASSIFICATION_QUESTIONS)
    vector_cache_repo.save.assert_not_awaited()


async def test_classify_caps_concurrent_laya_calls_to_the_configured_limit():
    """classify() bounds concurrent Laya forward passes via _classify_semaphore
    and runs them off the event loop in an executor."""
    embedding_repo = AsyncMock()
    embedding_repo.create_vector_embeddings.return_value = "embedding-vector"
    vector_cache_repo = AsyncMock()
    vector_cache_repo.search.return_value = None
    layer = make_layer(embedding_repo, vector_cache_repo, classify_concurrency=1)

    concurrent_calls = 0
    max_concurrent = 0
    lock = __import__("threading").Lock()

    def fake_predict(prompt, questions):
        nonlocal concurrent_calls, max_concurrent
        with lock:
            concurrent_calls += 1
            max_concurrent = max(max_concurrent, concurrent_calls)
        __import__("time").sleep(0.03)
        with lock:
            concurrent_calls -= 1
        return make_laya_result("SIMPLE")

    layer.agent.predict.side_effect = fake_predict

    await asyncio.gather(*(layer.classify(f"query {i}") for i in range(5)))

    assert max_concurrent == 1


async def test_classify_respects_a_higher_configured_concurrency_cap():
    embedding_repo = AsyncMock()
    embedding_repo.create_vector_embeddings.return_value = "embedding-vector"
    vector_cache_repo = AsyncMock()
    vector_cache_repo.search.return_value = None
    layer = make_layer(embedding_repo, vector_cache_repo, classify_concurrency=3)

    concurrent_calls = 0
    max_concurrent = 0
    lock = __import__("threading").Lock()

    def fake_predict(prompt, questions):
        nonlocal concurrent_calls, max_concurrent
        with lock:
            concurrent_calls += 1
            max_concurrent = max(max_concurrent, concurrent_calls)
        __import__("time").sleep(0.05)
        with lock:
            concurrent_calls -= 1
        return make_laya_result("SIMPLE")

    layer.agent.predict.side_effect = fake_predict

    await asyncio.gather(*(layer.classify(f"query {i}") for i in range(5)))

    assert max_concurrent == 3


def test_init_loads_and_warms_up_laya_at_startup():
    repo_factory = MagicMock()
    repo_factory.get_repo.return_value = AsyncMock()
    fake_agent = MagicMock()

    with patch("src.app.intelligence.intelligence.laya.load", return_value=fake_agent) as mock_load:
        layer = RoutingIntelligenceLayer(repo_factory)

    mock_load.assert_called_once()
    fake_agent.predict.assert_called_once_with("warm up", _CLASSIFICATION_QUESTIONS)
    assert layer.available is True
    assert layer.agent is fake_agent


def test_init_degrades_gracefully_instead_of_crashing_when_laya_fails_to_load():
    """A missing/broken Laya load must degrade "smart" routing, not take down the
    whole gateway - RouterRepository depends on this class."""
    repo_factory = MagicMock()
    repo_factory.get_repo.return_value = AsyncMock()

    with patch("src.app.intelligence.intelligence.laya.load", side_effect=RuntimeError("offline")):
        layer = RoutingIntelligenceLayer(repo_factory)

    assert layer.available is False
    assert layer.agent is None


async def test_classify_falls_back_to_simple_when_classifier_unavailable():
    embedding_repo = AsyncMock()
    embedding_repo.create_vector_embeddings.return_value = "embedding-vector"
    vector_cache_repo = AsyncMock()
    vector_cache_repo.search.return_value = None
    layer = make_layer(embedding_repo, vector_cache_repo)
    layer._available = False
    layer.agent = None

    result = await layer.classify("write me a poem")

    assert result == "SIMPLE"


async def test_classify_still_serves_cache_hits_when_classifier_unavailable():
    """A cache hit never touches Laya at all, so it should keep working even when
    the classifier failed to initialize."""
    embedding_repo = AsyncMock()
    embedding_repo.create_vector_embeddings.return_value = "embedding-vector"
    vector_cache_repo = AsyncMock()
    vector_cache_repo.search.return_value = "REASONING"
    layer = make_layer(embedding_repo, vector_cache_repo)
    layer._available = False
    layer.agent = None

    result = await layer.classify("solve this equation")

    assert result == "REASONING"


def test_shutdown_clears_agent_and_marks_unavailable():
    layer = RoutingIntelligenceLayer.__new__(RoutingIntelligenceLayer)
    layer.agent = MagicMock()
    layer._available = True

    layer.shutdown()

    assert layer.agent is None
    assert layer.available is False
