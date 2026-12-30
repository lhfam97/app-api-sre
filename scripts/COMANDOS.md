# Módulo 1 (Introdução): comandos das aulas

Reconstruídos a partir da transcrição. Rode os comandos na raiz do repositório; os
caminhos `prompts/` e `skills/` são relativos a esta pasta (`scripts/`). O namespace é `demo-app-mba`.

## 1. App local (Postgres e Redis em Docker)

```bash
./infra-local.sh up
python3 -m app.main
curl http://localhost:8000/health
```

## 2. Imagem Docker

Gere o `Dockerfile` com `prompts/01-dockerfile.md`.

```bash
docker build -t app-api:latest .
docker images
```

## 3. Docker Compose

Gere o `docker-compose.yml` com `prompts/02-docker-compose.md`. Pare antes o
`infra-local.sh` (`./infra-local.sh down`): os dois usam as portas 5432 e 6379.

```bash
docker compose up -d
docker compose ps
```

## 4. Kubernetes (k3d)

Gere os manifests com `prompts/03-kubernetes-manifests.md`.

Troque `<cluster>` pelo nome do seu cluster (`k3d cluster list`). O workflow de
deploy do repositório espera `mba-cluster`.

```bash
k3d image import app-api:latest -c <cluster>

kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secret.yaml
kubectl apply -f k8s/postgresql-statefulset.yaml
kubectl apply -f k8s/redis-statefulset.yaml

kubectl wait --for=condition=ready pod -l app=postgresql -n demo-app-mba --timeout=120s
kubectl wait --for=condition=ready pod -l app=redis -n demo-app-mba --timeout=120s

kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
kubectl apply -f k8s/hpa.yaml
kubectl apply -f k8s/networkpolicy.yaml

kubectl get pods -n demo-app-mba
```

Se o `deployment.yaml` falhar por causa de `readOnlyRootFilesystem` (acontece na
aula), mova o campo do `securityContext` do pod para o `securityContext` do container.

## 5. Acesso e logs

```bash
# cada port-forward ocupa um terminal
kubectl port-forward svc/app-api-service -n demo-app-mba 8000:8000
kubectl port-forward svc/postgresql-svc -n demo-app-mba 5432:5432

kubectl logs -l app=app-api -n demo-app-mba --tail=100
```

## 6. Runbook, design doc e skills

- `prompts/04-runbook.md` gera `runbooks/api-runbook.md`
- `prompts/05-design-doc.md` gera `docs/design-doc.md`
- Para usar as skills, rode o comando abaixo na raiz do repositório, reinicie o OpenCode
  e escolha `readiness-checklist` ou `sli-slo-mapping` em `/skills`:

```bash
mkdir -p .opencode && cp -r scripts/skills .opencode/
```
