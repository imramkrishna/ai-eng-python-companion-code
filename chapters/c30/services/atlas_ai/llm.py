"""The one place Atlas creates model clients. Everything else asks this module."""

from typing import Any

from langchain.chat_models import init_chat_model
from langchain.embeddings import init_embeddings
from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel

from .settings import AISettings, get_ai_settings


def _connection_kwargs(settings: AISettings) -> dict[str, Any]:
    kwargs: dict[str, Any] = {}
    if settings.llm_base_url:
        kwargs["base_url"] = settings.llm_base_url
    if settings.llm_api_key:
        kwargs["api_key"] = settings.llm_api_key.get_secret_value()
    return kwargs


def get_chat_model(
    model: str | None = None,
    settings: AISettings | None = None,
    **overrides: Any,
) -> BaseChatModel:
    """A LangChain chat model for "provider:model", configured from settings."""
    settings = settings or get_ai_settings()
    kwargs: dict[str, Any] = {
        "timeout": settings.llm_timeout_s,
        "max_retries": settings.llm_max_retries,
        "max_tokens": settings.max_output_tokens,
        **_connection_kwargs(settings),
        **overrides,  # per-call tweaks, e.g. a test's http_client
    }
    return init_chat_model(model or settings.chat_model, **kwargs)


def get_embeddings(settings: AISettings | None = None, **overrides: Any) -> Embeddings:
    settings = settings or get_ai_settings()
    kwargs = {**_connection_kwargs(settings), **overrides}
    return init_embeddings(settings.embedding_model, **kwargs)
