"""Finding model shared by every check. Every finding carries evidence so nothing is guessed."""
from __future__ import annotations

from dataclasses import asdict, dataclass

SEVERITIES = ("critical", "high", "medium", "low", "info")
SEVERITY_WEIGHT = {"critical": 15, "high": 8, "medium": 4, "low": 1.5, "info": 0}
SEVERITY_RANK = {s: i for i, s in enumerate(SEVERITIES)}

CATEGORIES = (
    "technical",
    "onpage",
    "schema",
    "content",
    "geo",
    "aeo",
    "local",
    "performance",
)


@dataclass
class Finding:
    id: str
    category: str
    severity: str
    title: str
    url: str = ""
    evidence: str = ""
    fix: str = ""
    fixable: bool = False  # True when `surfaceo fix` can apply it automatically
    source: str = "crawl"  # crawl | robots | sitemap | schema | pagespeed | data

    def __post_init__(self) -> None:
        if self.severity not in SEVERITIES:
            raise ValueError(f"bad severity {self.severity}")
        if self.category not in CATEGORIES:
            raise ValueError(f"bad category {self.category}")

    def to_dict(self) -> dict:
        return asdict(self)


def sort_findings(findings: list[Finding]) -> list[Finding]:
    return sorted(findings, key=lambda f: (SEVERITY_RANK[f.severity], f.category, f.id, f.url))
