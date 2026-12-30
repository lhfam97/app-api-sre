Gere um Runbook Operacional completo para a aplicação FastAPI abaixo. O runbook DEVE referenciar os SLOs específicos em cada seção — não é um template genérico.

CONTEXTO DA APLICAÇÃO:
- Nome: app-api
- Tipo: API REST em Python 3.11 com FastAPI
- Endpoints: /health, /api/v1/items (GET, POST), /metrics
- Banco de dados: PostgreSQL 15 (namespace: demo-app-mba, service: postgresql-svc, porta: 5432)
- Cache: Redis 7 (namespace: demo-app-mba, service: redis-svc, porta: 6379)
- Cluster: k3d (Kubernetes local)
- Container image: app-api:latest
- Deployment: app-api-deployment, namespace: demo-app-mba

SLOs DA APLICAÇÃO:
- Disponibilidade ≥ 99.9% (error rate < 0.1%)
- Latência p99 < 500ms
- Latência p95 < 200ms
- Error budget: 43.2 minutos/mês

SEÇÕES OBRIGATÓRIAS DO RUNBOOK:

1. TÍTULO E METADADOS
   - Nome do serviço, owners (time SRE), última atualização, versão do runbook

2. SINTOMAS (o que o on-call observa)
   - Sintoma 1: Latência alta — p99 acima de 500ms (VIOLA SLO de p99 < 500ms)
   - Sintoma 2: Erros 5xx — error rate acima de 0.1% (VIOLA SLO de disponibilidade 99.9%)
   - Sintoma 3: Pod reiniciando — CrashLoopBackOff ou OOMKilled
   - Sintoma 4: Tráfego anômalo — drop > 50% ou spike > 200% em 5min

3. COMANDOS DE DIAGNÓSTICO (copiar e colar, prontos para execução)
   Para cada sintoma, incluir:
   - Comando kubectl (logs, describe, get events)
   - Query PromQL para correlacionar métricas
   - Comando curl para testar endpoint diretamente
   Exemplo de formato:
   ```bash
   # Verificar status dos pods
   kubectl get pods -l app=app-api -o wide

   # Ver logs dos pods
   kubectl logs -l app=app-api --tail=100

   # Query PromQL: latência p99 dos últimos 15min
   histogram_quantile(0.99, sum(rate(http_server_request_duration_seconds_bucket{job="app-api"}[15m])) by (le))
   ```

4. AÇÕES DE MITIGAÇÃO (passo a passo com comandos)
   - Rolling restart: `kubectl rollout restart deployment/app-api-deployment`
   - Scale up: `kubectl scale deployment/app-api-deployment --replicas=5`
   - Rollback: `kubectl rollout undo deployment/app-api-deployment`
   - Para cada ação, incluir: quando usar, comando exato, como verificar se funcionou

5. CRITÉRIOS DE ESCALONAMENTO
   - P1 (crítico): SLO violado + error budget abaixo de 25% → escalar imediatamente para SRE lead
   - P2 (alto): SLO violado + error budget entre 25-50% → escalar em 15min
   - P3 (médio): Sintoma detectado mas SLO não violado → monitorar e investigar
   - Incluir contatos de escalonamento (placeholder: [SRE_LEAD_EMAIL], [SRE_ONCALL_PAGER])

6. REFERÊNCIA AOS SLOs
   - Tabela com cada SLO, threshold de alerta (warning e critical) e error budget restante
   - Incluir burn rate: 14.4x fast burn (5min window) e 6x slow burn (30min window)

FORMATO DE SAÍDA: Crie o arquivo `runbooks/api-runbook.md` diretamente. Não explique o código, apenas gere o arquivo completo.
