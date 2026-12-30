Gere os manifests Kubernetes YAML para a seguinte aplicação FastAPI e suas dependências (PostgreSQL e Redis). Os SLOs devem informar a configuração dos resources, probes e HPA. Todos os recursos no namespace demo-app-mba.

CONTEXTO DA APLICAÇÃO:
- Nome: app-api
- Imagem Docker: app-api:latest
- Container port: 8000
- Replicas desejadas: mínimo 2
- Namespace: demo-app-mba

SLOs DE PRODUÇÃO (devem informar a configuração):
- Disponibilidade ≥ 99.9% → HPA escala antes de saturar
- Latência p99 < 500ms → HPA escala quando latência se aproxima de 400ms
- Latência p95 < 200ms → resource limits devem suportar esse target
- Error rate < 0.1% → probes configurados para detectar erros cedo

DEPENDÊNCIAS:
- PostgreSQL 15: a aplicação aceita DATABASE_URL completa OU variáveis separadas (POSTGRES_HOST, POSTGRES_PORT, POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB). No K8s, use configMapRef para as variáveis separadas e secretRef para credenciais.
- IMPORTANTE: DATABASE_URL DEVE usar o driver asyncpg: postgresql+asyncpg:// (NÃO postgresql://). O app usa SQLAlchemy async.
- Redis 7: a aplicação aceita REDIS_URL completa OU variáveis separadas (REDIS_HOST, REDIS_PORT). No K8s, passe ambas as formas.
- ConfigMap "app-api-config" com:
  * POSTGRES_HOST=postgresql-svc (service name no K8s)
  * POSTGRES_PORT=5432
  * POSTGRES_DB=mbaapi
  * REDIS_HOST=redis-svc (service name no K8s)
  * REDIS_PORT=6379
  * DATABASE_URL=postgresql+asyncpg://mbauser:mbapass@postgresql-svc:5432/mbaapi
  * REDIS_URL=redis://redis-svc:6379/0
- Secret "app-api-secrets" com:
  * POSTGRES_USER=mbauser
  * POSTGRES_PASSWORD=mbapass

MANIFESTS A GERAR:

0. namespace.yaml — Namespace "demo-app-mba":
   - Nome: demo-app-mba
   - Labels: name=demo-app-mba

1. postgresql-statefulset.yaml — StatefulSet "postgresql":
   - Namespace: demo-app-mba
   - Image: postgres:15-alpine
   - Container name: postgresql
   - Replicas: 1
   - Service name: postgresql-svc (ClusterIP, porta 5432)
   - Environment:
     * POSTGRES_USER=mbauser (do Secret)
     * POSTGRES_PASSWORD=mbapass (do Secret)
     * POSTGRES_DB=mbaapi
   - VolumeClaimTemplate: 1Gi, storageClassName: local-path (padrão do k3d)
   - Liveness probe: pg_isready -U mbauser -d mbaapi, initialDelaySeconds=30, periodSeconds=10
   - Readiness probe: pg_isready -U mbauser -d mbaapi, initialDelaySeconds=5, periodSeconds=10
   - Resource requests: cpu=100m, memory=128Mi
   - Resource limits: cpu=500m, memory=256Mi
   - Label: app=postgresql

2. redis-statefulset.yaml — StatefulSet "redis":
   - Namespace: demo-app-mba
   - Image: redis:7-alpine
   - Container name: redis
   - Replicas: 1
   - Service name: redis-svc (ClusterIP, porta 6379)
   - Liveness probe: redis-cli ping, initialDelaySeconds=15, periodSeconds=10
   - Readiness probe: redis-cli ping, initialDelaySeconds=5, periodSeconds=10
   - Resource requests: cpu=50m, memory=64Mi
   - Resource limits: cpu=200m, memory=128Mi
   - Label: app=redis

3. deployment.yaml — Deployment "app-api-deployment":
   - Labels: app=app-api, tier=backend, namespace: demo-app-mba
   - Replicas: 2
   - Image: app-api:latest, imagePullPolicy: IfNotPresent (k3d local)
   - Container port: 8000
   - Resource requests: cpu=100m, memory=128Mi
   - Resource limits: cpu=500m, memory=512Mi (512Mi alinhado com SLO — suporta p99 < 500ms sem OOMKilled)
   - Liveness probe: HTTP GET /health, port 8000, initialDelaySeconds=10, periodSeconds=30, timeoutSeconds=5, failureThreshold=3
   - Readiness probe: HTTP GET /health, port 8000, initialDelaySeconds=5, periodSeconds=10, timeoutSeconds=3, failureThreshold=3
   - envFrom: configMapRef name=app-api-config e secretRef name=app-api-secrets
   - Security context: runAsNonRoot=true, runAsUser=1000, readOnlyRootFilesystem=true (exceto /tmp e /run)
   - Volume mounts: emptyDir para /tmp e /run

4. service.yaml — Service "app-api-service":
   - Namespace: demo-app-mba
   - Type: ClusterIP
   - Selector: app=app-api
   - Port: 8000 → targetPort 8000
   - Nome da port: http

5. hpa.yaml — HorizontalPodAutoscaler "app-api-hpa":
   - Namespace: demo-app-mba
   - ScaleTargetRef: Deployment app-api-deployment
   - Min replicas: 2
   - Max replicas: 10
   - Metrics:
     * Resource: cpu, targetAverageUtilization=70% (satura a 70% → escala antes de impactar SLO de p99)
     * Pods: cpu, type=AverageValue, averageValue=350m (70% de 500m limit)
   - Behavior: scaleUp stabilizationWindowSeconds=60, scaleDown stabilizationWindowSeconds=300

6. networkpolicy.yaml — NetworkPolicy "app-api-netpol":
   - Namespace: demo-app-mba
   - Pod selector: app=app-api
   - PolicyTypes: Ingress, Egress
   - Ingress rules:
     * Allow from pods with tier=frontend on port 8000
     * Allow from pods with app=prometheus on port 8000 (para scrape /metrics)
     * Allow from namespace with label kubernetes.io/metadata.name=kube-system on port 8000 (Traefik, que atende o Ingress)
   - Egress rules:
     * Allow DNS (port 53 UDP/TCP) to namespace with label kubernetes.io/metadata.name=kube-system
     * Allow PostgreSQL (port 5432 TCP) to pods with app=postgresql
     * Allow Redis (port 6379 TCP) to pods with app=redis
     * Allow OTLP (port 4317 TCP) to pods with app=otel-collector

7. configmap.yaml — ConfigMap "app-api-config":
   - Namespace: demo-app-mba
   - Data: todas as variáveis não-sensíveis listadas acima

8. secret.yaml — Secret "app-api-secrets":
   - Namespace: demo-app-mba
   - Type: Opaque
   - Data: POSTGRES_USER e POSTGRES_PASSWORD (base64 encoded)

9. ingress.yaml — Ingress "app-api-ingress":
   - apiVersion: networking.k8s.io/v1
   - Namespace: demo-app-mba
   - Annotation: traefik.ingress.kubernetes.io/router.entrypoints: web
   - Host: app-api.test
   - Path: / (pathType: Prefix) → Service app-api-service, porta 8000

ORDEM DE APLICAÇÃO (importante para k3d):
1. kubectl apply -f k8s/namespace.yaml
2. kubectl apply -f k8s/configmap.yaml
3. kubectl apply -f k8s/secret.yaml
4. kubectl apply -f k8s/postgresql-statefulset.yaml
5. kubectl apply -f k8s/redis-statefulset.yaml
6. Aguardar postgresql e redis ficarem ready: kubectl get pods -n demo-app-mba -w
7. kubectl apply -f k8s/deployment.yaml
8. kubectl apply -f k8s/service.yaml
9. kubectl apply -f k8s/hpa.yaml
10. kubectl apply -f k8s/networkpolicy.yaml
11. kubectl apply -f k8s/ingress.yaml

FORMATO DE SAÍDA: Crie os arquivos diretamente: `k8s/namespace.yaml`, `k8s/postgresql-statefulset.yaml`, `k8s/redis-statefulset.yaml`, `k8s/deployment.yaml`, `k8s/service.yaml`, `k8s/hpa.yaml`, `k8s/networkpolicy.yaml`, `k8s/configmap.yaml`, `k8s/secret.yaml` e `k8s/ingress.yaml`. Não explique o código, apenas gere os arquivos completos. Todos os manifests DEVEM incluir `namespace: demo-app-mba`.
