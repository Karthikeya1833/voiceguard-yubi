"""CLI:  python -m voiceaudit {benchmark|generate|audit} ..."""
from __future__ import annotations

import argparse
import json
import os
import sys

from .engine import audit_call, run_benchmark
from .generator import GenConfig, build_call
from .io import read_calls, verdict_to_dict, write_calls
from .report import print_summary, save_json, write_html


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="voiceaudit")
    sub = p.add_subparsers(dest="cmd")
    b = sub.add_parser("benchmark", help="generate synthetic calls, audit them, score vs ground truth")
    b.add_argument("--calls", type=int, default=100_000)
    b.add_argument("--seed", type=int, default=7)
    b.add_argument("--workers", type=int, default=max(1, min(8, os.cpu_count() or 1)))
    b.add_argument("--paraphrase-rate", type=float, default=0.0, help="share of phrases using unseen wording")
    b.add_argument("--out", default="reports")
    g = sub.add_parser("generate", help="write synthetic calls as JSONL")
    g.add_argument("--calls", type=int, default=200)
    g.add_argument("--seed", type=int, default=7)
    g.add_argument("--out", default="data/sample_calls.jsonl")
    a = sub.add_parser("audit", help="audit a JSONL file of calls, write verdicts JSONL")
    a.add_argument("--input", required=True)
    a.add_argument("--out", default="reports/verdicts.jsonl")
    args = p.parse_args(argv if argv is not None else sys.argv[1:])
    cmd = args.cmd or "benchmark"
    if args.cmd is None:
        args = b.parse_args([])

    if cmd == "benchmark":
        cfg = GenConfig(paraphrase_rate=args.paraphrase_rate)
        res = run_benchmark(args.calls, args.seed, args.workers, cfg)
        tag = "stress" if args.paraphrase_rate > 0 else "standard"
        save_json(res, os.path.join(args.out, f"benchmark_{tag}.json"))
        write_html(res, os.path.join(args.out, f"report_{tag}.html"))
        print_summary(res)
        print(f"wrote {args.out}/benchmark_{tag}.json and report_{tag}.html")
    elif cmd == "generate":
        cfg = GenConfig(violation_rate=0.05)
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        n = write_calls(args.out, (build_call(args.seed, i, cfg)[0] for i in range(args.calls)))
        print(f"wrote {n} calls to {args.out}")
    elif cmd == "audit":
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        counts: dict[str, int] = {}
        with open(args.out, "w", encoding="utf-8") as f:
            for call in read_calls(args.input):
                v = audit_call(call)
                counts[v.verdict] = counts.get(v.verdict, 0) + 1
                f.write(json.dumps(verdict_to_dict(v), ensure_ascii=False) + "\n")
        print(f"verdicts: {counts} -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
