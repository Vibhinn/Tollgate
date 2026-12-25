from src.utils.types import LLMProvider

ROUTING_TABLE = {
    # OpenAI (GPT-6 series, as of Dec 2026)
    "gpt-6.2-sol": {"provider": LLMProvider.OPENAI, "model": "gpt-6.2-sol"},
    "gpt-6.1-terra": {"provider": LLMProvider.OPENAI, "model": "gpt-6.1-terra"},
    "gpt-6-luna": {"provider": LLMProvider.OPENAI, "model": "gpt-6-luna"},

    # Anthropic (Claude 5.x series, as of Dec 2026)
    "claude-opus-5-6": {"provider": LLMProvider.ANTHROPIC, "model": "claude-opus-5-6"},
    "claude-sonnet-5-6": {"provider": LLMProvider.ANTHROPIC, "model": "claude-sonnet-5-6"},
    "claude-haiku-5-5": {"provider": LLMProvider.ANTHROPIC, "model": "claude-haiku-5-5"},
    "claude-fable-5-2": {"provider": LLMProvider.ANTHROPIC, "model": "claude-fable-5-2"},

    # Gemini (Gemini 4 series, as of Dec 2026)
    "gemini-4-neon": {"provider": LLMProvider.GEMINI, "model": "gemini-4-neon"},
    "gemini-4-hydrogen": {"provider": LLMProvider.GEMINI, "model": "gemini-4-hydrogen"},
    "gemini-4-carbon": {"provider": LLMProvider.GEMINI, "model": "gemini-4-carbon"},
    "gemini-helium": {"provider": LLMProvider.GEMINI, "model": "gemini-helium"},
    "gemini-3.5-flash-lite": {"provider": LLMProvider.GEMINI, "model": "gemini-3.5-flash-lite"},
}