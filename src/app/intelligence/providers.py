from model2vec import StaticModel
import laya

from src.utils.types import ConfigurationSection, ConfigurationOption, ApplicationIntelligenceProvider

providers = {
    ApplicationIntelligenceProvider.EMBEDDING: lambda config: StaticModel.from_pretrained(
        config.get_config(ConfigurationSection.EMBEDDING, ConfigurationOption.MODEL_NAME),
        force_download=False,
    ),
    ApplicationIntelligenceProvider.CLASSIFIER: lambda: laya.load(fast=True, compile=True),
}
