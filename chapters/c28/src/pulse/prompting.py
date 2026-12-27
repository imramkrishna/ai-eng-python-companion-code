"""A tiny prompt registry: versioned Jinja2 templates stored as files."""

import hashlib
from dataclasses import dataclass
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, Template

PROMPTS_DIR = Path(__file__).parent / "prompts"


@dataclass(frozen=True)
class RenderedPrompt:
    prompt_id: str  # "monthly_narrative@v2", logged with every model call
    sha256: str  # fingerprint of the template source, not of the variables
    system: str
    user: str


@dataclass(frozen=True)
class PromptTemplate:
    name: str
    version: str
    sha256: str
    system: Template
    user: Template

    def render(self, **variables: object) -> RenderedPrompt:
        return RenderedPrompt(
            prompt_id=f"{self.name}@{self.version}",
            sha256=self.sha256,
            system=self.system.render(**variables).strip(),
            user=self.user.render(**variables).strip(),
        )


class PromptRegistry:
    def __init__(self, root: Path = PROMPTS_DIR) -> None:
        self.root = root
        self.env = Environment(
            loader=FileSystemLoader(root),
            undefined=StrictUndefined,  # a missing variable is an error, not ""
            autoescape=False,  # prompts are not HTML
            trim_blocks=True,
            lstrip_blocks=True,
        )

    def versions(self, name: str) -> list[str]:
        dirs = [p.name for p in (self.root / name).iterdir() if p.is_dir()]
        return sorted(dirs, key=lambda v: int(v.removeprefix("v")))

    def get(self, name: str, version: str = "latest") -> PromptTemplate:
        if version == "latest":
            version = self.versions(name)[-1]
        folder = self.root / name / version
        if not folder.is_dir():
            raise KeyError(f"unknown prompt {name}@{version}")
        digest = hashlib.sha256()
        for part in ("system.jinja", "user.jinja"):
            digest.update((folder / part).read_bytes())
        return PromptTemplate(
            name=name,
            version=version,
            sha256=digest.hexdigest()[:12],
            system=self.env.get_template(f"{name}/{version}/system.jinja"),
            user=self.env.get_template(f"{name}/{version}/user.jinja"),
        )
