from typing import Literal

from .enums import (
    LLMProvider,
    CacheType,
    ApplicationRepositoryType,
    ApplicationIntelligenceProvider,
    RedisStreamName,
    VectorRepositoryCollection,
    ConfigurationSection,
    ConfigurationOption,
    ConfigurationSubSection,
    QueueType,
    AdapterType,
    RedisAtomicCounters
)

REDIS_STREAM_NAMES = Literal[RedisStreamName.RESPONSE_CACHE, RedisStreamName.ANALYTICS]
REPOSITORY_TYPE = Literal[
    ApplicationRepositoryType.EMBEDDING,
    ApplicationRepositoryType.VECTOR_CACHE,
    ApplicationRepositoryType.EXACT_CACHE,
    ApplicationRepositoryType.RANKING,
]
ADAPTER_TYPE = Literal[AdapterType.CHAT]

CONFIGURATION_SECTIONS = Literal[
    ConfigurationSection.MODELS,
    ConfigurationSection.EMBEDDING,
    ConfigurationSection.RATE_LIMITER,
    ConfigurationSection.GATEWAY,
    ConfigurationSection.REDIS,
    ConfigurationSection.QDRANT,
    ConfigurationSection.ADMIN,
]
CONFIGURATION_OPTIONS = Literal[
    ConfigurationOption.USERNAME,
    ConfigurationOption.PASSWORD_HASH,
    ConfigurationOption.ENDPOINT,
    ConfigurationOption.API_KEY,
    ConfigurationOption.MODEL_NAME,
    ConfigurationOption.MAX_TOKENS,
    ConfigurationOption.REFILL_RATE,
    ConfigurationOption.TIME_INTERVAL,
    ConfigurationOption.DEFAULT_MODEL,
    ConfigurationOption.HOST,
    ConfigurationOption.PORT,
    ConfigurationOption.PASSWORD,
    ConfigurationOption.TLS,
    ConfigurationOption.HTTPS,
]
CONFIGURATION_SUB_SECTIONS = Literal[
    ConfigurationSubSection.OPENAI,
    ConfigurationSubSection.ANTHROPIC,
    ConfigurationSubSection.GEMINI,
    None,
]

LLM_PROVIDER = Literal[
    LLMProvider.OPENAI,
    LLMProvider.ANTHROPIC,
    LLMProvider.GEMINI,
]

APPLICATION_INTELLIGENCE_PROVIDER = Literal[
    ApplicationIntelligenceProvider.CLASSIFIER,
    ApplicationIntelligenceProvider.EMBEDDING
]


QUEUE_TYPE = Literal[QueueType.REDIS_STREAM]

CACHE_TYPE = Literal[CacheType.EXACT, CacheType.SEMANTIC]

VECTOR_REPOSITORY_COLLECTIONS = Literal[
    VectorRepositoryCollection.SEMANTIC_CACHE,
    VectorRepositoryCollection.INTELLIGENCE_CLASSIFIER_CACHE,
]

ATOMIC_COUNTERS = Literal[
    RedisAtomicCounters.RESPONSES_2XX,
    RedisAtomicCounters.RESPONSES_4XX,
    RedisAtomicCounters.RESPONSES_5XX,
    RedisAtomicCounters.RATE_LIMITED,
    RedisAtomicCounters.IN_FLIGHT,
    RedisAtomicCounters.SHED,
    RedisAtomicCounters.CACHE_EXACT_HITS,
    RedisAtomicCounters.CACHE_SEMANTIC_HITS,
    RedisAtomicCounters.CACHE_MISSES,
    RedisAtomicCounters.NO_MODEL_AVAILABLE,
]