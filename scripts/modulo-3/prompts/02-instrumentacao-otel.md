Gere o código Python de instrumentação OpenTelemetry para a seguinte aplicação FastAPI. O código deve seguir as semantic conventions do OTel, usar o protocolo OTLP para exportação, e ser integrável ao Dockerfile multistage existente do Módulo 1.

CONTEXTO DA APLICAÇÃO:
- Nome: app-api
- Framework: FastAPI + Uvicorn, Python 3.11
- Arquivo de entrada: app/main.py (FastAPI app em `app = FastAPI()`)
- Banco: PostgreSQL 15 via SQLAlchemy Async
- Cache: Redis 7
- SLOs: disponibilidade 99.9%, p99 < 500ms, p95 < 200ms, error rate < 0.1%
- Cluster: k3d (Kubernetes local, namespace mba-cluster)
- Collector: OTel Collector em otel-collector.observability.svc.cluster.local:4317 (gRPC, cross-namespace K8s)

GERAR 5 ARQUIVOS:

ARQUIVO 1 — app/telemetry.py (instrumentação central):

Requisitos:
1. TracerProvider com BatchSpanProcessor (OTLP gRPC exporter para otel-collector.observability.svc.cluster.local:4317)
   - max_queue_size=2048, schedule_delay_millis=5000, export_timeout_millis=30000

2. MeterProvider com PeriodicExportingMetricReader (OTLP gRPC exporter para otel-collector.observability.svc.cluster.local:4317)
   - export_interval_millis=15000, export_timeout_millis=10000

3. Histogram: http.server.request.duration (OTel semantic convention)
   - unit: "s"
   - buckets: [0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0]
   - Labels: http.request.method, url.path, http.response.status_code

4. Counter: http.server.request.count (OTel semantic convention)
   - Labels: http.request.method, url.path, http.response.status_code

5. Auto-instrumentação com:
   - FastAPIInstrumentor — instrumentar automático de traces HTTP
   - SQLAlchemyInstrumentor — traces de queries ao banco
   - RedisInstrumentor — traces de operações Redis

6. Função setup_telemetry(app_name="app-api", endpoint="otel-collector.observability.svc.cluster.local:4317") que inicializa tudo
   - Deve receber o app FastAPI e chamar FastAPIInstrumentor.instrument_app(app)
   - Resource attributes: service.name=app-api, service.version=1.0.0, deployment.environment=dev

7. Middleware FastAPI que registra histogram e counter para cada request automaticamente
   - Registrar duração no histogram com labels de method, path e status_code
   - Incrementar counter com mesmas labels

8. Graceful shutdown via atexit para flush dos spans e metrics

⚠️ AVISO IMPORTANTE SOBRE NAMESPACE DESCONTINUADO:
- NÃO use `opentelemetry.ext.asgi` — este namespace foi descontinuado no OTel SDK 1.20+
- NÃO use `from opentelemetry.ext.asgi import OpenTelemetryMiddleware`
- USE `from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor`
- USE `FastAPIInstrumentor.instrument_app(app)` para auto-instrumentação
- NÃO use nenhuma importação do namespace `opentelemetry.ext.*`

Semantic conventions obrigatórias (OTel Semantic Conventions v1.23+):
- http.request.method (NÃO http.method)
- url.path (NÃO http.url)
- http.response.status_code (NÃO http.status_code)
- db.system (para traces SQLAlchemy: "postgresql")
- db.statement (para traces SQLAlchemy: a query SQL)

ARQUIVO 2 — Adições de métricas (integrar em app/main.py):

Adicionar no topo de app/main.py, ANTES da definição de routes:
```python
from app.telemetry import setup_telemetry
setup_telemetry(app_name="app-api", endpoint="http://localhost:4317")
```

Adicionar código do middleware se não estiver integrado no telemetry.py.

ARQUIVO 3 — Atualizações necessárias:

requirements.txt — adicionar (NÃO substituir):
```
opentelemetry-api>=1.20.0
opentelemetry-sdk>=1.20.0
opentelemetry-exporter-otlp-proto-grpc>=1.20.0
opentelemetry-instrumentation-fastapi>=0.41b0
opentelemetry-instrumentation-sqlalchemy>=0.41b0
opentelemetry-instrumentation-redis>=0.41b0
```

Dockerfile — adicionar variáveis de ambiente no stage runtime:
```dockerfile
ENV OTEL_TRACES_EXPORTER=otlp
ENV OTEL_METRICS_EXPORTER=otlp
ENV OTEL_EXPORTER_OTLP_ENDPOINT=otel-collector.observability.svc.cluster.local:4317
ENV OTEL_EXPORTER_OTLP_PROTOCOL=grpc
ENV OTEL_RESOURCE_ATTRIBUTES=service.name=app-api,service.version=1.0.0,deployment.environment=dev
```

K8s — o serviço otel-collector já está no namespace observability (referencia/k8s/observability/otel-collector.yml). A app no namespace mba-cluster se comunica via FQDN: otel-collector.observability.svc.cluster.local:4317.

ARQUIVO 4 — tests/test_otel_instrumentation.py (Testes de validação da instrumentação):

Gerar testes pytest que validam:
1. Imports corretos: FastAPIInstrumentor importado de opentelemetry.instrumentation.fastapi (NÃO de opentelemetry.ext.asgi)
2. Namespace não-deprecado: testar que opentelemetry.ext.asgi raises ImportError
3. telemetry.py usa opentelemetry.instrumentation.* (NÃO opentelemetry.ext.*)
4. Histogram http.server.request.duration existe com nome correto e buckets
5. Counter http.server.request.count existe com nome correto
6. Labels do counter: http.request.method, url.path, http.response.status_code
7. OTLP gRPC exporter importado de opentelemetry.exporter.otlp.proto.grpc
8. BatchSpanProcessor configurado
9. Resource attributes: service.name=app-api, service.version=1.0.0
10. Semantic conventions: http.request.method, url.path, http.response.status_code (NÃO http.method, http.url, http.status_code)
11. gen_ai.* attributes definidos: gen_ai.system, gen_ai.request.model, gen_ai.usage.input_tokens, gen_ai.usage.output_tokens, gen_ai.tool.name
12. Deprecados NÃO usados: http.method, http.url, http.status_code

ARQUIVO 5 — .github/workflows/validate_otel.yml (GitHub Actions CI para self-hosted macOS):

Workflow minimalista:
1. runs-on: self-hosted (NUNCA ubuntu-latest)
2. NAO usar actions/setup-python — python3 ja esta no sistema
3. NAO usar ruff ou pytest direto no PATH — usar SEMPRE python3 -m ruff e python3 -m pytest
4. Trigger: push para main e pull_request para main
5. Steps:
   - uses: actions/checkout@v4
   - python3 -m pip install -r requirements.txt
   - python3 -m pip install ruff pytest
   - python3 -m ruff check app/ tests/
   - python3 -m pytest tests/ -v

IMPORTANTE: Em self-hosted macOS, comandos como `ruff` e `pytest` podem nao estar no PATH. Usar SEMPRE `python3 -m ruff` e `python3 -m pytest`.

REQUISITOS GERAIS:
- Seguir OpenTelemetry Semantic Conventions v1.23+ para nomes de métricas e atributos
- Histogram de latência com buckets que suportam cálculo de p50, p95 e p99 (buckets de 5ms a 10s)
- Counter de requests com labels que permitem filtrar por método, endpoint e status code
- Export via OTLP gRPC (porta 4317) para o Collector — NÃO usar HTTP (porta 4318) como default
- Resource attributes com service.name, service.version e deployment.environment
- Middleware FastAPI que registra latência e count para cada request automaticamente
- Código defensivo: try/except na inicialização do OTel para não crashar a app se o Collector estiver down
- Logging de erros de exportação para facilitar debugging

REGRAS DE LINT (ruff):
- NÃO deixar imports nao utilizados (F401). So importe o que for efetivamente usado no codigo.
- NAO usar sintaxe invalida em strings — strings raw Python devem ser r"..." ou r'...' (prefixo r antes de aspas).
- Se um modulo e um pacote (pasta com __init__.py), importar com `from telemetry import setup_telemetry` (NAO `from app.telemetry`).
- Todas as listas de padrões regex/PromQL em Python devem usar strings raw (r"...") para evitar erros de sintaxe.

FORMATO DE SAÍDA: Crie os arquivos `app/telemetry.py`, `tests/test_otel_instrumentation.py`, `.github/workflows/validate_otel.yml` e atualize `requirements.txt`, `app/main.py` e `Dockerfile` diretamente. Não explique o código, apenas gere os arquivos completos.
