from openai import AsyncOpenAI
from anthropic import AsyncAnthropic
from google import genai

from src.utils.types import LLMProvider

providers = {
    LLMProvider.OPENAI: lambda key: AsyncOpenAI(api_key=key),
    LLMProvider.ANTHROPIC: lambda key: AsyncAnthropic(api_key=key),
    LLMProvider.GEMINI: lambda key: genai.Client(api_key=key),
    LLMProvider.SELF_HOSTED: lambda base_url, key: AsyncOpenAI(base_url=base_url, api_key=key)
}
