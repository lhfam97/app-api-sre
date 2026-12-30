<!-- Fins de linha cortados na tela e RECONSTRUIDOS: service pipelines e portas do otel-collector; NEXTAUTH_URL;
     ClusterRole do mcpo (conferido com o mcpo.yml gerado na aula); WEBUI_SECRET_KEY; aviso da porta 8080. -->
Gere os manifests Kubernetes para a stack completa de observabilidade organizados em 2 namespaces. Os manifests devem ser CONSISTENTES com a arquitetura final do modulo.

CONTEXTO DA APLICACAO:
- Nome: app-api
- Framework: FastAPI + Uvicorn, Python 3.11
- Arquivo de entrada: app/main.py (funcao main:app)
- Porta: 8000
- Banco: PostgreSQL 15 via SQLAlchemy Async
- Cache: Redis 7
- SLOs: disponibilidade >= 99.9%, p99 < 500ms, p95 < 200ms, error rate < 0.1%
- Instrumentacao: OpenTelemetry SDK com export OTLP gRPC para otel-collector.observability.svc.cluster.local:4317
- Cluster: k3d (Kubernetes local)

ARQUITETURA — DOIS NAMESPACES:

**Namespace observability** (stack de infraestrutura):
- Prometheus → coleta metrics via scrape do OTel Collector
- Grafana → dashboards unificados, datasources apontando para Prometheus, Tempo e Loki (mesmo namespace)
- Tempo → backend de traces, recebe via OTLP gRPC :4319
- Loki → backend de logs, recebe push do OTel Collector
- OTel Collector → hub central, recebe em :4317 (gRPC) / :4318 (HTTP) / :8889 (metrics)

**Namespace openwebui** (camada de LLM/conversacao):
- Open WebUI → interface conversacional, envia traces para OTel Collector (cross-namespace) e LangFuse (mesmo namespace via Filter SDK)
- mcpo → MCP proxy com K8s/Prometheus/Loki servers, usa ServiceAccount com ClusterRole para acessar o cluster
- LangFuse → observabilidade de LLMs, recebe traces via Filter SDK (NAO via OTel Collector)
- LangFuse DB → PostgreSQL para LangFuse

ARQUITETURA — DOIS PIPELINES DE TRACE:
1. Pipeline de Infraestrutura (OTel):
   App (OTel SDK) → OTel Collector (:4317) → Tempo (:3200) + Prometheus (:9090) + Loki (:3100)
2. Pipeline de LLM (LangFuse Filter):
   Open WebUI (Filter Function) → Langfuse SDK → LangFuse (:3000)

O OTel Collector NAO envia para LangFuse. O Open WebUI Filter envia DIRETAMENTE via SDK.

COMUNICACAO CROSS-NAMESPACE:
- open-webui (openwebui) → otel-collector (observability): otel-collector.observability.svc.cluster.local:4317
- mcpo (openwebui) → prometheus (observability): prometheus.observability.svc.cluster.local:9090
- mcpo (openwebui) → loki (observability): loki.observability.svc.cluster.local:3100
- open-webui (openwebui) → langfuse (openwebui): langfuse:3000 (mesmo namespace, short name)
- mcpo (openwebui) → API K8s: usa ServiceAccount com ClusterRole (in-cluster config)
- open-webui (openwebui) → LM Studio (host): host.k3d.internal:1234

SERVICOS — NAMESPACE OBSERVABILITY:

1. prometheus (Prometheus):
   - Image: prom/prometheus:v2.51.0
   - ConfigMap: prometheus-config com prometheus.yml
   - Scrape configs: job_name otel-collector targets ['otel-collector:8889'], job_name app-api targets ['otel-collector:8889']
   - Args: --config.file=/etc/prometheus/prometheus.yml --storage.tsdb.retention.time=30d --enable-feature=exemplar-storage
   - Service: porta 9090
   - Volume: emptyDir para data

2. grafana (Grafana):
   - Image: grafana/grafana:10.4.1
   - ConfigMap: grafana-datasources com datasources.yml
   - Datasources: Prometheus http://prometheus:9090 (isDefault), Tempo http://tempo:3200, Loki http://loki:3100
   - Env: GF_SECURITY_ADMIN_USER=admin, GF_SECURITY_ADMIN_PASSWORD=admin, GF_AUTH_ANONYMOUS_ENABLED=false
   - Service: porta 3000
   - Volume: emptyDir para /var/lib/grafana

3. tempo (Grafana Tempo):
   - Image: grafana/tempo:2.6.0
   - ConfigMap: tempo-config com tempo.yml
   - OTLP receiver gRPC endpoint 0.0.0.0:4319 (interno)
   - HTTP endpoint 0.0.0.0:3200
   - Service: portas 3200 (http) e 4319 (otlp-grpc)
   - Volume: emptyDir para /var/tempo

4. loki (Grafana Loki):
   - Image: grafana/loki:2.9.4
   - ConfigMap: loki-config com loki.yml
   - HTTP porta 3100, gRPC porta 9096
   - Service: porta 3100
   - Volume: emptyDir para /loki

5. otel-collector (OTel Collector):
   - Image: otel/opentelemetry-collector-contrib:0.96.0
   - ConfigMap: otel-collector-config com otel-collector.yml
   - Receivers: otlp (grpc :4317, http :4318)
   - Processors: batch (timeout: 5s, send_batch_size: 1024), memory_limiter (limit_percentage: 80, spike_limit_percentage: 25)
   - Exporters:
     * otlp/tempo (endpoint: http://tempo:4319, tls: insecure) — traces para Tempo
     * prometheusremotewrite (endpoint: http://prometheus:9090/api/v1/write, resource_to_telemetry_conversion: enabled) — metrics para Prometheus
     * loki (endpoint: http://loki:3100/loki/api/v1/push, default_labels_enabled: exporter false) — logs para Loki
   - Service pipelines: traces (otlp → otlp/tempo), metrics (otlp → prometheusremotewrite), logs (otlp → loki)
   - Portas: 4317 (gRPC), 4318 (HTTP), 8889 (metrics)
   - IMPORTANTE: NENHUM exporter para LangFuse

SERVICOS — NAMESPACE OPENWEBUI:

6. langfuse (LangFuse v2):
   - Image: langfuse/langfuse:2
   - Env: DATABASE_URL=postgresql://langfuse:langfuse@langfuse-db:5432/langfuse, NEXTAUTH_SECRET, SALT, NEXTAUTH_URL=http://localhost:3000
   - Service: porta 3000
   - Depends on: langfuse-db

7. langfuse-db (PostgreSQL para LangFuse):
   - Image: postgres:16-alpine
   - Env: POSTGRES_USER=langfuse, POSTGRES_PASSWORD=langfuse, POSTGRES_DB=langfuse
   - PVC: langfuse-db-data (1Gi)
   - Service: porta 5432

8. mcpo (MCP proxy — Kubernetes + Prometheus + Loki):
   - Image: mcpo:latest (build local com Dockerfile em referencia/k8s/mcpo.Dockerfile, import k3d)
   - imagePullPolicy: Never
   - ConfigMap: mcpo-config com mcpo-config.json
   - mcpo-config.json com 3 MCP servers:
     * kubernetes: command npx -y @strowk/mcp-k8s (sem KUBECONFIG — usa in-cluster config)
     * prometheus: command npx -y mcp-prometheus, env PROMETHEUS_URL=http://prometheus.observability.svc.cluster.local:9090
     * loki: command npx -y @elad12390/loki-mcp, env LOKI_URL=http://loki.observability.svc.cluster.local:3100
   - ServiceAccount: mcpo (com ClusterRole mcpo-reader e ClusterRoleBinding)
   - ClusterRole: pods, pods/log, events, namespaces, services, configmaps (get, list, watch), deployments, replicasets, statefulsets, daemonsets (get, list, watch), jobs, cronjobs (get, list, watch)
   - Service: porta 8000

9. open-webui (Open WebUI):
   - Image: ghcr.io/open-webui/open-webui:latest
   - Env: OPENAI_API_BASE_URL=http://host.k3d.internal:1234/v1, OPENAI_API_KEY=lm-studio, WEBUI_AUTH=false, WEBUI_SECRET_KEY=change-me
   - PVC: open-webui-data (1Gi)
   - Service: porta 8080

ARQUIVO 1 — referencia/k8s/observability/namespace.yml (Namespace observability):
```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: observability
  labels:
    app.kubernetes.io/part-of: observability-stack
```

ARQUIVO 2 — referencia/k8s/observability/ingress.yml (Ingress para servicos de observabilidade):

Hosts: grafana.test -> grafana:3000, prometheus.test -> prometheus:9090, tempo.test -> tempo:3200, loki.test -> loki:3100
Anotacao: traefik.ingress.kubernetes.io/router.entrypoints: web

ARQUIVO 3 — referencia/k8s/openwebui/namespace.yml (Namespace openwebui):
```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: openwebui
  labels:
    app.kubernetes.io/part-of: observability-stack
```

ARQUIVO 4 — referencia/k8s/openwebui/ingress.yml (Ingress para servicos openwebui):

Hosts: langfuse.test -> langfuse:3000, webui.test -> open-webui:8080, mcpo.test -> mcpo:8000
Anotacao: traefik.ingress.kubernetes.io/router.entrypoints: web

ARQUIVO 5 — referencia/k8s/deploy.sh (Script de deploy automatizado):

O script DEVE seguir esta ordem:
1. Verificar cluster k3d ja existente (NAO criar novo — o cluster ja deve existir do Modulo 1)
2. Verificar se a porta 8080 esta mapeada no LoadBalancer: checar com `k3d cluster list` se ha portMappings. Se nao houver, avisar que o Ingress nao vai funcionar e sugerir recriar o cluster
3. Criar namespaces ANTES de qualquer outro deploy: kubectl apply -f observability/namespace.yml e kubectl apply -f openwebui/namespace.yml
4. Build e import da imagem mcpo
5. Aplicar stack de observability: kubectl apply -f observability/
6. Aplicar stack openwebui: kubectl apply -f openwebui/
7. Aguardar pods Ready
8. Mostrar status dos pods
9. Instrucoes de /etc/hosts: adicionar "127.0.0.1 grafana.test prometheus.test tempo.test loki.test langfuse.test webui.test mcpo.test"
10. Mostrar URLs de acesso (http://grafana.test:8080, etc.)

ARQUIVO 6 — referencia/k8s/mcpo.Dockerfile (Dockerfile simplificado para a imagem mcpo):
```dockerfile
FROM python:3.12-slim
RUN apt-get update && \
    apt-get install -y --no-install-recommends curl && \
    curl -fsSL https://deb.nodesource.com/setup_20.x | bash - && \
    apt-get install -y --no-install-recommends nodejs && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir mcpo
WORKDIR /app
ENTRYPOINT ["mcpo", "--config", "/app/mcpo-config.json", "--port", "8000"]
```

ARQUIVOS 7-11 — Manifests dos servicos (referencia/k8s/observability/ e referencia/k8s/openwebui/):

Cada servico deve ter seu proprio arquivo YAML com ConfigMap + Deployment + Service separados por ---, conforme especificado acima.

REQUISITOS:
- NAO ha servico pipelines — o Filter roda DENTRO do Open WebUI
- NAO ha servico app-api nestes manifests — a app roda separadamente no namespace mba-app
- O OTel Collector NAO exporta para LangFuse
- LangFuse recebe traces DIRETAMENTE do Filter SDK (dentro do Open WebUI)
- mcpo NAO precisa de kubeconfig montado — usa ServiceAccount com ClusterRole (in-cluster config)
- Acesso externo via Ingress (Traefik, ja incluido no k3d) — NAO usa port-forward
- k3d cluster ja existe (criado no Modulo 1) — o script NAO cria cluster, apenas verifica que existe
- O script de deploy CRIA OS NAMESPACES PRIMEIRO, antes de qualquer outro recurso
- Adicionar ao /etc/hosts: 127.0.0.1 grafana.test prometheus.test tempo.test loki.test langfuse.test webui.test mcpo.test
- mcpo imagem importada via `k3d image import mcpo:latest -c mba-cluster`
- Para acesso externo ao LM Studio a partir do pod, usar host.k3d.internal (equivalente K8s do host.docker.internal)
- Todas as configs (prometheus.yml, tempo.yml, loki.yml, otel-collector.yml, datasources.yml, mcpo-config.json) devem ser ConfigMaps montados nos pods

ACESSOS (todos na porta 8080 via Ingress, sem port-forward):
- Grafana:     http://grafana.test:8080 (admin/admin)
- Prometheus:  http://prometheus.test:8080
- Tempo:       http://tempo.test:8080
- Loki:        http://loki.test:8080
- LangFuse:    http://langfuse.test:8080
- Open WebUI:  http://webui.test:8080
- mcpo:        http://mcpo.test:8080

FORMATO DE SAIDA: Crie cada arquivo diretamente no caminho especificado dentro de referencia/k8s/. Alem dos manifests, gere tambem:
- referencia/k8s/mcpo.Dockerfile (Dockerfile simplificado para a imagem mcpo: Python 3.12 + Node 20 + mcpo via pip, ENTRYPOINT com --config /app/mcpo-config.json --port 8000)
- referencia/k8s/deploy.sh (script que verifica cluster, cria namespaces, build/import mcpo, kubectl apply e instrucoes de /etc/hosts)

Nao explique o codigo, apenas gere os arquivos completos.
