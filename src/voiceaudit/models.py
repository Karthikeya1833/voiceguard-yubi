from __future__ import annotations

from dataclasses import dataclass

AGENT = "agent"
USER = "user"


@dataclass(frozen=True, slots=True)
class Turn:
    speaker: str  # "agent" | "user"
    text: str
    start_ms: int
    end_ms: int


@dataclass(frozen=True, slots=True)
class Call:
    call_id: str
    turns: tuple[Turn, ...]


@dataclass(frozen=True, slots=True)
class Violation:
    code: str
    turn_index: int
    severity: str  # "critical" | "major" | "minor"
    evidence: str


@dataclass(frozen=True, slots=True)
class CallVerdict:
    call_id: str
    verdict: str  # "PASS" | "REVIEW" | "FAIL"
    risk: int
    violations: tuple[Violation, ...]

    @property
    def codes(self) -> frozenset[str]:
        return frozenset(v.code for v in self.violations)
