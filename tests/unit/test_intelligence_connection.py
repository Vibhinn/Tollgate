"""Tests for src.app.intelligence.connection.IntelligenceConnection."""
import importlib
from unittest.mock import MagicMock

import pytest

from src.app.intelligence.connection import IntelligenceConnection
from src.utils.types import ApplicationIntelligenceProvider

providers_module = importlib.import_module("src.app.intelligence.providers")


@pytest.fixture(autouse=True)
def reset_connections():
    original_connections = dict(IntelligenceConnection._connections)
    original_available = IntelligenceConnection._classifier_available
    IntelligenceConnection._connections = {}
    IntelligenceConnection._classifier_available = False
    yield
    IntelligenceConnection._connections = original_connections
    IntelligenceConnection._classifier_available = original_available


def test_initialize_loads_embedding_model(fake_config, monkeypatch):
    fake_embedding = MagicMock()
    fake_classifier = MagicMock()
    monkeypatch.setitem(providers_module.providers, ApplicationIntelligenceProvider.EMBEDDING, lambda config: fake_embedding)
    monkeypatch.setitem(providers_module.providers, ApplicationIntelligenceProvider.CLASSIFIER, lambda: fake_classifier)
    fake_config._data = {"embedding": {"model_name": "test-model"}}

    IntelligenceConnection.initialize(fake_config)

    assert IntelligenceConnection.get_connection(ApplicationIntelligenceProvider.EMBEDDING) is fake_embedding


def test_initialize_loads_classifier_and_warms_it_up(fake_config, monkeypatch):
    fake_embedding = MagicMock()
    fake_classifier = MagicMock()
    monkeypatch.setitem(providers_module.providers, ApplicationIntelligenceProvider.EMBEDDING, lambda config: fake_embedding)
    monkeypatch.setitem(providers_module.providers, ApplicationIntelligenceProvider.CLASSIFIER, lambda: fake_classifier)
    fake_config._data = {"embedding": {"model_name": "test-model"}}

    IntelligenceConnection.initialize(fake_config)

    assert IntelligenceConnection.get_connection(ApplicationIntelligenceProvider.CLASSIFIER) is fake_classifier
    assert IntelligenceConnection.classifier_available() is True
    fake_classifier.predict.assert_called_once()  # warmup call


def test_initialize_degrades_gracefully_when_classifier_fails(fake_config, monkeypatch):
    fake_embedding = MagicMock()
    monkeypatch.setitem(providers_module.providers, ApplicationIntelligenceProvider.EMBEDDING, lambda config: fake_embedding)
    monkeypatch.setitem(providers_module.providers, ApplicationIntelligenceProvider.CLASSIFIER, lambda: (_ for _ in ()).throw(RuntimeError("offline")))
    fake_config._data = {"embedding": {"model_name": "test-model"}}

    IntelligenceConnection.initialize(fake_config)

    assert IntelligenceConnection.get_connection(ApplicationIntelligenceProvider.EMBEDDING) is fake_embedding
    assert IntelligenceConnection.get_connection(ApplicationIntelligenceProvider.CLASSIFIER) is None
    assert IntelligenceConnection.classifier_available() is False


def test_get_connection_returns_none_for_uninitialized_model():
    assert IntelligenceConnection.get_connection(ApplicationIntelligenceProvider.EMBEDDING) is None
    assert IntelligenceConnection.get_connection(ApplicationIntelligenceProvider.CLASSIFIER) is None
