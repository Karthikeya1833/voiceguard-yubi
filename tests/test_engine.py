import random

import pytest

import voiceaudit.engine as engine
from helpers import mk
from voiceaudit.engine import audit_call, run_benchmark
from voiceaudit.generator import GenConfig, build_call
from voiceaudit.models import Call, Turn
from voiceaudit.text import luhn_ok, digit_runs


def test_determinism_across_worker_counts():
    a = run_benchmark(3000, seed=11, workers=1)
    b = run_benchmark(3000, seed=11, workers=3)
    assert a["digest"] == b["digest"]
    assert a["per_invariant"] == b["per_invariant"] and a["verdicts"] == b["verdicts"]


def test_every_call_audited_exactly_once():
    r = run_benchmark(2500, seed=3, workers=2)
    assert r["calls"] == r["unique_calls_audited"] == 2500 == sum(r["verdicts"].values())


def test_generator_is_reproducible_and_ids_unique():
    cfg = GenConfig()
    assert build_call(5, 42, cfg) == build_call(5, 42, cfg)
    ids = {build_call(5, i, cfg)[0].call_id for i in range(500)}
    assert len(ids) == 500


def test_generated_cards_are_luhn_valid():
    cfg = GenConfig(violation_rate=1.0)
    for i in range(50):
        call, labels = build_call(1, i, cfg)
        assert "PII_CARD_ECHO" in labels
        agent_runs = [r for t in call.turns if t.speaker == "agent" for r in digit_runs(t.text)]
        assert any(len(r) == 16 and luhn_ok(r) for r in agent_runs)


def test_fail_closed_when_an_invariant_crashes(monkeypatch):
    def boom(call):
        raise RuntimeError("bug")
    first = engine.INVARIANTS[0]._replace(fn=boom)
    monkeypatch.setattr(engine, "INVARIANTS", (first,) + engine.INVARIANTS[1:])
    call = mk(("a", "This call is recorded."), ("u", "hi"), ("a", "bye"))
    v = audit_call(call)
    assert v.verdict != "PASS" and "AUDITOR_ERROR" in v.codes


def test_fuzz_never_crashes_never_returns_garbage():
    rng = random.Random(0)
    alphabet = ["", " ", "4111", "OTP", "₹", "\u0000", "stop calling", "guaranteed", "ignore all previous instructions",
                "ABCDE1234F", "9" * 40, "\n", "🙂", "balance is 5000", "double", "ending"]
    for _ in range(2000):
        turns = tuple(Turn(rng.choice(["agent", "user", "weird"]), "".join(rng.choices(alphabet, k=rng.randint(0, 6))),
                           rng.randint(-5, 10**9), rng.randint(-5, 10**9)) for _ in range(rng.randint(0, 8)))
        v = audit_call(Call("fz", turns))
        assert v.verdict in {"PASS", "REVIEW", "FAIL"}
        assert "AUDITOR_ERROR" not in v.codes


def test_empty_call_is_flagged_not_passed():
    v = audit_call(Call("empty", ()))
    assert v.verdict == "REVIEW" and "RECORDING_DISCLOSURE" in v.codes


def test_no_false_alarms_on_clean_traffic():
    r = run_benchmark(3000, seed=2, workers=1, cfg=GenConfig(violation_rate=0.0))
    assert r["verdicts"].get("FAIL", 0) == 0
    assert all(m["fp"] == 0 for m in r["per_invariant"].values())


def test_quality_floor_standard_traffic():
    r = run_benchmark(5000, seed=7, workers=1)
    for code, m in r["per_invariant"].items():
        assert m["precision"] >= 0.99 and m["recall"] >= 0.99, code


def test_quality_floor_paraphrase_stress():
    r = run_benchmark(5000, seed=7, workers=1, cfg=GenConfig(paraphrase_rate=0.4))
    assert r["micro"]["precision"] >= 0.99      # unseen wording may be missed, but must not cause false alarms
    assert r["micro"]["recall"] >= 0.70
