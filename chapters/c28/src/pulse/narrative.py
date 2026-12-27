"""LLM-written narrative for the monthly report, grounded in computed facts."""

import logging
import re
import textwrap
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from pulse.aqi import PM25_BREAKPOINTS, pm25_category
from pulse.narrative_facts import MonthlyFacts
from pulse.prompting import PromptRegistry, RenderedPrompt

log = logging.getLogger(__name__)

# (system, user) -> text. Real models, fakes and tests all fit this shape.
Generate = Callable[[str, str], str]

SEASON_MONTHS = {  # aqi-guide.md and the Data Dictionary
    "Winter": (12, 1, 2),
    "Pre-monsoon": (3, 4, 5),
    "Monsoon": (6, 7, 8, 9),
    "Post-monsoon": (10, 11),
}
SEASONS = {month: name for name, months in SEASON_MONTHS.items() for month in months}


def markdown_sections(text: str) -> dict[str, str]:
    """Split a markdown document into {"## heading": body}."""
    parts = re.split(r"^## (.+)$", text, flags=re.MULTILINE)
    return {
        head.strip(): body.strip()
        for head, body in zip(parts[1::2], parts[2::2], strict=True)
    }


def select_guidance(guide: str, facts: MonthlyFacts) -> str:
    """Pick only the parts of aqi-guide.md this month's narrative can use."""
    sections = markdown_sections(guide)
    worst = pm25_category(max(c.worst_pm25 for c in facts.cities))
    labels = [label for _, _, label in PM25_BREAKPOINTS]
    relevant = labels[: labels.index(worst) + 1]
    advice = [
        line
        for line in sections["Health advice by category"].splitlines()
        if any(line.startswith(f"- **{label}:**") for label in relevant)
    ]
    season = SEASONS[int(facts.period[-2:])]
    seasonal = [
        line
        for line in sections["Seasonal patterns in Nepal"].splitlines()
        if line.startswith(f"- **{season}")
    ]
    blocks = [
        sections["The six categories (US EPA, 2024 revision)"],
        sections["Other reference values"],
        "\n".join(advice),
        "\n".join(seasonal),
    ]
    return "\n\n".join(wrap_markdown(block) for block in blocks)


def wrap_markdown(block: str, width: int = 84) -> str:
    """Re-wrap prose and bullets for readable logs; leave table rows alone."""
    lines = []
    for line in block.splitlines():
        if line.startswith("|") or not line.strip():
            lines.append(line)
        else:
            indent = "  " if line.startswith("- ") else ""
            lines.append(textwrap.fill(line, width, subsequent_indent=indent))
    return "\n".join(lines)


# Numbers such as 48.2, 1,250, 2025 and 29 (from 2025-11-29); not the 2.5 of PM2.5.
NUMBER = re.compile(r"(?<![\w.])\d{1,3}(?:,\d{3})+(?:\.\d+)?|(?<![\w.])\d+(?:\.\d+)?")
NOT_DATA = re.compile(r"PM2\.5|PM10|µg/m³|m³")


def numbers_in(text: str) -> set[Decimal]:
    cleaned = NOT_DATA.sub(" ", text)
    return {Decimal(m.replace(",", "")) for m in NUMBER.findall(cleaned)}


@dataclass(frozen=True)
class Unsupported:
    value: str
    context: str  # a few words around it, for the log and the retry message


@dataclass(frozen=True)
class GroundingReport:
    unsupported: list[Unsupported]

    @property
    def ok(self) -> bool:
        return not self.unsupported


def check_numbers(narrative: str, sources: list[str]) -> GroundingReport:
    """Every number in the narrative must appear in one of the source texts."""
    allowed = set().union(*(numbers_in(s) for s in sources))
    cleaned = NOT_DATA.sub(lambda m: " " * len(m.group()), narrative)
    unsupported = []
    for match in NUMBER.finditer(cleaned):
        if Decimal(match.group().replace(",", "")) not in allowed:
            words = narrative[: match.start()].split()[-5:]
            words += narrative[match.start() :].split()[:4]
            context = " ".join(words)
            unsupported.append(Unsupported(match.group(), context))
    return GroundingReport(unsupported)


class NarrativeError(RuntimeError):
    pass


@dataclass(frozen=True)
class Narrative:
    text: str
    prompt_id: str
    prompt_sha256: str
    attempts: int


def write_narrative(
    facts: MonthlyFacts,
    guide: str,
    generate: Generate,
    registry: PromptRegistry | None = None,
    version: str = "latest",
    max_attempts: int = 2,
) -> Narrative:
    registry = registry or PromptRegistry()
    guidance = select_guidance(guide, facts)
    prompt: RenderedPrompt = registry.get("monthly_narrative", version).render(
        facts=facts, guidance=guidance
    )
    user = prompt.user
    for attempt in range(1, max_attempts + 1):
        text = generate(prompt.system, user).strip()
        report = check_numbers(text, [prompt.user])
        if report.ok:
            return Narrative(text, prompt.prompt_id, prompt.sha256, attempt)
        log.warning(
            "%s attempt %d: unsupported numbers %s",
            prompt.prompt_id,
            attempt,
            [u.value for u in report.unsupported],
        )
        problems = "\n".join(
            f'- {u.value} in "{u.context}"' for u in report.unsupported
        )
        user = (
            f"{prompt.user}\n\n<feedback>\nYour previous draft used numbers that are "
            f"not in <facts> or <guidance>:\n{problems}\nRewrite the summary using "
            "only numbers that appear there.\n</feedback>"
        )
    raise NarrativeError(f"no grounded narrative after {max_attempts} attempts")


def load_guide(docs_dir: Path) -> str:
    return (docs_dir / "aqi-guide.md").read_text(encoding="utf-8")
