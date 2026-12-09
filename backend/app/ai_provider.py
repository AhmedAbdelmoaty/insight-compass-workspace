"""Future AI explanation boundary; no provider or model call is configured."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ComputedEvidence:
    """Only a validated result and its provenance, never the full uploaded file."""

    dataset_id: str
    sheet: str | None
    operation: str
    group_by: str
    metric: str | None
    source_rows: int
    used_rows: int
    rows: tuple[tuple[str, float], ...]


class AnalysisProvider(Protocol):
    async def explain(self, question: str, evidence: ComputedEvidence) -> str:
        """Explain computed evidence; implementations must not invent calculations."""


class ProviderUnavailable(RuntimeError):
    pass


class UnconfiguredProvider:
    async def explain(self, question: str, evidence: ComputedEvidence) -> str:
        raise ProviderUnavailable("AI analysis is not connected")
