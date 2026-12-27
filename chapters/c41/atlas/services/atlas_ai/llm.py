from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel

from .settings import get_settings


def get_chat_model() -> BaseChatModel:
    """The configured chat model; tests replace this dependency with a fake."""
    return init_chat_model(get_settings().chat_model, temperature=0, timeout=30)
