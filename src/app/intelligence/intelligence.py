from __future__ import annotations

import asyncio
import logging
import os
import sys
from typing import TYPE_CHECKING

import laya

from src.utils.types import ApplicationRepositoryType, VectorRepositoryCollection

if TYPE_CHECKING:
    from src.app.factory import ApplicationRepositoryFactory

logger = logging.getLogger(__name__)

_CLASSIFICATION_QUESTIONS = {
    "category": {
        "type": "choice",
        "instructions": "Which category best fits this request?",
        "criteria": {
            "SIMPLE": "factual lookups, definitions, basic how-to questions, simple programming syntax questions",
            "CODE": "debugging a stack trace or error, or asking for code to solve a specific problem",
            "REASONING": "requires multi-step thinking, an in-depth explanation, or a philosophical or rhetorical question",
            "CREATIVE": "asks to generate, imagine, or write something new, or describes a hypothetical scenario",
        },
    }
}

_DEGRADED_FALLBACK_CATEGORY = "SIMPLE"

_CLASSIFIER_CONCURRENCY = int(os.environ.get("TOLLGATE_CLASSIFIER_CONCURRENCY", "1"))
_MODEL_ID_OR_PATH = os.environ.get("TOLLGATE_LAYA_MODEL") or None


class RoutingIntelligenceLayer:
    def __init__(self, repo_factory: ApplicationRepositoryFactory):
        self.embedding_model_repo = repo_factory.get_repo(ApplicationRepositoryType.EMBEDDING)
        self.vector_cache_repo = repo_factory.get_repo(ApplicationRepositoryType.VECTOR_CACHE)

        self.agent = None
        self._available = False
        self._classify_semaphore = asyncio.Semaphore(_CLASSIFIER_CONCURRENCY)

        try:
            self.agent = laya.load(_MODEL_ID_OR_PATH)
            # Run a warmup pass at startup so tokenizer and PyTorch/device kernels are ready before traffic arrives.
            self.agent.predict("warm up", _CLASSIFICATION_QUESTIONS)
            self._available = True
        except Exception as exc:
            self.agent = None
            self._available = False
            logger.warning(
                "routing intelligence model failed to load (%r); falling back to %s",
                exc,
                _DEGRADED_FALLBACK_CATEGORY,
            )
            print(
                f"WARNING: routing intelligence model failed to load ({exc}). "
                f"\"smart\" routing will fall back to the {_DEGRADED_FALLBACK_CATEGORY} tier "
                "until this is fixed and the gateway is restarted.",
                file=sys.stderr,
            )

    @property
    def available(self) -> bool:
        return self._available

    def shutdown(self) -> None:
        self.agent = None
        self._available = False

    async def classify(self, user_message: str) -> str:
        try:
            request_embedding = await self.embedding_model_repo.create_vector_embeddings(user_message)
            answer_from_vector_db = await self.vector_cache_repo.search(
                collection=VectorRepositoryCollection.INTELLIGENCE_CLASSIFIER_CACHE,
                embedding=request_embedding,
                score_threshold=0.7,
            )
            if answer_from_vector_db:
                return answer_from_vector_db
        except Exception:
            request_embedding = None

        if not self._available or self.agent is None:
            return _DEGRADED_FALLBACK_CATEGORY

        loop = asyncio.get_running_loop()
        async with self._classify_semaphore:
            result = await loop.run_in_executor(
                None,
                self.agent.predict,
                user_message,
                _CLASSIFICATION_QUESTIONS,
            )

        category = result["answers"]["category"]["choice"]

        if request_embedding is not None:
            try:
                await self.vector_cache_repo.save(
                    request_embedding,
                    VectorRepositoryCollection.INTELLIGENCE_CLASSIFIER_CACHE,
                    user_message,
                    category,
                )
            except Exception:
                pass

        return category
