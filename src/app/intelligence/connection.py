from __future__ import annotations

import sys
from typing import Literal, overload, TYPE_CHECKING

from model2vec import StaticModel
from laya import Agent

from .providers import providers
from src.utils.types import ApplicationIntelligenceProvider

if TYPE_CHECKING:
    from src.utils.config import Config
    from src.utils.types import APPLICATION_INTELLIGENCE_PROVIDER

# Minimal questions dict for warmup pass - warms up tokenizer and PyTorch kernels
_WARMUP_QUESTIONS = {
    "category": {
        "type": "choice",
        "instructions": "Which category best fits this request?",
        "criteria": {"SIMPLE": "simple", "CODE": "code"},
    }
}


class IntelligenceConnection:
    _connections: dict = {}
    _classifier_available: bool = False

    @classmethod
    def initialize(cls, config: Config):
        cls._connections[ApplicationIntelligenceProvider.EMBEDDING] = providers[ApplicationIntelligenceProvider.EMBEDDING](config)

        try:
            #build the Laya object and also compile
            classifier = providers[ApplicationIntelligenceProvider.CLASSIFIER]()

            # Warmup pass so tokenizer and PyTorch/device kernels are ready before traffic arrives
            classifier.predict("warm up", _WARMUP_QUESTIONS)
            cls._connections[ApplicationIntelligenceProvider.CLASSIFIER] = classifier
            cls._classifier_available = True

        except Exception as exc:
            cls._connections[ApplicationIntelligenceProvider.CLASSIFIER] = None
            cls._classifier_available = False
            print(
                f"WARNING: Laya classifier failed to load ({exc}). "
                f"\"smart\" routing will fall back to the SIMPLE tier "
                "until this is fixed and the gateway is restarted.",
                file=sys.stderr,
            )

    @classmethod
    def classifier_available(cls) -> bool:
        return cls._classifier_available

    @overload
    @classmethod
    def get_connection(cls, model: Literal[ApplicationIntelligenceProvider.EMBEDDING]) -> StaticModel: ...

    @overload
    @classmethod
    def get_connection(cls, model: Literal[ApplicationIntelligenceProvider.CLASSIFIER]) -> Agent | None: ...

    @classmethod
    def get_connection(cls, model: APPLICATION_INTELLIGENCE_PROVIDER) -> StaticModel | Agent | None:
        return cls._connections.get(model)
