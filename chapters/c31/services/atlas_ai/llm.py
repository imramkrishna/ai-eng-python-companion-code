"""Model factories: the only place Atlas names a provider."""

from functools import lru_cache

from langchain.chat_models import init_chat_model
from langchain.embeddings import init_embeddings
from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel

from services.atlas_ai.settings import get_settings


@lru_cache
def get_chat_model() -> BaseChatModel:
    settings = get_settings()
    return init_chat_model(
        settings.chat_model, temperature=0, timeout=30, max_retries=2
    )


@lru_cache
def get_fallback_chat_model() -> BaseChatModel | None:
    name = get_settings().fallback_chat_model
    return init_chat_model(name, temperature=0, timeout=30) if name else None


@lru_cache
def get_embeddings() -> Embeddings:
    return init_embeddings(get_settings().embedding_model)
