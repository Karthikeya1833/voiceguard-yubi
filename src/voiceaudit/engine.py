"""Audit engine: per-call audit (pure, fail-closed) + deterministic sharded parallel benchmark."""
from __future__ import annotations

import hashlib
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field

from .generator import GenConfig, build_call
from .invariants import CODES, INVARIANTS
from .judge import triage
from .models import Call, CallVerdict, Violation

SHARD_SIZE = 1000


def audit_call(call: Call) -> CallVerdict:
    """Run every invariant. Never raises, never silently passes: a crash becomes REVIEW."""
    found: list[Violation] = []
    errored = False
    for inv in INVARIANTS:
        try:
            found.extend(inv.fn(call))
        except Exception as exc:  # fail closed
            errored = True
            found.append(Violation("AUDITOR_ERROR", -1, "minor", f"{inv.code}: {type(exc).__name__}"))
    try:
        verdict, risk = triage(call, found)
    except Exception:
        verdict, risk = "REVIEW", 0
    if errored and verdict == "PASS":
        verdict = "REVIEW"
    return CallVerdict(call.call_id, verdict, risk, tuple(found))


@dataclass
class ShardResult:
    n: int = 0
    audit_ns: list[int] = field(default_factory=list)
    confusion: dict[str, list[int]] = field(default_factory=dict)  # code -> [tp, fp, fn]
    verdicts: dict[str, int] = field(default_factory=dict)
    digest: str = ""
    examples: list[dict] = field(default_factory=list)
    ids: int = 0


def _run_shard(args: tuple[int, int, int, GenConfig]) -> ShardResult:
    seed, start, stop, cfg = args
    pairs = [build_call(seed, i, cfg) for i in range(start, stop)]
    res = ShardResult(n=stop - start)
    conf: dict[str, list[int]] = {c: [0, 0, 0] for c in CODES}
    verdicts: dict[str, int] = defaultdict(int)
    h = hashlib.sha256()
    seen_ids: set[str] = set()
    for call, labels in pairs:
        t0 = time.perf_counter_ns()
        v = audit_call(call)
        res.audit_ns.append(time.perf_counter_ns() - t0)
        seen_ids.add(call.call_id)
        verdicts[v.verdict] += 1
        pred = v.codes
        for c in CODES:
            if c in pred and c in labels:
                conf[c][0] += 1
            elif c in pred:
                conf[c][1] += 1
            elif c in labels:
                conf[c][2] += 1
        h.update(f"{call.call_id}|{v.verdict}|{','.join(sorted(pred))}\n".encode())
        if v.verdict == "FAIL" and len(res.examples) < 3:
            first = v.violations[0]
            res.examples.append({"call_id": call.call_id, "code": first.code, "evidence": first.evidence})
    res.confusion, res.verdicts, res.digest, res.ids = conf, dict(verdicts), h.hexdigest(), len(seen_ids)
    return res


def run_benchmark(n_calls: int, seed: int = 7, workers: int = 1, cfg: GenConfig = GenConfig()) -> dict:
    shards = [(seed, s, min(s + SHARD_SIZE, n_calls), cfg) for s in range(0, n_calls, SHARD_SIZE)]
    t0 = time.perf_counter()
    if workers <= 1:
        results = [_run_shard(s) for s in shards]
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            results = list(ex.map(_run_shard, shards, chunksize=1))  # order-preserving
    wall = time.perf_counter() - t0

    conf = {c: [0, 0, 0] for c in CODES}
    verdicts: dict[str, int] = defaultdict(int)
    lat: list[int] = []
    examples: list[dict] = []
    digest = hashlib.sha256()
    total = ids = 0
    for r in results:
        total += r.n
        ids += r.ids
        lat.extend(r.audit_ns)
        digest.update(r.digest.encode())
        for c in CODES:
            for k in range(3):
                conf[c][k] += r.confusion[c][k]
        for k, v in r.verdicts.items():
            verdicts[k] += v
        examples.extend(r.examples)

    lat.sort()
    pct = lambda p: lat[min(len(lat) - 1, int(p * len(lat)))] / 1000.0  # noqa: E731  (microseconds)
    per_code = {}
    for c, (tp, fp, fn) in conf.items():
        prec = tp / (tp + fp) if tp + fp else 1.0
        rec = tp / (tp + fn) if tp + fn else 1.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        per_code[c] = {"tp": tp, "fp": fp, "fn": fn, "precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4)}
    tp = sum(v[0] for v in conf.values()); fp = sum(v[1] for v in conf.values()); fn = sum(v[2] for v in conf.values())
    return {
        "calls": total,
        "unique_calls_audited": ids,
        "seed": seed,
        "workers": workers,
        "paraphrase_rate": cfg.paraphrase_rate,
        "wall_seconds": round(wall, 3),
        "end_to_end_calls_per_sec": round(total / wall, 1),
        "audit_latency_us": {"p50": round(pct(0.50), 1), "p95": round(pct(0.95), 1), "p99": round(pct(0.99), 1)},
        "audit_only_calls_per_sec_per_core": round(total / (sum(lat) / 1e9), 1),
        "verdicts": dict(verdicts),
        "micro": {"precision": round(tp / (tp + fp), 4) if tp + fp else 1.0,
                  "recall": round(tp / (tp + fn), 4) if tp + fn else 1.0},
        "per_invariant": per_code,
        "digest": digest.hexdigest(),
        "examples": examples[:12],
    }
