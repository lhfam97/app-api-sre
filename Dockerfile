# ---- Stage 1: Builder ----
FROM python:3.11-alpine AS builder

WORKDIR /app

COPY requirements.txt .

RUN python -m venv /app/.venv && \
    /app/.venv/bin/pip install --no-cache-dir --upgrade pip && \
    /app/.venv/bin/pip install --no-cache-dir -r requirements.txt && \
    /app/.venv/bin/pip uninstall -y setuptools pip

# ---- Stage 2: Runtime ----
FROM python:3.11-alpine

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000 \
    OTEL_TRACES_EXPORTER=otlp \
    OTEL_METRICS_EXPORTER=otlp \
    OTEL_EXPORTER_OTLP_ENDPOINT=http://otel-collector.observability.svc.cluster.local:4318 \
    OTEL_EXPORTER_OTLP_PROTOCOL=http \
    OTEL_RESOURCE_ATTRIBUTES=service.name=app-api,service.version=1.0.0,deployment.environment=dev

# Aplica correções de segurança do Alpine e remove o pip/setuptools do sistema (não usados em runtime)
RUN apk upgrade --no-cache && \
    pip uninstall -y setuptools wheel pip && \
    addgroup -g 1000 mbauser && \
    adduser -u 1000 -G mbauser -D mbauser

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv

COPY app/ /app/app/

RUN chown -R mbauser:mbauser /app

USER mbauser

ENV PATH="/app/.venv/bin:$PATH"

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 --start-period=10s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]