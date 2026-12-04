# Validation record

Executed in Linux with Python 3.13.5:
- `python -m pytest -q`: 44 passed (5 multiprocessing fork deprecation warnings).
- Standard benchmark: 100,000 calls, 2 workers, seed 7, 13.214 seconds.
- Stress benchmark: 20,000 calls, 2 workers, seed 7, 40% paraphrase rate, 2.955 seconds.
- HTTP loopback smoke test: seeded 300 records; loaded HTML, policies and both benchmark reports; imported three records; retried import without duplicates; filtered by verdict and ID; confirmed a review and queried its status. All assertions passed.
- `node --check src/voiceaudit/static/app.js`: passed.

Docker was unavailable in the validation environment; container build was not executed. Browser rendering and interactive UI were not visually tested. No real-world call data was provided. Benchmarks exclude storage and ASR.
