"""The one place that decides which chat model the service uses."""

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel

from .fakes import SkeletonChatModel
from .settings import get_ai_settings


def get_chat_model() -> BaseChatModel:
    name = get_ai_settings().chat_model
    if name == "fake":
        return SkeletonChatModel()
    return init_chat_model(name, temperature=0, max_retries=2)
