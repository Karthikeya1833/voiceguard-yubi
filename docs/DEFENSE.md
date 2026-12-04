# Technical defense guide

**30-second pitch:** VoiceGuard converts timed transcripts into auditable safety decisions. Twelve deterministic predicates produce turn-level witnesses. A transactional ledger prevents duplicate audit records and preserves original verdicts when a reviewer acts. The dashboard separates persisted calls from synthetic benchmark evidence.

**Why not an LLM for everything?** Deterministic rules are inexpensive, fast and reproducible. Their weakness is semantic coverage: paraphrase stress recall is 76.51%. A future semantic tier and independent sampling of PASS calls should quantify missed violations.

**Why SQLite?** It reduces setup complexity, supports transactions and WAL, and suits a local prototype. A single writer and aggregate scans limit higher-concurrency workloads. A partitioned queue and a production database are next steps.

**What does exactly-once mean here?** One persisted record per call ID, not one execution attempt. Concurrent retries may repeat computation, but a transaction and uniqueness constraint prevent duplicated state. Conflicting payloads are rejected atomically.

**How does verification work?** Challenge, data-bearing response, explicit confirmation, then disclosure. Same-turn disclosure is conservatively flagged. Trusted identity-service events would be needed to prove authentication.

**What does Luhn prove?** A digit sequence satisfies a checksum; it does not prove that the number is a real card or belongs to a customer.

**What is risk?** A heuristic weighted count of soft-risk phrases, not a calibrated probability. Critical invariant findings override risk scores.

**How was 100k tested?** Seeded synthetic data, two workers, fixed shards; 13.214 seconds for generation and audit. No database writes or audio transcription were measured. Precision/recall use injected labels, not independent production labels.

**Demo sequence:** open overview; import examples; repeat upload to show deduplication; filter FAIL; inspect witness and confirm review; visit policies; compare benchmark recall. Explain limitations openly.

**Before submission:** verify candidate name and roll, run on your machine, review source and AI audit log, create your repository, commit before the deadline, and send the exact frozen commit SHA to your coordinator.
