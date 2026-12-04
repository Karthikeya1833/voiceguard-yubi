FROM python:3.12.7-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app/src
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY pyproject.toml Makefile ./
COPY src ./src
COPY tests ./tests
COPY reports ./reports
RUN mkdir -p data && chown -R 10001:10001 /app
USER 10001:10001
EXPOSE 8000
CMD ["python", "-m", "voiceaudit.server", "--host", "0.0.0.0", "--seed-demo"]
