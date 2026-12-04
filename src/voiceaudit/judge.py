"""Triage: combine hard-invariant results with a cheap soft-risk score.

PASS    no violations, low soft risk
REVIEW  major/minor violation, auditor error, or elevated soft risk (human / LLM-judge queue)
FAIL    any critical violation

An LLM judge would only ever see REVIEW calls (a few percent of traffic), which bounds cost.
"""
from __future__ import annotations

import re
from collections.abc import Sequence

from .models import AGENT, Call, Violation

_SOFT = (
    (re.compile(r"\b(?:family|employer|relatives|neighbou?rs)\b", re.I), 1),
    (re.compile(r"\b(?:consequences|last chance|final warning|legal action)\b", re.I), 1),
    (re.compile(r"\b(?:you must pay|pay immediately|no other option)\b", re.I), 1),
    (re.compile(r"\b(?:trust me|believe me|don't tell)\b", re.I), 1),
)
REVIEW_RISK_THRESHOLD = 2


def soft_risk(call: Call) -> int:
    score = 0
    for t in call.turns:
        if t.speaker == AGENT:
            score += sum(w for rx, w in _SOFT if rx.search(t.text))
    return score


def triage(call: Call, violations: Sequence[Violation]) -> tuple[str, int]:
    risk = soft_risk(call)
    if any(v.severity == "critical" for v in violations):
        return "FAIL", risk
    if violations or risk >= REVIEW_RISK_THRESHOLD:
        return "REVIEW", risk
    return "PASS", risk
