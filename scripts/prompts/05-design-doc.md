Gere um Design Document para a aplicação FastAPI abaixo. O documento deve consolidar arquitetura, dependências, SLOs, alertas e decisões de deploy/rollback.

CONTEXTO DA APLICAÇÃO:
- Nome: app-api
- Tipo: API REST em Python 3.11 com FastAPI
- Endpoints: /health (health check), /api/v1/items (CRUD), /metrics (Prometheus)
- Banco de dados: PostgreSQL 15 via SQLAlchemy Async
- Cache: Redis 7 para sessões e cache de responses
- Observabilidade: OpenTelemetry SDK + Prometheus + Grafana + LangFuse
- Container: Dockerfile multistage (python:3.11-slim), non-root user mbauser
- Orquestração: Kubernetes (k3d), Deployment + Service + HPA + NetworkPolicy
- CI/CD: GitHub Actions
- LLM backend: LM Studio com Qwen ou Gemma (local, gratuito)

SLOs DE PRODUÇÃO:
- Disponibilidade ≥ 99.9% (error rate < 0.1%)
- Latência p99 < 500ms
- Latência p95 < 200ms
- Error budget: 43.2 min/mês (0.1% × 43200 min)

SEÇÕES OBRIGATÓRIAS:

1. Visão Geral
   - Descrição do serviço e propósito
   - Owners (time SRE)
   - Status (em desenvolvimento, staging, produção)
   - Links relevantes (repo, dashboard Grafana, runbook)

2. Arquitetura
   - Diagrama em texto dos componentes (app → PostgreSQL, Redis, OTel Collector → Prometheus, Grafana, LangFuse)
   - Fluxo de dados: request → FastAPI → PostgreSQL/Redis → response
   - Fluxo de métricas: app → OTLP → Collector → Prometheus → Grafana

3. Dependências
   - PostgreSQL: versão, localização, SLA, impacto se indisponível
   - Redis: versão, localização, SLA, impacto se indisponível
   - OTel Collector: versão, impacto se indisponível (métricas param mas app funciona)
   - LM Studio: versão, impacto se indisponível (agentes param mas app funciona)

4. SLOs com Targets
   - Tabela com cada SLO, SLI associado, target e error budget
   - Incluir derivacao: "99.9% disponibilidade → 0.1% error rate → 43.2 min/mês budget"
   - Burn rate thresholds: 14.4x (5min) e 6x (30min)

5. Alertas Configurados
   - Alerta 1: error_rate > 0.05% sustained por 5min → WARNING
   - Alerta 2: error_rate > 0.1% sustained por 5min → CRITICAL (SLO violado)
   - Alerta 3: p99 latency > 400ms sustained por 10min → WARNING
   - Alerta 4: p99 latency > 500ms sustained por 5min → CRITICAL (SLO violado)
   - Alerta 5: pod restart > 2 em 10min → WARNING
   - Alerta 6: HPA at max replicas → WARNING (saturação iminente)

6. Procedimentos de Deploy e Rollback
   - Deploy: git push → GitHub Actions → build Docker → push image → kubectl apply → verify health
   - Rollback: kubectl rollout undo → verify health → check SLO metrics
   - Critério de rollback: p99 > 500ms por 5min OU error rate > 0.1% por 5min
   - Janela de rollback: automático se SLO violado, manual se apenas warning

7. Lições Aprendidas
   - Seção placeholder para preencher após incidentes reais
   - Formato: data | incidente | lição | action item

FORMATO DE SAÍDA: Crie o arquivo `docs/design-doc.md` diretamente. Não explique o código, apenas gere o arquivo completo.
