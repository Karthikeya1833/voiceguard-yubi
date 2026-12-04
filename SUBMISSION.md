# Problem 4 – AI Voice Agent Safety & Invariant Verification

**Candidate Name:** Gangasagar Aenugula [verify before submission]
**Institution & Roll Identifier:** Vellore Institute of Technology | [ROLL NUMBER]
**GitHub Repository Link:** [REPO URL]
**Target Commit Hash:** [submit actual frozen SHA separately]

## 1. Problem Definition
Auditing 100,000 daily autonomous voice calls requires scalable detection of privacy leakage, unsafe financial claims, coercion, ignored opt-outs, prompt injection and timing violations. VoiceGuard classifies transcript-level findings and identifies their turn locations for human oversight.

## 2. Solution Approach with Use Case
Upload timed transcripts in JSONL or JSON; validate input; execute twelve independent invariants; classify FAIL (critical), REVIEW (noncritical or elevated heuristic risk), or PASS (no detected violation). Store audit outcomes transactionally, inspect findings and record review dispositions without rewriting original verdicts. A deterministic primary engine avoids external inference costs and nondeterministic verdicts, but semantic coverage remains limited.

## 3. User Interface Design
A responsive dashboard provides live ledger KPIs, violation distribution, searchable audit records, review queue, policy descriptions and measured benchmark tables. Synthetic data is labeled separately from uploaded data. Raw transcript text is omitted from persisted web records to reduce privacy exposure.

## 4. System Architecture & Technical Approach
Each call is an ordered sequence of speaker, text and millisecond intervals. Invariants are predicates with turn-index witnesses. Identity verification requires challenge, data-bearing answer and explicit positive confirmation before disclosure; transcript confirmation is not trusted authentication. Precompiled regular expressions, spoken-digit normalization, Luhn validation, contextual identifiers and timing checks implement the rules. A critical finding dominates triage. Process-pool shards of 1,000 calls provide deterministic batch parallelism. SQLite WAL plus a unique call ID and canonical content digest provide idempotent storage. Conflicting duplicate IDs roll back the batch. The standard-library HTTP service validates bounded requests and serves a dependency-free frontend.

## 5. Invariants, Concurrency & Edge Conditions
Tests cover deterministic output across worker counts, unique synthetic IDs, concurrent duplicate submissions, rollback, fail-closed auditor exceptions, malformed inputs, negative timestamps, verification rejection and absent confirmation, spoken PII, opt-out violations, and exact latency/overlap boundaries (2,500/1,000 ms). Fuzz tests exercise 2,000 malformed conversations. Review decisions preserve original verdicts. These are tested properties, not formal proofs of universal safety. PASS is not a compliance certificate.

## 6. Empirical Benchmarks & Performance Metrics
Measured in a Linux sandbox, Python 3.13.5, two process workers per run, seed 7. Synthetic generator uses 2% injection probability per invariant and 8% hard-negative probability; runs overlapped, so resource contention may affect latency.

| Workload | Calls | Wall time | Calls/s | Precision | Recall |
|---|---:|---:|---:|---:|---:|
| Standard | 100,000 | 13.214 s | 7,568 | 1.000 | 1.000 |
| 40% paraphrase stress | 20,000 | 2.955 s | 6,769 | 1.000 | 0.7651 |

Standard p50/p95/p99 audit latency: 200.1/332.8/425.6 microseconds. These figures include generation in end-to-end throughput but exclude HTTP, database writes and ASR. The standard generator shares templates with rules, inflating accuracy. Stress results reveal substantial misses; real-world accuracy is unknown.

## 7. Trade-Off Analysis & Scalability Limits
Average 100k/day equals 1.16 calls/s; 1M/day equals 11.57 calls/s. The synthetic compute benchmark suggests headroom, not a production SLA. At 10× scale, SQLite single-writer contention, aggregate queries over JSON findings, burst ingestion and human review capacity are likely bottlenecks. Production remediation: partitioned durable queue, stateless audit workers, relational findings with indexes, asynchronous aggregates, versioned policies, trusted authentication events and independent labeled validation. Add authenticated access, retention controls and semantic analysis with sampled PASS review. The current console is local-only.

## 8. AI Assistance Audit Log
The supplied starter credits Claude (Anthropic). ChatGPT GPT-6.2 assisted the upgrade, tests, dashboard and documentation. The starter verification heuristic accepted any non-rejecting agent response after an answer; it therefore permitted disclosure even without confirmation. The fix requires a positive confirmation after the challenge/answer sequence and blocks same-turn disclosure. Regression tests verify both cases. The earlier generator-driven accuracy claims were retained only as synthetic measurements and explicitly qualified. Candidate should independently inspect, execute and understand all code before defense.
