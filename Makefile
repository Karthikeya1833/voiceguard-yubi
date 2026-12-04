PY ?= python3
export PYTHONPATH := src
.PHONY: run benchmark test dashboard sample audit
run: test benchmark dashboard
benchmark:
	$(PY) -m voiceaudit benchmark --calls 100000 --workers 2
	$(PY) -m voiceaudit benchmark --calls 20000 --workers 2 --paraphrase-rate 0.4
test:
	$(PY) -m pytest -q
dashboard:
	$(PY) -m voiceaudit.server --seed-demo
sample:
	$(PY) -m voiceaudit generate --calls 200 --out data/sample_calls.jsonl
audit: sample
	$(PY) -m voiceaudit audit --input data/sample_calls.jsonl --out reports/verdicts.jsonl
