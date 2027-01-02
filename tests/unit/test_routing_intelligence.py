import asyncio
from unittest.mock import MagicMock, patch

from src.app.intelligence.intelligence import (
    RoutingIntelligenceLayer,
    _CLASSIFICATION_QUESTIONS,
)
from src.app.intelligence.connection import IntelligenceConnection


def make_laya_result(category: str):
    return {"answers": {"category": {"choice": category}}}


def make_layer(classify_response=None, classify_concurrency=1, available=True):
    # Bypass __init__ so unit tests never load the real Laya weights from disk/Hub.
    layer = RoutingIntelligenceLayer.__new__(RoutingIntelligenceLayer)
    layer.agent = MagicMock()
    layer._classify_semaphore = asyncio.Semaphore(classify_concurrency)
    if classify_response is not None:
        layer.agent.predict.return_value = make_laya_result(classify_response)
    # Mock the class-level availability check
    IntelligenceConnection._classifier_available = available
    return layer


async def test_classify_returns_category_string():
    layer = make_layer(classify_response="CREATIVE")

    result = await layer.classify("write me a poem")

    assert result == "CREATIVE"
    layer.agent.predict.assert_called_once_with("write me a poem", _CLASSIFICATION_QUESTIONS)


async def test_classify_caps_concurrent_laya_calls_to_the_configured_limit():
    """classify() bounds concurrent Laya forward passes via _classify_semaphore
    and runs them off the event loop in an executor."""
    layer = make_layer(classify_concurrency=1)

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
    layer = make_layer(classify_concurrency=3)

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


async def test_classify_falls_back_to_simple_when_classifier_unavailable():
    layer = make_layer(available=False)
    layer.agent = None

    result = await layer.classify("write me a poem")

    assert result == "SIMPLE"
