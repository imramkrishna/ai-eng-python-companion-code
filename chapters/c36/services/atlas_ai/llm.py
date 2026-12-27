"""Stub of Chapter 27's factory (the demos override it with a fake)."""

from langchain.chat_models import init_chat_model


def get_chat_model():
    return init_chat_model("openai:gpt-5.4-mini")
