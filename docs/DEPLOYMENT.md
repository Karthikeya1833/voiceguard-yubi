# Deploy VoiceGuard 3.0

## Local Docker
Copy `.env.example` to `.env`; edit locally to set `GROQ_API_KEY` and optionally `VOICEGUARD_PASSWORD`. Never commit `.env`. Run `docker compose up --build -d`, then open http://localhost:8000. If a password is set, username is `analyst`. The audit dashboard works without Groq. Run tests with `docker compose run --rm voiceguard python -m pytest -q`; run fresh benchmarks with `docker compose run --rm voiceguard make benchmark` (reports inside that temporary container unless mounted). For the assignment's complete evaluation routine use `make run` in a configured Python environment. Existing benchmark JSON files are prior synthetic measurements, not new cloud measurements.

## Render
1. Push source to GitHub; ensure `.env` and database files are excluded. Update candidate details in SUBMISSION.md.
2. In https://dashboard.render.com choose New > Blueprint and connect the repository with `render.yaml`. Alternatively create a Docker Web Service and select the repository. The Dockerfile handles the start command. Use `/api/health` for the health check.
3. Set `GROQ_API_KEY` as a secret, `GROQ_MODEL=openai/gpt-oss-20b` (change if unavailable), and `VOICEGUARD_PASSWORD` to a strong unique secret. Blueprint generates the latter. Render sets `PORT` automatically. Use username `analyst` when prompted; share the password privately with authorized reviewers, never in GitHub. Without a configured password, the hosted API denies access.
4. Open the Render URL; check the overview, import `examples/demo_calls.json`, inspect a call, close the dialog and ask Copilot about it. Test the health endpoint and monitor logs. API requests use HTTPS at Render's edge.
5. Free instances have ephemeral storage: uploads and review decisions can disappear after restarts/redeploys. Demo records are reseeded. For durable SQLite use a paid persistent disk mounted at `/app/data` and keep a single service instance; verify write permissions for UID 10001. Back up separately. Do not store real customer data in this demonstration.

## Boundaries
Groq receives only minimized audit metadata and the user question with best-effort pattern masking. No raw transcript retention, audio ingestion or transcription. User questions may still contain identifiers; never submit sensitive information. No multi-user RBAC or production security guarantees. The assistant cannot change verdicts or review decisions. The six-request/minute global limiter resets on restart. Live Groq and Render require your own credentials/account and have not been verified here.

References: https://console.groq.com/docs/text-chat ; https://render.com/docs/web-services ; https://render.com/docs/free ; https://github.com/pbakaus/impeccable (design principles; skill runtime not installed).
