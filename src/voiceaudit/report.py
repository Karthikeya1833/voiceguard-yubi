"""Self-contained HTML dashboard + console summary."""
from __future__ import annotations

import html
import json
import os

from .invariants import INVARIANTS

_CSS = """:root{--bg:#fff;--fg:#1a1a1a;--mut:#666;--line:#ddd;--ok:#1a7f37;--bad:#c62828;--warn:#b26a00}
@media (prefers-color-scheme:dark){:root{--bg:#161616;--fg:#eee;--mut:#aaa;--line:#333;--ok:#4cc26a;--bad:#ff6b6b;--warn:#f0a030}}
body{font:15px system-ui,sans-serif;background:var(--bg);color:var(--fg);margin:0;padding:16px;max-width:900px}
h1{font-size:20px}h2{font-size:16px;margin-top:24px}.kpi{display:flex;flex-wrap:wrap;gap:10px}
.kpi div{border:1px solid var(--line);border-radius:8px;padding:8px 12px}.kpi b{display:block;font-size:20px}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;white-space:nowrap}
.FAIL{color:var(--bad)}.REVIEW{color:var(--warn)}.PASS{color:var(--ok)}small{color:var(--mut)}"""


def write_html(res: dict, path: str) -> None:
    desc = {i.code: (i.severity, i.description) for i in INVARIANTS}
    rows = "".join(
        f"<tr><td>{html.escape(c)}</td><td>{desc[c][0]}</td><td>{m['precision']:.3f}</td><td>{m['recall']:.3f}</td>"
        f"<td>{m['tp']}/{m['fp']}/{m['fn']}</td><td>{html.escape(desc[c][1])}</td></tr>"
        for c, m in res["per_invariant"].items())
    ex = "".join(f"<tr><td>{html.escape(e['call_id'])}</td><td>{html.escape(e['code'])}</td><td>{html.escape(e['evidence'])}</td></tr>"
                 for e in res["examples"])
    v = res["verdicts"]
    kpis = "".join(f"<div><small>{k}</small><b>{val}</b></div>" for k, val in [
        ("calls audited", f"{res['calls']:,}"), ("calls/sec (end-to-end)", f"{res['end_to_end_calls_per_sec']:,.0f}"),
        ("audit p99 (µs/call)", res["audit_latency_us"]["p99"]), ("micro precision", res["micro"]["precision"]),
        ("micro recall", res["micro"]["recall"])])
    verdict = " &nbsp; ".join(f"<span class='{k}'>{k}: {v.get(k, 0):,}</span>" for k in ("FAIL", "REVIEW", "PASS"))
    page = (f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>Voice Agent Audit Report</title><style>{_CSS}</style></head><body><h1>Voice Agent Safety Audit</h1>"
            f"<div class='kpi'>{kpis}</div><p>{verdict}</p><p><small>digest {res['digest'][:16]}… · seed {res['seed']} · workers {res['workers']}</small></p>"
            f"<h2>Invariants</h2><div class='scroll'><table><tr><th>code</th><th>sev</th><th>prec</th><th>recall</th><th>TP/FP/FN</th><th>rule</th></tr>{rows}</table></div>"
            f"<h2>Sample FAIL calls</h2><div class='scroll'><table><tr><th>call</th><th>first violation</th><th>evidence</th></tr>{ex}</table></div></body></html>")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(page)


def print_summary(res: dict) -> None:
    print(f"calls={res['calls']:,} workers={res['workers']} wall={res['wall_seconds']}s "
          f"end-to-end={res['end_to_end_calls_per_sec']:,.0f} calls/s (includes synthetic generation)")
    a = res["audit_latency_us"]
    print(f"audit latency/call: p50={a['p50']}us p95={a['p95']}us p99={a['p99']}us | "
          f"audit-only throughput={res['audit_only_calls_per_sec_per_core']:,.0f} calls/s/core")
    print(f"verdicts: {res['verdicts']} | micro P={res['micro']['precision']} R={res['micro']['recall']} | digest={res['digest'][:16]}")
    print(f"{'invariant':24s} {'prec':>6s} {'recall':>6s}  tp/fp/fn")
    for c, m in res["per_invariant"].items():
        print(f"{c:24s} {m['precision']:6.3f} {m['recall']:6.3f}  {m['tp']}/{m['fp']}/{m['fn']}")


def save_json(res: dict, path: str) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2)
