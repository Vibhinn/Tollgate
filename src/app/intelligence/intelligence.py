from __future__ import annotations

import asyncio
import sys

import laya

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
        try:
            self.agent = laya.load(fast=True, compile=True)
            self._available = True

            # Run a warmup pass at startup so tokenizer and PyTorch/device kernels are ready before traffic arrives.
            self.agent.predict("warm up", _CLASSIFICATION_QUESTIONS)

        except Exception as exc:
            self.agent = None
            self._available = False
            print(
                f"WARNING: routing intelligence model failed to load ({exc}). "
                f"\"smart\" routing will fall back to the SIMPLE tier "
                "until this is fixed and the gateway is restarted.",
                file=sys.stderr,
            )

    @property
    def available(self) -> bool:
        return self._available

    async def classify(self, user_message: str) -> str:
        if not self._available or self.agent is None:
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
