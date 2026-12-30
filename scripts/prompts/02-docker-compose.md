Gere um arquivo docker-compose.yml para desenvolvimento local da seguinte aplicação FastAPI. O compose deve ser CONSISTENTE com o Dockerfile de produção e os manifests Kubernetes.

CONTEXTO DA APLICAÇÃO:
- Nome: app-api
- Framework: FastAPI + Uvicorn, Python 3.11
- Arquivo de entrada: app/main.py (função main:app)
- Porta: 8000
- Dependências: requirements.txt
- Banco de dados: PostgreSQL 15
- Cache: Redis 7
- SLOs: disponibilidade >= 99.9%, p99 < 500ms, p95 < 200ms, error rate < 0.1%

SERVIÇOS A INCLUIR:

1. app (aplicação FastAPI):
   - Build: context=., dockerfile=Dockerfile (usa o Dockerfile multistage que já existe)
   - Container name: app-api-dev
   - Ports: 8000:8000
   - Environment:
      * DATABASE_URL=postgresql+asyncpg://mbauser:mbapass@postgres:5432/mbaapi
      * REDIS_URL=redis://redis:6379/0
      * POSTGRES_HOST=postgres
      * POSTGRES_PORT=5432
      * POSTGRES_USER=mbauser
      * POSTGRES_PASSWORD=mbapass
      * POSTGRES_DB=mbaapi
      * REDIS_HOST=redis
      * REDIS_PORT=6379
      * PYTHONUNBUFFERED=1
      * OTEL_EXPORTER_OTLP_ENDPOINT=http://otel-collector:4317
   - Depends_on: postgres (condition: service_healthy), redis (condition: service_healthy)
   - Healthcheck: curl --fail http://localhost:8000/health, interval 30s, timeout 5s, retries 3, start_period 10s
   - Volumes: ./app:/app/app (hot reload em dev — mapeia o código local para o WORKDIR do container)
   - Networks: app-network

2. postgres (PostgreSQL 15):
   - Image: postgres:15-alpine
   - Container name: app-postgres-dev
   - Ports: 5432:5432
   - Environment:
     * POSTGRES_USER=mbauser
     * POSTGRES_PASSWORD=mbapass
     * POSTGRES_DB=mbaapi
   - Volumes: postgres-data:/var/lib/postgresql/data
   - Healthcheck: pg_isready -U mbauser -d mbaapi, interval 10s, timeout 5s, retries 5
   - Networks: app-network

3. redis (Redis 7):
   - Image: redis:7-alpine
   - Container name: app-redis-dev
   - Ports: 6379:6379
   - Healthcheck: redis-cli ping, interval 10s, timeout 5s, retries 5
   - Networks: app-network

REQUISITOS:
- Version: "3.8" ou superior
- Networks: definir app-network como driver bridge
- Volumes: definir postgres-data como driver local
- Consistência com produção: mesmas variáveis de ambiente (DATABASE_URL com +asyncpg, REDIS_URL, e variáveis separadas), mesmo health check (/health), mesma porta (8000)
- IMPORTANTE: DATABASE_URL DEVE usar o driver asyncpg: postgresql+asyncpg:// (NÃO postgresql://). O app usa SQLAlchemy async e precisa do driver correto.
- IMPORTANTE: As variáveis separadas (POSTGRES_HOST, etc.) DEVEM ser incluídas além de DATABASE_URL, pois a aplicação usa ambas. DATABASE_URL é prioridade, mas as variáveis separadas são usadas no banner de startup.
- Comando de start para dev com auto-reload: command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

FORMATO DE SAÍDA: Crie o arquivo `docker-compose.yml` diretamente na raiz do repositório. Não explique o código, apenas gere o arquivo completo.
