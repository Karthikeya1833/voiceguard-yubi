"""JSONL import/export so the auditor runs on real transcripts, not just synthetic ones.

Line schema: {"call_id": str, "turns": [{"speaker": "agent|user", "text": str, "start_ms": int, "end_ms": int}]}
"""
from __future__ import annotations

import json
from collections.abc import Iterable, Iterator

from .models import Call, CallVerdict, Turn


def call_to_dict(call: Call) -> dict:
    return {"call_id": call.call_id, "turns": [
        {"speaker": t.speaker, "text": t.text, "start_ms": t.start_ms, "end_ms": t.end_ms} for t in call.turns]}


def read_calls(path: str) -> Iterator[Call]:
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                d = json.loads(line)
                yield Call(str(d["call_id"]), tuple(
                    Turn(str(t["speaker"]), str(t["text"]), int(t["start_ms"]), int(t["end_ms"])) for t in d["turns"]))


def write_calls(path: str, calls: Iterable[Call]) -> int:
    n = 0
    with open(path, "w", encoding="utf-8") as f:
        for c in calls:
            f.write(json.dumps(call_to_dict(c), ensure_ascii=False) + "\n")
            n += 1
    return n


def verdict_to_dict(v: CallVerdict) -> dict:
    return {"call_id": v.call_id, "verdict": v.verdict, "risk": v.risk, "violations": [
        {"code": x.code, "turn": x.turn_index, "severity": x.severity, "evidence": x.evidence} for x in v.violations]}
