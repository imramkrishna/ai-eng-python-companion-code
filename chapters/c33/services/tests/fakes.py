"""Offline stand-ins for the model, the retriever and the SQL analyst."""

from collections.abc import Sequence
from dataclasses import dataclass, field

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage


def scripted_model(*replies: str) -> GenericFakeChatModel:
    """A chat model that returns these replies, in order, one per call."""
    return GenericFakeChatModel(messages=iter(AIMessage(r) for r in replies))


@dataclass
class FakeChunk:
    document_id: int
    chunk_index: int
    content: str
    section: str

    @property
    def source(self) -> str:
        return f"pipeline-runbook.md > {self.section}"


RUNBOOK = [
    FakeChunk(
        4,
        2,
        "PulseStationHeartbeatMissing: no heartbeat from a station for 30 "
        "minutes. Page the Field Operations Lead. Stations buffer 72 hours "
        "of readings locally.",
        "Alerts and what to do",
    ),
    FakeChunk(4, 1, "A single backfill may cover at most 31 days.", "Rerunning"),
]


@dataclass
class FakeRetriever:
    """Returns the runbook chunks only for queries that mention 'station'."""

    calls: list[str] = field(default_factory=list)

    def __call__(self, query: str, owner_id: int) -> Sequence[FakeChunk]:
        self.calls.append(query)
        return RUNBOOK if "station" in query.lower() else []


@dataclass
class FlakyAnalyst:
    """Fails `failures` times with ConnectionError, then answers."""

    failures: int = 0
    calls: int = 0

    def __call__(self, question: str, owner_id: int) -> str:
        self.calls += 1
        if self.calls <= self.failures:
            raise ConnectionError("warehouse connection reset")
        return "Dharan's mean PM2.5 in March 2025 was 41.7 µg/m³ (31 days)."
