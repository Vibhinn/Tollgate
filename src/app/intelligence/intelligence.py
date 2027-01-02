from __future__ import annotations

import asyncio

from src.app.intelligence.connection import IntelligenceConnection
from src.utils.types import ApplicationIntelligenceProvider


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


class RoutingIntelligenceLayer:
    def __init__(self):
        self._classify_semaphore = asyncio.Semaphore()
        self.agent = IntelligenceConnection.get_connection(ApplicationIntelligenceProvider.CLASSIFIER)

    @property
    def available(self) -> bool:
        return IntelligenceConnection.classifier_available()

    async def classify(self, user_message: str) -> str:
        if not self.available or self.agent is None:
            return "SIMPLE"

        loop = asyncio.get_running_loop()
        async with self._classify_semaphore:
            result = await loop.run_in_executor(
                None,
                self.agent.predict,
                user_message,
                _CLASSIFICATION_QUESTIONS,
            )

        return result["answers"]["category"]["choice"]
