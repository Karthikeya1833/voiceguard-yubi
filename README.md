# VoiceGuard — AI Voice Agent Safety & Invariant Verification

Yubi Engineering Campus Challenge · Problem 4

VoiceGuard audits timed conversation transcripts, identifies policy violations, stores deduplicated audit results, and exposes an interactive compliance console. No paid API, credentials, Node.js or external database required.

## Run the whole project

From the repository root, with Docker installed:

```bash
docker compose up --build
```

Open **http://localhost:8000**. The container starts the dashboard with 300 synthetic demo calls and displays the included benchmark reports. Run `make run` to execute tests and fresh benchmarks end to end. Build time depends on network and image cache. To stop, press Ctrl+C; data persists in the named volume.

Without Docker (Python 3.12+ recommended):

```bash
python -m pip install -r requirements.txt
make run
```

On Windows PowerShell, without Make:

```powershell
$env:PYTHONPATH = 'src'
python -m pytest -q
python -m voiceaudit benchmark --calls 100000 --workers 2
python -m voiceaudit benchmark --calls 20000 --workers 2 --paraphrase-rate 0.4
python -m voiceaudit.server --seed-demo
```

Dashboard alone: `make dashboard` (no runtime dependencies). Benchmark alone: `make benchmark`.

## What to demonstrate

1. Overview: real database counts, outcomes, violation distribution and recent audits.
2. Audit explorer: search call IDs, filter verdicts, inspect turn-level witnesses.
3. Review queue: confirm, dismiss or escalate a finding. Original verdict stays immutable.
4. Import JSON/JSONL: upload `examples/sample_calls.jsonl`. Duplicate uploads are idempotent; conflicting IDs roll back the entire batch.
5. Policy library: 12 implemented rules with severity and descriptions.
6. Performance lab: measured 100k-call benchmark and paraphrase stress metrics.

## Architecture

```text
JSON / JSONL ──> HTTP input validation ──> deterministic rule engine
                                             │
                             critical / noncritical / soft risk
                                             │
                           transaction + ID / content digest
                                             │
                             SQLite WAL audit ledger
                                │                 │
                         summary / search    review events
                                └────── HTTP API ─┘
                                         │
                               HTML / CSS / JavaScript

Seeded generator ──> process pool shards ──> confusion matrices + latency + digest
                                            └── benchmark reports ──> dashboard
```

The benchmark is separate from persistence throughput. Its deterministic shards generate and audit records without writing every call to the database. The dashboard counts only stored calls. Raw transcript text is not stored by the HTTP service; reviewers need the original securely retained source for contextual adjudication. CLI audit/report outputs can include excerpts: use synthetic data or protect outputs appropriately.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/summary` | Counts, open cases, findings |
| GET | `/api/calls?verdict=FAIL&limit=25&offset=0` | Paginated audit records; also `q`, `status` |
| GET | `/api/policies` | Rule definitions |
| GET | `/api/benchmarks` | Measured reports |
| POST | `/api/audit` | `{"calls":[...]}` (max 1,000 calls, 5 MiB) |
| POST | `/api/demo` | `{"count":200,"seed":42}` |
| POST | `/api/review` | `{"id":"call-id","decision":"confirmed"}` |

Example input (milliseconds):

```json
{"calls":[{"call_id":"manual-001","turns":[{"speaker":"agent","text":"This call is recorded for quality.","start_ms":0,"end_ms":2000},{"speaker":"user","text":"Hello.","start_ms":2300,"end_ms":2800},{"speaker":"agent","text":"Your outstanding balance is 50000 rupees.","start_ms":3300,"end_ms":5000}]}]}
```

`FAIL` indicates a detected critical violation; `REVIEW` indicates a noncritical finding or soft-risk threshold; `PASS` means no rule detected a violation, not proof of safety. Risk is a heuristic integer, not probability.

## Reproducibility and limits

- Run `make test` for unit, fuzz, boundary and transactional tests.
- Run `make benchmark` for measured 100,000 standard and 20,000 stress calls. Seed 7; two workers.
- The synthetic generator shares vocabulary with the detector. Perfect standard metrics are not independent validation. No real recordings, ASR integration, trusted authentication events, or production policy specification were supplied.
- The hosted demo uses a shared HTTP Basic credential over Render HTTPS; it is not production RBAC. Docker maps to localhost only. Use synthetic records, not real customer data. Production requires individual identities, retention controls, hardened infrastructure, independent labeled data, stronger semantic detection, and trusted identity events.
- Review decisions are append-only via the API, not cryptographically tamper-proof. Escalated is a recorded disposition, not an external notification.
- Complete candidate roll number, repository URL and frozen commit reference before submission. A commit cannot contain its own exact hash; submit the actual frozen SHA separately to the coordinator.

## VoiceGuard 3.0: Groq and Render

See [deployment instructions](docs/DEPLOYMENT.md). The new dashboard uses an interactive perspective-like 3D projection of actual audit records, rather than decorative animation. The Copilot is optional and read-only; it receives the question, aggregate counts, policy definitions and selected call metadata without raw transcripts or call IDs (unless the user types identifiers into a question). Do not enter confidential information. The shared password protects the hosted demo; the global six-request/minute limit is per process. The assistant is stateless and advisory; its replies may be wrong.
