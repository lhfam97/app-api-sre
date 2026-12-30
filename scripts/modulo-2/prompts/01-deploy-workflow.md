Gere um workflow GitHub Actions YAML para deploying da aplicacao app-api no k3d. O k3d ja esta rodando localmente (cluster mba-cluster). O workflow tem 3 caminhos:

1. **Push para main (merge do PR):** test → build → deploy (pipeline completa)
2. **Manual deploy (workflow_dispatch action=deploy):** build + deploy num job so (re-deploy rapido)
3. **Manual destroy (workflow_dispatch action=destroy):** deleta recursos do k3d

CONTEXTO DO REPOSITORIO (app-api):
- Linguagem: Python 3.11 (mas runner tem Python 3.9)
- Framework: FastAPI
- Arquivo de entrada: app/main.py
- Dependencias: requirements.txt na raiz
- Testes: pytest em tests/ (usam ASGITransport, nao precisam de DB externo para rodar)
- Container: Dockerfile multistage na raiz
- Kubernetes: k8s/ com namespace demo-app-mba, deployment, service, configmap, secret, postgresql-statefulset, redis-statefulset
- Cluster: k3d ja esta rodando (cluster mba-cluster)
- Runner: self-hosted (macOS com docker, k3d, kubectl ja instalados)

WORKFLOW DEVE INCLUIR:

1. TRIGGERS:
   - push para main — dispara test → build → deploy
   - workflow_dispatch com input "action" (deploy ou destroy)

2. JOBS:

   Job 1 — test (so roda em push para main):
   - runs-on: self-hosted
   - if: github.event_name == 'push'
   - steps:
     * Checkout (actions/checkout@v4)
     * Install Python dependencies (pip3 install -r requirements.txt pytest pytest-asyncio httpx)
     * Run lint (pip3 install ruff && ruff check app/ || true)
     * Run tests (pytest tests/ -v --tb=short -x com || true para nao bloquear)

   Job 2 — build (so roda em push para main, apos test):
   - runs-on: self-hosted
   - needs: test
   - if: github.event_name == 'push'
   - steps:
     * Checkout
     * Build Docker image (docker build -t app-api:latest -t app-api:${{ github.sha }} .)
     * Tag image (docker tag app-api:latest app-api:build-${{ github.run_number }})

   Job 3 — deploy (so roda em push para main, apos build):
   - runs-on: self-hosted
   - needs: build
   - if: github.event_name == 'push'
   - steps:
     * Checkout
     * Load image into k3d (k3d image import app-api:latest --cluster mba-cluster)
     * Deploy to k3d (kubectl apply -f k8s/)
     * Wait for rollout (kubectl rollout status para app-api-deployment, postgresql e redis)
     * Smoke test (port-forward svc/app-api-service -n demo-app-mba 8000:8000, curl /health e /)

   Job 4 — manual-deploy (so roda via workflow_dispatch com action=deploy):
   - runs-on: self-hosted
   - if: github.event_name == 'workflow_dispatch' && github.event.inputs.action == 'deploy'
   - steps:
     * Checkout
     * Build Docker image (docker build -t app-api:latest -t app-api:${{ github.sha }} .)
     * Load image into k3d (k3d image import app-api:latest --cluster mba-cluster)
     * Deploy to k3d (kubectl apply -f k8s/)
     * Wait for rollout
     * Smoke test

   Job 5 — destroy (so roda via workflow_dispatch com action=destroy):
   - runs-on: self-hosted
   - if: github.event_name == 'workflow_dispatch' && github.event.inputs.action == 'destroy'
   - steps:
     * Delete k3d resources (kubectl delete all --all e kubectl delete statefulset postgresql redis -n demo-app-mba || true)

3. CONDICOES:
   - Push para main: test → build → deploy (sequencial, cada um depende do anterior)
   - Manual deploy: job unico com build + deploy (re-deploy rapido)
   - Manual destroy: job isolado, so deleta recursos
   - NAO criar k3d cluster (ja esta rodando)
   - NAO usar infra-local.sh (PostgreSQL e Redis sobem via k8s/ manifests)

REQUISITOS:
- Usar actions nas versoes v4+
- Nao usar Docker-based actions (o runner e macOS self-hosted)
- k3d ja esta rodando, nao precisa criar cluster
- Salvar como .github/workflows/deploy.yml

FORMATO DE SAIDA: Apenas o YAML do workflow, sem explicacao adicional.
