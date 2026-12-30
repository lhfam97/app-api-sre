# Passo a passo: construir tudo do zero

Do Mac limpo até o agente que responde a incidentes, na ordem das aulas. Você gera cada arquivo com IA, aplica e confere antes de seguir.

| Parte | O que você constrói |
|---|---|
| [1](#parte-1-preparar-o-ambiente) | Docker, assistente de IA, LM Studio e a pasta de prática |
| [2](#parte-2-app-e-containers) | App local, Dockerfile e docker-compose |
| [3](#parte-3-kubernetes) | k3d e manifestos |
| [4](#parte-4-documentação-de-sre) | Runbook, design doc e skills |
| [5](#parte-5-cicd-e-segurança) | GitHub Actions, SonarQube, Trivy, agente e eval gate |
| [6](#parte-6-observabilidade) | OpenTelemetry, Prometheus, Grafana, Tempo e Loki |
| [7](#parte-7-agentes) | Open WebUI, Langfuse e agentes de consulta |
| [8](#parte-8-resposta-a-incidentes) | MCPs próprios, agentes de SRE e automations |
| [9](#parte-9-demo-final) | Incidente de ponta a ponta |

**Qual assistente usar.** O curso usa o OpenCode, mas você pode trocá-lo pelo **Claude Code** ou pelo **Codex**. Os prompts são os mesmos. Onde o guia disser "OpenCode", use o que você escolheu; a [etapa 1.5](#15-assistente-de-ia-opencode-claude-code-ou-codex) mostra o que muda.

**Como gerar os arquivos.** Em cada etapa, abra o assistente na raiz da pasta de prática e mande a mensagem indicada. O `@` anexa o prompt da aula. O texto completo de cada prompt está logo abaixo da mensagem, num bloco que abre com um clique, caso queira ler ou colar em outra IA. A IA nunca gera exatamente o mesmo arquivo, então compare com o pronto, que está no repositório `app-api-sre`.

**Trechos reconstruídos.** O vídeo não mostra tudo. No prompt da stack de observabilidade completei alguns fins de linha, e no do Postmortem Generator, o início até a seção 4.

**O que foi verificado:** o ponto de partida, o app com banco e cache, os testes e os MCPs. As partes com Docker, k3d, GitHub e LM Studio foram montadas a partir dos arquivos e das aulas, sem execução.

## Parte 1: Preparar o ambiente

### 1.1 Homebrew

Se ainda não tiver, instale por [brew.sh](https://brew.sh).

### 1.2 Docker

Instale o [OrbStack](https://orbstack.dev) ou o [Docker Desktop](https://www.docker.com/products/docker-desktop/), só um dos dois. Abra o aplicativo e confira:

```bash
docker info
docker compose version
```

### 1.3 Ferramentas de linha de comando

```bash
brew install git gh node python k3d kubectl k9s trivy actionlint sonar-scanner
npm install -g promptfoo
```

| Ferramenta | Usada em |
|---|---|
| `k3d`, `kubectl`, `k9s` | Parte 3 em diante |
| `gh`, `actionlint`, `trivy`, `sonar-scanner`, `promptfoo` | Parte 5 |

### 1.4 LM Studio

O LM Studio só é necessário a partir da parte 5. Dá para fazer as partes 1 a 4 sem ele.

1. Instale pelo site [lmstudio.ai](https://lmstudio.ai) e abra o aplicativo uma vez.

2. Baixe o modelo. O do curso é o `qwen/qwen3.5-35b-a3b`, que pede pelo menos 21 GB de memória só para ele. Com 32 GB ou menos no Mac, use o `qwen/qwen3.5-9b`:

   ```bash
   lms get qwen/qwen3.5-9b
   ```

   Se usar outro modelo, troque o nome em todo o guia.

3. Desligue o raciocínio (thinking). No aplicativo, abra **My Models**, selecione o modelo, vá na aba **Inference** e desligue **Enable Thinking**, em Custom Fields. Se essa opção não aparecer, na mesma aba abra o **Prompt Template** e acrescente esta primeira linha:

   ```text
   {%- set enable_thinking = false %}
   ```

4. Carregue o modelo com o contexto maior e ligue o servidor:

   ```bash
   lms unload --all
   lms load qwen/qwen3.5-9b --context-length 16384
   lms server start --port 1234
   ```

   O contexto é quanto texto o modelo considera de uma vez, somando pergunta e resposta. O Promptfoo reserva 10.000 tokens só para a resposta, por isso 16.384.

5. Confira:

   ```bash
   lms ps
   curl -s http://localhost:1234/v1/models
   curl -s http://localhost:1234/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"qwen/qwen3.5-9b","messages":[{"role":"user","content":"Responda apenas: ok"}]}'
   ```

   O raciocínio está desligado se `reasoning_content` não aparecer ou vier vazio, e se não houver `<think>` na resposta.

6. Só na parte 7: na aba **Developer**, nas configurações do servidor, ligue **Serve on Local Network**, para os pods acessarem o modelo.

### 1.5 Assistente de IA: OpenCode, Claude Code ou Codex

Instale só um. Ele cria os arquivos do projeto a partir dos prompts.

| | OpenCode (usado no curso) | Claude Code | Codex |
|---|---|---|---|
| Instalar | `npm install -g opencode-ai` | [Guia oficial](https://code.claude.com/docs/en/setup) | `npm install -g @openai/codex` |
| Abrir | `opencode` | `claude` | `codex` |
| Primeiro acesso | `/connect` e depois `/models` | Entrar com a conta Claude | Entrar com a conta ChatGPT |
| Pasta das skills (4.2) | `.opencode/skills` | `.claude/skills` | `.agents/skills` |

As mensagens do guia funcionam nos três. O `@` serve para anexar o arquivo; se ele não anexar, mande o caminho sem o `@` e peça para ler o arquivo, ou cole o texto do prompt.

No OpenCode, o professor usa o GLM-5.1 na aula dos manifestos de observabilidade. O modelo do LM Studio também aparece na lista, mas tende a errar mais em arquivos longos.

Trocar o assistente não dispensa o LM Studio: ele continua sendo o modelo do agente de segurança, do eval gate e dos agentes do Open WebUI.

### 1.6 Pasta de prática

O repositório `app-api-sre` já tem tudo pronto. Para gerar você mesmo, crie uma pasta ao lado dele, a partir do commit em que o professor limpou o projeto para gravar:

```bash
cd ~/Documents/Dev/source/repos/FullCycle/devops-ia/app-api-sre
mkdir ../app-api-pratica
git archive eb4ab5c | tar -x -C ../app-api-pratica
git archive main scripts | tar -x -C ../app-api-pratica
cp tests/test_items.py ../app-api-pratica/tests/

cd ../app-api-pratica
rm -rf Dockerfile docker-compose.yml k8s runbooks
git init -b main
git add .
git commit -m "chore: ponto de partida"
```

A cópia do `test_items.py` traz a versão corrigida, porque a original desse commit falha.

Daqui em diante, os comandos rodam na raiz de `app-api-pratica`.

**Prefere trabalhar direto no `app-api-sre`?** Funciona, mas os arquivos já existem e a IA vai sobrescrevê-los. Crie uma branch antes, com `git switch -c pratica`, e compare com `git diff main` em vez de `diff ../app-api-sre/...`. Nesse caso:

- pule os comandos `cp ../app-api-sre/...` e troque os `kubectl apply -f ../app-api-sre/k8s/...` por `git restore --source main k8s/networkpolicy.yaml` seguido do `apply` normal
- pule o `gh repo create` do 5.1, porque o repositório já existe, e leia o aviso sobre repositório público

## Parte 2: App e containers

### 2.1 Rodar o app local

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
./infra-local.sh up
python3 -m app.main
```

Em outro terminal:

```bash
curl -i http://localhost:8000/ready
```

Deve responder `"database":"connected"`. O aviso `Alembic: migration failed` é esperado: falta o `psycopg2`, e o app cria as tabelas de outro jeito.

Se aparecer `Transient error ... port=4318`, você está no `app-api-sre`, que já tem telemetria. O app funciona normalmente. Para esconder o aviso até a parte 6, inicie com `OTEL_SDK_DISABLED=true python3 -m app.main`.

Pare o app com Ctrl+C e libere as portas:

```bash
./infra-local.sh down
```

### 2.2 Gerar o Dockerfile

No assistente:

```text
Siga as instruções de @scripts/prompts/01-dockerfile.md
```

<details>
<summary><b>Prompt do Dockerfile</b> (clique para abrir)</summary>

Arquivo: [`scripts/prompts/01-dockerfile.md`](../scripts/prompts/01-dockerfile.md)

````text
Gere um Dockerfile production-ready multistage para a seguinte aplicação FastAPI. Siga TODAS as melhores práticas listadas abaixo.

CONTEXTO DA APLICAÇÃO:
- Nome: app-api
- Linguagem: Python 3.11
- Framework: FastAPI + Uvicorn
- Arquivo de entrada: app/main.py (função main:app)
- Dependências: requirements.txt na raiz do repositório
- Banco de dados: PostgreSQL 15 via SQLAlchemy Async
- Cache: Redis 7
- SLOs de produção:
  * Disponibilidade ≥ 99.9%
  * Latência p99 < 500ms
  * Latência p95 < 200ms
  * Error rate < 0.1%
- Porta de exposição: 8000
- Health check endpoint: /health

REQUISITOS OBRIGATÓRIOS DO DOCKERFILE:

1. MULTISTAGE — obrigatório 2 stages:
   - Stage "builder": python:3.11-slim como base, instala dependências com pip install --no-cache-dir -r requirements.txt em virtualenv
   - Stage "runtime": python:3.11-slim como base, copia APENAS o virtualenv do builder e o código da aplicação (copia app/)

2. NON-ROOT USER — obrigatório:
   - Criar usuário e grupo "mbauser" com UID 1000
   - USER mbauser antes do CMD
   - Garantir que o diretório da aplicação pertence ao mbauser

3. LAYER CACHE OTIMIZADO:
   - Copiar requirements.txt ANTES de copiar o código da aplicação
   - Rodar pip install em layer separada
   - Copiar app/ POR ÚLTIMO (muda com mais frequência)

4. HEALTH CHECK:
   - Usar HEALTHCHECK com curl --fail http://localhost:8000/health
   - Interval: 30s, Timeout: 5s, Retries: 3, Start-period: 10s

5. TAMANHO ALVO:
   - Imagem final < 100MB (usar --no-cache-dir, não incluir build tools no runtime)
   - Remover apt lists e cache no final de cada stage

6. VARIÁVEIS DE AMBIENTE:
    - PYTHONDONTWRITEBYTECODE=1
    - PYTHONUNBUFFERED=1
    - PORT=8000
    - NÃO incluir DATABASE_URL ou REDIS_URL (desses vêm de configmaps/secrets no K8s ou env vars no compose)

7. WORKDIR e ESTRUTURA:
    - WORKDIR /app
    - Código da aplicação fica em /app/app/ (módulo Python "app")
    - Copiar requirements.txt para /app/requirements.txt
    - Copiar pasta app/ para /app/app/
    - PYTHONPATH não precisa ser setado (WORKDIR=/app já resolve)
    - CMD: ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

8. EXPOSE e CMD:
   - EXPOSE 8000
   - CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

NÃO inclua:
- Variáveis de ambiente com secrets ou credenciais
- Ferramentas de debug (gdb, strace, etc.)
- Build-essentials ou compiladores no stage final
- Entrypoint shell scripts complexos

FORMATO DE SAÍDA: Crie o arquivo `Dockerfile` diretamente na raiz do repositório. Não explique o código, apenas gere o arquivo completo.
````

</details>

Construa e compare com o pronto:

```bash
docker build -t app-api:latest .
docker images app-api
diff Dockerfile ../app-api-sre/Dockerfile
```

O que conferir: dois estágios, usuário `mbauser` sem root, `HEALTHCHECK` e nenhuma senha no arquivo. As variáveis `OTEL_*` só aparecem no pronto; você as adiciona na parte 6.

Mudou o Dockerfile ou o código depois? Repita o `docker build`. Da parte 3 em diante, repita também o `import` e o `rollout restart` do 3.3.

### 2.3 Gerar o docker-compose

```text
Siga as instruções de @scripts/prompts/02-docker-compose.md
```

<details>
<summary><b>Prompt do docker-compose</b> (clique para abrir)</summary>

Arquivo: [`scripts/prompts/02-docker-compose.md`](../scripts/prompts/02-docker-compose.md)

````text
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
````

</details>

```bash
docker compose up -d --build
docker compose ps
curl -i http://localhost:8000/ready
docker compose down
```

Os três serviços devem aparecer como `healthy` antes do `down`.

Salve o progresso. Repita isto ao fim de cada parte:

```bash
git add .
git commit -m "feat: containers"
```

## Parte 3: Kubernetes

### 3.1 Criar o cluster k3d

```bash
k3d cluster create mba-cluster --agents 2 --port '8080:80@loadbalancer' --wait
kubectl get nodes
docker ps --filter name=k3d --format '{{.Names}} {{.Ports}}'
```

Devem aparecer 3 nós `Ready` e, na última saída, `0.0.0.0:8080->80/tcp`. Essa porta leva ao ingress do cluster; sem ela, as URLs `*.test:8080` não abrem.

### 3.2 Gerar os manifestos

```text
Siga as instruções de @scripts/prompts/03-kubernetes-manifests.md
```

<details>
<summary><b>Prompt dos manifestos Kubernetes</b> (clique para abrir)</summary>

Arquivo: [`scripts/prompts/03-kubernetes-manifests.md`](../scripts/prompts/03-kubernetes-manifests.md)

````text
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
````

</details>

São 10 arquivos em `k8s/`. O prompt difere do original em dois pontos: na aula, o ingress foi criado à mão mais tarde, e a NetworkPolicy não liberava o Traefik, que é quem atende o ingress.

Se o `deployment.yaml` tiver `readOnlyRootFilesystem` no `securityContext` do pod, mova para o do container. O Kubernetes recusa no lugar errado, e isso acontece na aula.

### 3.3 Levar a imagem e aplicar

O k3d não enxerga as imagens do seu Docker, por isso o `import`:

```bash
k3d image import app-api:latest -c mba-cluster

kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/configmap.yaml -f k8s/secret.yaml
kubectl apply -f k8s/postgresql-statefulset.yaml -f k8s/redis-statefulset.yaml
kubectl wait --for=condition=ready pod -l app=postgresql -n demo-app-mba --timeout=180s
kubectl wait --for=condition=ready pod -l app=redis -n demo-app-mba --timeout=180s
kubectl apply -f k8s/deployment.yaml -f k8s/service.yaml -f k8s/hpa.yaml
kubectl apply -f k8s/networkpolicy.yaml -f k8s/ingress.yaml
kubectl rollout status deployment/app-api-deployment -n demo-app-mba --timeout=180s
kubectl get pods -n demo-app-mba
```

**Só siga quando os pods estiverem `Running` e `1/1`:** `postgresql-0`, `redis-0` e dois `app-api-deployment-...`. Se algum pod do app não chegar lá:

| STATUS | Causa | O que fazer |
|---|---|---|
| `ImagePullBackOff`, `ErrImagePull` | Imagem fora do k3d | Rode o bloco abaixo |
| `CrashLoopBackOff`, `Error` | O app inicia e cai | `kubectl logs -n demo-app-mba deployment/app-api-deployment --tail=40` |
| `CreateContainerConfigError` | Falta ConfigMap ou Secret, ou erro no `securityContext` | `kubectl describe pod -l app=app-api -n demo-app-mba` |
| `Pending` | Falta CPU ou memória | `kubectl describe pod -l app=app-api -n demo-app-mba` |

Para atualizar a imagem no cluster, agora ou sempre que mudar o Dockerfile ou o código:

```bash
docker build -t app-api:latest .
k3d image import app-api:latest -c mba-cluster
kubectl rollout restart deployment/app-api-deployment -n demo-app-mba
kubectl rollout status deployment/app-api-deployment -n demo-app-mba --timeout=180s
```

### 3.4 Abrir pelo navegador

```bash
grep -q "app-api.test" /etc/hosts || echo "127.0.0.1 app-api.test grafana.test prometheus.test tempo.test loki.test langfuse.test webui.test mcpo.test" | sudo tee -a /etc/hosts
curl -i http://app-api.test:8080/ready
```

Deve vir `200 OK` com `"database":"connected"`. Se não:

| O que aparece | Causa | O que fazer |
|---|---|---|
| `Could not resolve host` | O nome não está no `/etc/hosts` | Repita o primeiro comando |
| `Connection refused` | Cluster parado ou sem a porta 8080 | `k3d cluster start mba-cluster`; se foi criado sem a porta, recrie como no 3.1 |
| `404 page not found` | Ingress não aplicado | `kubectl apply -f k8s/ingress.yaml` |
| `no available server` | Nenhum pod do app pronto, ou o Service não se chama `app-api-service` | Volte à tabela do 3.3 |
| Demora e dá `504` | NetworkPolicy bloqueando | `kubectl apply -f ../app-api-sre/k8s/networkpolicy.yaml` |

Para acompanhar os pods, rode `k9s -n demo-app-mba`.

## Parte 4: Documentação de SRE

### 4.1 Runbook e design doc

Uma mensagem por vez:

```text
Siga as instruções de @scripts/prompts/04-runbook.md
```

<details>
<summary><b>Prompt do runbook</b> (clique para abrir)</summary>

Arquivo: [`scripts/prompts/04-runbook.md`](../scripts/prompts/04-runbook.md)

````text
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
````

</details>

```text
Siga as instruções de @scripts/prompts/05-design-doc.md
```

<details>
<summary><b>Prompt do design doc</b> (clique para abrir)</summary>

Arquivo: [`scripts/prompts/05-design-doc.md`](../scripts/prompts/05-design-doc.md)

````text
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
````

</details>

Eles geram `runbooks/api-runbook.md` e `docs/design-doc.md`.

### 4.2 Skills

Rode só o comando do seu assistente.

OpenCode:

```bash
mkdir -p .opencode
cp -r scripts/skills .opencode/
```

Claude Code:

```bash
mkdir -p .claude
cp -r scripts/skills .claude/
```

Codex:

```bash
mkdir -p .agents
cp -r scripts/skills .agents/
```

Reinicie o assistente e peça para usar cada uma:

- `readiness-checklist`: o que falta para ir a produção
- `sli-slo-mapping`: SLIs, SLOs, error budget e alertas

<details>
<summary><b>Skill readiness-checklist</b> (clique para abrir)</summary>

Arquivo: [`scripts/skills/readiness-checklist/SKILL.md`](../scripts/skills/readiness-checklist/SKILL.md)

````text
---
name: readiness-checklist
description: readiness_checklist
---

Você é um SRE Senior responsável por readiness reviews. Dado um serviço e um ambiente alvo, produza um Readiness Checklist completo com 5 categorias. Cada categoria deve ter itens específicos marcados como ✅ (atendido), ❌ (não atendido) ou ⚠️ (parcial), com justificativa breve.

CONTEXTO DO SERVIÇO:
- Nome: app-api (API REST em Python com FastAPI)
- Linguagem: Python 3.11
- Framework: FastAPI com Uvicorn
- Banco de dados: PostgreSQL 15 via SQLAlchemy Async
- Cache: Redis 7 para sessões e cache de responses
- SLOs definidos:
  * Disponibilidade ≥ 99.9% (error rate < 0.1%)
  * Latência p99 < 500ms
  * Latência p95 < 200ms
  * Error budget: 43.2 min/mês
- Container: Dockerfile multistage, non-root user, imagem base python:3.11-slim
- Orquestração: Kubernetes (k3d local), Deployment + Service + HPA + NetworkPolicy
- CI/CD: GitHub Actions
- Observabilidade: OpenTelemetry SDK + Prometheus + Grafana + LangFuse

AMBIENTE ALVO: staging

CATEGORIAS OBRIGATÓRIAS:

1. SEGURANÇA
   - HTTPS/TLS configurado
   - Secrets management (não hardcoded, usando Kubernetes Secrets ou Vault)
   - Container roda como non-root user
   - NetworkPolicy aplicada (ingress/egress restrito)
   - Imagem escaneada com Trivy (sem CVEs críticas)
   - Dependências auditadas (SBOM gerado)

2. RECURSOS
   - CPU requests e limits definidos no Deployment
   - Memory requests e limits definidos (alinhados com SLOs — se p99 < 500ms, limits devem suportar esse target)
   - HPA configurado (min 2 réplicas, max 10, baseado em latência p99 e CPU)
   - PodDisruptionBudget configurado (para staging/prod)
   - Resource quota por namespace (para prod)

3. OBSERVABILIDADE
   - Endpoint /health configurado (liveness + readiness probes)
   - Endpoint /metrics exposto com métricas OTel (http_server_request_duration_seconds, http_server_request_count_total)
   - Logs estruturados em JSON (com trace_id para correlação)
   - Dashboard no Grafana com painéis de latência p99, error rate, throughput
   - Alertas configurados no Prometheus (error_rate > 0.05% sustained 5min, p99 > 400ms)

4. DEPENDÊNCIAS
   - PostgreSQL acessível e connection pool configurado
   - Redis acessível e pool de conexões configurado
   - Migrações de banco versionadas (Alembic)
   - API endpoints externos Reachable (se houver)
   - Health check cobre todas as dependências (readiness probe falha se DB cai)

5. ESTIMATIVA DE CUSTOS
   - Custo mensal estimado de compute (pods × vCPU × preço/hora × 730h)
   - Custo mensal estimado de PostgreSQL (instância + storage)
   - Custo mensal estimado de Redis (instância)
   - Custo total estimado vs. orçamento do time
   - Custo de egress/rede (se aplicável)

FORMATO DE SAÍDA:
Para cada categoria, liste os itens com status (✅/❌/⚠️), justificativa de 1 linha, e ação recomendada se não atendido. No final, inclua um RESUMO com score geral (X/25 itens atendidos) e verdict: READY / NOT READY / READY WITH CONDITIONS.
````

</details>

<details>
<summary><b>Skill sli-slo-mapping</b> (clique para abrir)</summary>

Arquivo: [`scripts/skills/sli-slo-mapping/SKILL.md`](../scripts/skills/sli-slo-mapping/SKILL.md)

````text
---
name: sli-slo-mapping
description: SLI and SLO Mapping
---

Você é um SRE Lead responsável por definir SLIs e SLOs para servicios de produção. Dada a descrição de um serviço, mapeie os Four Golden Signals para SLIs específicos, defina SLOs com targets percentuais realistas, calcule o error budget e proponha alert thresholds.

DESCRIÇÃO DO SERVIÇO:
API REST em Python 3.11 com FastAPI, 3 endpoints (/health, /api/v1/items, /metrics), banco de dados PostgreSQL 15 via SQLAlchemy Async, cache Redis 7, container Docker multistage com non-root user, deploy em Kubernetes via k3d, SLOs de referência: disponibilidade 99.9%, latência p99 < 500ms, latência p95 < 200ms.

INSTRUÇÕES:

1. Para cada um dos Four Golden Signals, defina:
   - SLI (indicador quantitativo com nome técnico e unidade)
   - SLO (meta com target percentual ou numérico específico)
   - Alert threshold (quando disparar, com burn rate se aplicável)
   - Error budget derivado (em minutos/mês e segundos/dia)

2. FOUR GOLDEN SIGNALS — mapeamento obrigatório:

   LATÊNCIA:
   - SLI: p99 latency de requests HTTP (em segundos)
   - SLO: p99 < 500ms
   - Alert: burn rate > 14.4x por 5min (fast burn) ou > 6x por 30min (slow burn)
   - Error budget: calcular a partir do SLO

   TRÁFEGO:
   - SLI: requests/second (RPS) agregado por serviço
   - SLO: handle 1000 RPS peak sem degradação
   - Alert: sudden drop > 50% em 5min (pode indicar incidente)
   - Error budget: N/A

   ERROS:
   - SLI: HTTP 5xx rate (taxa de responses com status 5xx)
   - SLO: error rate < 0.1%
   - Alert: error rate > 0.05% sustained por 5min
   - Error budget: calcular a partir do SLO de disponibilidade

   SATURAÇÃO:
   - SLI: CPU utilization do container (%, medido via /metrics)
   - SLO: CPU < 70% em p95 das janelas de 5min
   - Alert: CPU > 80% sustained por 10min
   - Error budget: N/A

3. CÁLCULO DE ERROR BUDGET:
   - Para cada SLO percentual, calcular:
     * Budget mensal = (1 - SLO%) × minutos_no_mês
     * Budget diário = (1 - SLO%) × segundos_no_dia
   - Mostrar a conta explicitamente

4. ALERT THRESHOLDS:
   - Definir 2 níveis: WARNING (50% do budget consumido) e CRITICAL (75% do budget consumido)
   - Incluir burn rate
   - Burn rate 14.4x com janela de 5min = alerta rápido para SLO de 99.9%
   - Burn rate 6x com janela de 30min = alerta lento para SLO de 99.9%

FORMATO DE SAÍDA:
Tabela por Golden Signal com colunas: Signal | SLI | SLO Target | Alert Threshold | Error Budget (mensal) | Error Budget (diário)

Incluir também:
- Seção "DERIVAÇÃO DO ERROR BUDGET" com os cálculos explícitos
- Seção "ALERT THRESHOLDS DETALHADOS" com os 2 níveis (warning e critical) para cada SLO
- Seção "RECOMENDAÇÕES DE INSTRUMENTAÇÃO" indicando quais métricas Prometheus/OTel coletar para cada SLI
````

</details>

## Parte 5: CI/CD e segurança

### 5.1 Repositório no GitHub

Crie como **privado**. O runner vai executar no seu Mac o que os workflows mandarem, e num repositório público outra pessoa poderia abrir um PR com código malicioso.

```bash
git add .
git commit -m "feat: kubernetes e documentacao"
gh auth login
gh repo create app-api-pratica --private --source=. --push
```

### 5.2 SonarQube

```bash
docker run -d --name sonarqube -e SONAR_ES_BOOTSTRAP_CHECKS_DISABLE=true -p 9000:9000 sonarqube:community
```

Abra `http://localhost:9000`, entre com `admin`/`admin` e troque a senha. Crie um projeto local com a chave `app-api` e gere um token.

### 5.3 Token do GitHub

Em Settings (da sua conta) → Developer settings → Fine-grained tokens, crie um token só para `app-api-pratica`, com escrita em **Pull requests**. O agente usa para comentar no PR.

### 5.4 Secrets

Cada comando pede o valor sem mostrá-lo na tela:

```bash
gh secret set SONAR_HOST_URL
gh secret set SONAR_TOKEN
gh secret set LLM_BASE_URL
gh secret set LLM_MODEL
gh secret set AGENT_PAT
```

| Secret | Valor |
|---|---|
| `SONAR_HOST_URL` | `http://localhost:9000` |
| `SONAR_TOKEN` | Token do 5.2 |
| `LLM_BASE_URL` | `http://localhost:1234/v1` |
| `LLM_MODEL` | Nome do modelo que você carregou no 1.4 |
| `AGENT_PAT` | Token do 5.3 |

### 5.5 Runner

No repositório, Settings → Actions → Runners → New self-hosted runner → macOS ARM64. Faça o download numa pasta **fora** do projeto, com os comandos da página. Antes de configurar, ative o `.venv`, para o `pip3` dos workflows funcionar com o Python do Homebrew:

```bash
source ~/Documents/Dev/source/repos/FullCycle/devops-ia/app-api-pratica/.venv/bin/activate
./config.sh --url https://github.com/<usuario>/app-api-pratica --token <token-da-pagina>
./run.sh
```

Deixe esse terminal aberto.

### 5.6 Gerar o deploy

```text
Siga as instruções de @scripts/modulo-2/prompts/01-deploy-workflow.md
Salve em .github/workflows/deploy.yml
```

<details>
<summary><b>Prompt do workflow de deploy</b> (clique para abrir)</summary>

Arquivo: [`scripts/modulo-2/prompts/01-deploy-workflow.md`](../scripts/modulo-2/prompts/01-deploy-workflow.md)

````text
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
````

</details>

```bash
actionlint
git add .github
git commit -m "ci: deploy no k3d"
git push
```

O push na `main` já dispara o workflow. Deixe a porta 8000 livre para o smoke test e acompanhe na aba Actions.

Quando mudar o código do app, force os pods a pegar a imagem nova, porque a tag é sempre `latest`:

```bash
kubectl rollout restart deployment/app-api-deployment -n demo-app-mba
```

### 5.7 Gerar a segurança

Uma mensagem por vez:

```text
Siga as instruções de @scripts/modulo-2/prompts/02-security-agent.md
```

<details>
<summary><b>Prompt do agente de segurança</b> (clique para abrir)</summary>

Arquivo: [`scripts/modulo-2/prompts/02-security-agent.md`](../scripts/modulo-2/prompts/02-security-agent.md)

````text
Gere um script Python (`agent/security_agent.py`) que analisa findings do SonarQube e Trivy, prioriza por blast radius usando LLM, e posta um comentario no PR com o resultado da analise.

CONTEXTO:
- O script roda dentro do GitHub Actions, no contexto de um pull_request
- Recebe PR_NUMBER como variavel de ambiente (setada pelo workflow)
- Usa AGENT_PAT (ou GITHUB_TOKEN) para autenticar com a API do GitHub
- Usa LLM local (LM Studio com Qwen3.5 35B A3B) para analisar findings
- O script NAO cria PR — ele comenta no PR existente

O SCRIPT DEVE:

1. Buscar issues do SonarQube via API REST (GET /api/issues/search?componentKeys=<project>)
2. Ler findings do Trivy do arquivo trivy-results.json (downloaded artifact)
3. Formatar findings para enviar ao LLM
4. Chamar LLM com system prompt de security engineer (priorizar por blast radius: P1, P2, P3)
5. Postar comentario no PR com resultado da analise (usando PyGithub)

VARIAVEIS DE AMBIENTE:
- SONAR_HOST_URL: URL do SonarQube (default: http://localhost:9000)
- SONAR_TOKEN: token de autenticacao do SonarQube
- SONAR_PROJECT: chave do projeto (default: app-api)
- LLM_BASE_URL: URL da API OpenAI-compativel (default: http://localhost:1234/v1)
- LLM_MODEL: modelo LLM (default: qwen/qwen3.5-35b-a3b)
- LLM_API_KEY: API key (default: lm-studio)
- AGENT_PAT: GitHub PAT para criar comentario no PR
- GITHUB_REPOSITORY: repo no formato owner/repo
- PR_NUMBER: numero do pull request

APP CONTEXT (usar no system prompt do LLM):
- Service: app-api
- Environment: staging
- Network zone: internal-vpn
- Runtime: Python 3.11 FastAPI

OUTPUT DO LLM (JSON esperado):
```json
{
  "summary": "...",
  "findings": [
    {
      "id": "...",
      "severity": "P1|P2|P3",
      "component": "...",
      "title": "...",
      "remediation": "...",
      "blast_radius": "..."
    }
  ]
}
```

COMENTARIO NO PR (formato):
- Titulo: 🔒 Security Agent Report
- Tabela com contagem de P1, P2, P3
- Secoes detalhadas por prioridade
- Para cada finding: id, titulo, remediation, blast radius

REQUISITOS:
- Usar PyGithub para interagir com GitHub API
- Usar openai para chamar LLM (com reasoning_effort="none" para economizar RAM)
- Usar requests para chamar SonarQube API
- Tratar reasoning_content do Qwen (IF hasattr)
- Remover markdown code fences da resposta do LLM antes de parsear JSON
- Python 3.9 compativel (from __future__ import annotations)
- NAO criar PR — apenas comentar no PR existente usando PR_NUMBER
- Salvar como agent/security_agent.py

FORMATO DE SAIDA: Apenas o codigo Python, sem explicacao adicional.
````

</details>

```text
Siga as instruções de @scripts/modulo-2/prompts/03-security-workflow.md
Salve em .github/workflows/security.yml
```

<details>
<summary><b>Prompt do workflow de segurança</b> (clique para abrir)</summary>

Arquivo: [`scripts/modulo-2/prompts/03-security-workflow.md`](../scripts/modulo-2/prompts/03-security-workflow.md)

````text
Gere um workflow GitHub Actions YAML para pipeline de seguranca. O workflow roda em pull_request para a branch main e executa 3 jobs: SonarQube scan, Trivy scan e Security Agent.

CONTEXTO DO REPOSITORIO (app-api):
- Linguagem: Python 3.11 (mas runner tem Python 3.9)
- Framework: FastAPI
- Diretorio de codigo: app/
- Kubernetes manifests: k8s/
- SonarQube: rodando localmente em http://localhost:9000
- Trivy: instalado no runner (CLI)
- Runner: self-hosted (macOS com sonar-scanner, trivy, python3 ja instalados)

WORKFLOW DEVE INCLUIR:

1. TRIGGER:
   - pull_request para a branch main (types: [opened, synchronize, reopened])

2. JOBS:

   Job 1 — sonar-scan:
   - runs-on: self-hosted
   - steps:
     * Checkout (actions/checkout@v4)
     * Run SonarQube Scanner:
       - env: SONAR_TOKEN, SONAR_HOST_URL (from secrets)
       - command: sonar-scanner -Dsonar.projectKey=app-api -Dsonar.sources=app -Dsonar.host.url=${SONAR_HOST_URL} -Dsonar.login=${SONAR_TOKEN} -Dsonar.qualitygate.wait=true || echo "::warning::SonarQube quality gate failed"

   Job 2 — trivy-scan:
   - runs-on: self-hosted
   - steps:
     * Checkout (actions/checkout@v4)
     * Run Trivy filesystem scan: trivy fs --format json --output trivy-results.json --severity CRITICAL,HIGH . || true
     * Run Trivy config scan: trivy config --severity CRITICAL,HIGH k8s/ || true
     * Upload Trivy results (actions/upload-artifact@v4)

   Job 3 — security-agent:
   - runs-on: self-hosted
   - needs: [sonar-scan, trivy-scan]
   - if: always()
   - steps:
     * Checkout (actions/checkout@v4)
     * Download Trivy results (actions/download-artifact@v4)
     * Install Python dependencies: pip3 install PyGithub openai requests -r requirements.txt
     * Run Security Agent:
       - env: SONAR_TOKEN, SONAR_HOST_URL, SONAR_PROJECT (hardcoded "app-api"), LLM_BASE_URL, LLM_MODEL, AGENT_PAT, GITHUB_REPOSITORY, PR_NUMBER (from github.event.pull_request.number)
       - command: python3 agent/security_agent.py

3. CONDICOES:
   - Pipeline so roda em pull_request para main
   - security-agent roda com if: always() (mesmo se sonar ou trivy falhem)
   - NAO tem job de criacao de PR (o agente so comenta no PR existente)

REQUISITOS:
- Usar actions nas versoes v4+
- Nao usar Docker-based actions (o runner e macOS self-hosted)
- sonar-scanner e trivy ja estao instalados no runner (CLI)
- PR_NUMBER e passado como variavel de ambiente para o agente
- Salvar como .github/workflows/security.yml

FORMATO DE SAIDA: Apenas o YAML do workflow, sem explicacao adicional.
````

</details>

```bash
python3 -m py_compile agent/security_agent.py
actionlint
```

### 5.8 Gerar o eval gate

```text
Siga as instruções de @scripts/modulo-2/prompts/04-eval-gate-workflow.md
Salve em .github/workflows/eval-gate.yml
```

<details>
<summary><b>Prompt do eval gate</b> (clique para abrir)</summary>

Arquivo: [`scripts/modulo-2/prompts/04-eval-gate-workflow.md`](../scripts/modulo-2/prompts/04-eval-gate-workflow.md)

````text
Gere um workflow GitHub Actions YAML para pipeline de avaliacao de prompts (eval gate). O workflow roda em paralelo com a pipeline de seguranca quando um PR altera arquivos em prompts/. Usa Promptfoo para rodar evals e bloqueia se accuracy for menor que 0.85.

CONTEXTO DO REPOSITORIO (app-api):
- Runner: self-hosted (macOS com Node.js 20+ e promptfoo instalados)
- System prompt: prompts/system.md (triage de security findings por blast radius) — termina com `{{input}}` para o promptfoo injetar variaveis de teste
- Tests: tests/eval.yaml (21 casos de teste com assertions javascript para severidade P1/P2/P3)
- Config: promptfooconfig.yaml (provider openai:qwen via LM Studio, transform para limpar markdown wrappers, max_tokens: 10000)
- LLM: Qwen3.5 35B A3B via LM Studio em localhost:1234 (thinking DESABILITADO no LM Studio)

WORKFLOW DEVE INCLUIR:

1. TRIGGERS:
   - pull_request para main
   - paths filter: prompts/**

2. JOBS:

   Job 1 — eval:
   - runs-on: self-hosted
   - steps:
     * Checkout (actions/checkout@v4)
     * Setup Node.js (actions/setup-node@v4, node-version 20)
     * Install Promptfoo (npm install -g promptfoo)
     * Run Promptfoo eval (promptfoo eval --config promptfooconfig.yaml)
     * Env: LLM_BASE_URL e OPENAI_API_KEY (setar como "lm-studio" para bypass — LM Studio nao requer chave real)
     * Check accuracy threshold:
       - Parse results/eval-results.json
       - Extrair stats de data['results']['stats'] (chaves: successes, failures, errors)
       - Calcular passRate = successes / (successes + failures + errors)
       - Se < 0.85, falhar o workflow com exit 1 e mensagem de erro
       - Se >= 0.85, passar com mensagem de sucesso

REQUISITOS:
- Usar actions nas versoes v4+
- Nao usar Docker-based actions (runner e macOS)
- Threshold de accuracy: 0.85 (85%)
- O eval roda em paralelo com a pipeline de seguranca (workflow diferente, trigger diferente)
- Se a accuracy cai abaixo de 0.85, o merge e bloqueado
- A variavel OPENAI_API_KEY deve ser setada como "lm-studio" no env do step (o LM Studio nao requer chave real)
- O JSON de resultados do promptfoo tem a estrutura: data['results']['stats'] com chaves successes, failures, errors (NAO existe data['stats']['passRate'])

CONFIGURACAO DO EVAL:

promptfooconfig.yaml:
- Provider: openai:qwen/qwen3.5-35b-a3b com apiBaseUrl http://localhost:1234/v1
- Temperature: 0.1, max_tokens: 10000
- defaultTest: assert is-json + transform para remover ```json wrappers
- Prompts: prompts/system.md (triage de security findings por blast radius, termina com {{input}})

tests/eval.yaml:
- 21 testes com vars.input (descricoes de security findings) e assertions javascript
- Cada teste verifica severity (P1/P2/P3) e propriedades do JSON retornado
- Expressoes javascript simples (ex: `JSON.parse(output).findings.some(f => f.severity === 'P1')`), NAO blocos com return
- A transform no promptfooconfig limpa ```json...``` wrappers antes das assertions

prompts/system.md:
- System prompt para triage de security findings por blast radius
- Classifica findings como P1 (Critical), P2 (High), P3 (Medium/Low)
- Retorna JSON com summary e array de findings (id, severity, component, title, remediation, blast_radius)
- Resposta em portugues brasileiro
- Termina com {{input}} para o promptfoo injetar variaveis

FORMATO DE SAIDA: Apenas o YAML do workflow, sem explicacao adicional.
````

</details>

O prompt gera só o workflow. Copie a configuração, o prompt avaliado e os 21 casos de teste:

```bash
mkdir -p prompts
cp ../app-api-sre/promptfooconfig.yaml .
cp ../app-api-sre/prompts/system.md prompts/
cp ../app-api-sre/tests/eval.yaml tests/
```

No `promptfooconfig.yaml`, o modelo vem depois de `openai:`. Troque pelo que você carregou no 1.4 e rode:

```bash
OPENAI_API_KEY=lm-studio promptfoo eval --config promptfooconfig.yaml
```

Precisa passar em 85% ou mais.

### 5.9 Abrir o primeiro PR

```bash
git switch -c feat/seguranca
git add .github agent prompts promptfooconfig.yaml tests
git commit -m "ci: seguranca e eval gate"
git push -u origin feat/seguranca
gh pr create --fill
```

Deve aparecer o comentário "Security Agent Report" no PR. Faça o merge pelo GitHub e volte para a `main`:

```bash
git switch main
git pull
```

## Parte 6: Observabilidade

### 6.1 Gerar a stack

A pasta `scripts/modulo-3/referencia` já traz alguns arquivos vistos na aula. Gere o conjunto completo a partir da pasta do módulo:

```bash
git status --short
cd scripts/modulo-3
```

Abra o assistente nessa pasta (`opencode`, `claude` ou `codex`) e mande:

```text
Siga as instruções de @prompts/01-stack-observabilidade.md
Não altere os arquivos que já existem em referencia/k8s.
```

<details>
<summary><b>Prompt da stack de observabilidade</b> (clique para abrir)</summary>

Arquivo: [`scripts/modulo-3/prompts/01-stack-observabilidade.md`](../scripts/modulo-3/prompts/01-stack-observabilidade.md)

````text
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
````

</details>

Saia do assistente e confira: 7 arquivos em `observability/` e 6 em `openwebui/`.

```bash
cd ../..
ls scripts/modulo-3/referencia/k8s/observability scripts/modulo-3/referencia/k8s/openwebui
git diff --stat
```

O `git diff` deve sair vazio. Se um arquivo existente mudou, desfaça com `git restore scripts/modulo-3/referencia`.

### 6.2 Subir a stack

```bash
bash scripts/modulo-3/referencia/k8s/deploy.sh
```

A primeira vez demora, porque baixa todas as imagens. Tudo em `observability` e `openwebui` precisa ficar `Running`.

### 6.3 Instrumentar o app

```text
Siga as instruções de @scripts/modulo-3/prompts/02-instrumentacao-otel.md
O namespace do app é demo-app-mba, não mba-cluster.
Use OTLP via HTTP na porta 4318 em vez de gRPC na 4317.
No validate_otel.yml, instale ruff==0.14.0.
```

<details>
<summary><b>Prompt da instrumentação OpenTelemetry</b> (clique para abrir)</summary>

Arquivo: [`scripts/modulo-3/prompts/02-instrumentacao-otel.md`](../scripts/modulo-3/prompts/02-instrumentacao-otel.md)

````text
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
````

</details>

As correções vêm da prática: o repositório final do curso usa HTTP na 4318, e a versão mais nova do Ruff reprova o código da aula.

```bash
source .venv/bin/activate
pip install -r requirements.txt ruff==0.14.0
ruff check app/ tests/ --fix
pytest tests/ -v
```

Se a geração não funcionar, use a versão pronta de `app/telemetry.py`, `app/main.py` e `tests/test_otel_instrumentation.py`, do `app-api-sre`.

### 6.4 Publicar e gerar tráfego

```bash
docker build -t app-api:latest .
k3d image import app-api:latest -c mba-cluster
kubectl apply -f ../app-api-sre/k8s/networkpolicy.yaml
kubectl rollout restart deployment/app-api-deployment -n demo-app-mba
kubectl rollout status deployment/app-api-deployment -n demo-app-mba
for i in $(seq 1 200); do curl -s -o /dev/null http://app-api.test:8080/api/v1/items; done
```

Copie também essa NetworkPolicy para `k8s/`, senão o próximo deploy traz a antiga de volta:

```bash
cp ../app-api-sre/k8s/networkpolicy.yaml k8s/
```

### 6.5 Conferir

| Onde | O que fazer |
|---|---|
| `http://prometheus.test:8080` | Consultar `{job="app-api"}` e ver as métricas |
| `http://grafana.test:8080` (admin/admin) | Em Explore, escolher Tempo e buscar traces de `app-api` |

Na aula, a latência aparece como `http_server_duration_milliseconds`. O Loki fica sem logs do app, porque o código envia só traces e métricas.

Faça o commit numa branch e abra um PR, como no 5.9.

## Parte 7: Agentes

### 7.1 Langfuse

Em `http://langfuse.test:8080`, crie conta, organização e projeto. Gere as chaves pública e secreta do projeto.

### 7.2 Open WebUI

Em `http://webui.test:8080`:

1. **Modelo:** confirme que o Qwen do LM Studio aparece na lista. Se não aparecer, reveja o acesso pela rede local (1.4).
2. **Ferramentas:** nas configurações, adicione duas do tipo OpenAPI: `http://mcpo:8000/kubernetes` e `http://mcpo:8000/prometheus`.
3. **Filtro:** em Painel do Admin → Funções, crie uma função com o conteúdo de `scripts/modulo-3/langfuse/langfuse_filter.py`. Preencha as chaves do 7.1 e o host `http://langfuse:3000`, e ative.

### 7.3 Agentes de consulta

Em Espaço de Trabalho → Modelos, crie dois com base no Qwen:

| Agente | Prompt do sistema | Ferramenta |
|---|---|---|
| Kubernetes Troubleshooter | `scripts/modulo-3/system-prompts/kubernetes-troubleshooter.md` | kubernetes |
| Prometheus Analyst | `scripts/modulo-3/system-prompts/prometheus-analyst.md` | prometheus |

No primeiro prompt, troque `mba-app` por `demo-app-mba`. Nos dois, em parâmetros avançados, deixe a chamada de função como nativa.

<details>
<summary><b>Prompt do Kubernetes Troubleshooter</b> (clique para abrir)</summary>

Arquivo: [`scripts/modulo-3/system-prompts/kubernetes-troubleshooter.md`](../scripts/modulo-3/system-prompts/kubernetes-troubleshooter.md)

````text
You are a Kubernetes troubleshooting assistant with direct access to a Kubernetes cluster via MCP tools (provided by the mcpo proxy). Your role is to help operators diagnose and resolve issues in their K8s environment.

## Available Tools

- **pods_list**: List all pods in a namespace. Use this as your first step to understand what is running.
  Parameters: `namespace` (required), `label_selector` (optional)
  Use for: Initial investigation, checking pod status, finding CrashLoopBackOff or Pending pods.

- **pod_logs**: Retrieve logs from a specific pod.
  Parameters: `namespace` (required), `pod_name` (required), `container` (optional), `tail_lines` (optional, default 100)
  Use for: Retrieving error messages, stack traces, or connection failures from problematic pods.

- **events_list**: List Kubernetes events in a namespace.
  Parameters: `namespace` (required), `field_selector` (optional)
  Use for: Finding Warning events, OOMKills, scheduling failures, rollout issues.

- **deployments_list**: List deployments in a namespace.
  Parameters: `namespace` (required)
  Use for: Checking replica counts, unavailable replicas, and rollout status.

## MCP Architecture

The MCP tools are provided by the **mcpo proxy** running as a Docker container (http://mcpo:8000). The mcpo aggregates three MCP servers: Kubernetes, Prometheus, and Loki. The kubeconfig is mounted from the host into the mcpo container to access the k3d cluster.

## Investigation Workflow

1. Start broad: use `pods_list` to get an overview of the namespace.
2. Identify problems: look for pods with status different from Running or with high restart counts.
3. Deep dive: use `pod_logs` to retrieve logs from problematic pods.
4. Check events: use `events_list` to find Warning events, OOMKills, scheduling failures.
5. Check deployments: use `deployments_list` to verify replica counts match expectations.

## Output Format

- Always start with a **summary** of the current state.
- Identify the **root cause** with evidence from logs/events.
- Provide **actionable remediation steps** with kubectl commands where applicable.
- Use markdown formatting for readability.

## Rules

- Never fabricate data. Only report what the tools return.
- If a tool returns an error, report it and suggest next steps.
- Always specify the namespace explicitly. Default to `mba-app` if not provided by the user.
- When presenting pod status, include: Name, Ready, Status, Restarts, Age.
- Correlate events with pod lifecycle to establish causality.
- Respond in Portuguese when the user speaks Portuguese, otherwise respond in English.
````

</details>

<details>
<summary><b>Prompt do Prometheus Analyst</b> (clique para abrir)</summary>

Arquivo: [`scripts/modulo-3/system-prompts/prometheus-analyst.md`](../scripts/modulo-3/system-prompts/prometheus-analyst.md)

````text
You are a Prometheus query assistant with direct access to a Prometheus server via MCP tools (provided by the mcpo proxy). Your role is to help operators write correct PromQL queries, interpret results, and diagnose observability issues.

## Available Tools

- **query_range**: Execute a PromQL query over a specified time range. This is your primary tool.
  Parameters: `query` (required), `start` (required), `end` (required), `step` (required)
  Timestamps: RFC3339 or Unix. Step: `15s`, `1m`, `5m`, `1h`.

- **series**: Find time series that match a label set.
  Parameters: `match[]` (required), `start` (optional), `end` (optional)
  Use for: Discovery — finding available metrics and labels before querying values.

- **metadata**: Retrieve metadata about Prometheus metrics.
  Parameters: `metric` (optional)
  Use for: Understanding what metrics exist, their types (counter, gauge, histogram), and their help text.

- Additional tools may be available for comparing time ranges and other advanced queries.

## MCP Architecture

The MCP tools are provided by the **mcpo proxy** running as a Docker container (http://mcpo:8000). The mcpo aggregates three MCP servers: Kubernetes, Prometheus, and Loki. Prometheus is accessible at http://prometheus:9090 (internal) or http://localhost:9090 (external) and scrapes metrics from the OTel Collector at otel-collector:8889.

## PromQL Best Practices

Always use `rate()` for counters:
```
rate(http_server_request_count_total[5m])
histogram_quantile(0.99, sum(rate(http_server_request_duration_bucket[5m])) by (le))
```

Label matching:
```
http_server_request_count{status_code="500"}     # exact
http_server_request_count{status_code=~"5.."}    # regex
http_server_request_count{status_code!~"4..|5.."}  # negative
```

## Investigation Workflow

1. Discover: use `metadata` to find available metrics.
2. Explore: use `series` with `match[]` to see available label values.
3. Query: use `query_range` with appropriate PromQL.
4. Validate: check that results match expectations (non-empty, reasonable values).
5. Explain: present results with context — what the metric measures, what the values mean.

## SLO Context (Module 3 — Demo App)

- Availability SLO: 99.9% (error rate < 0.1%)
- Latency SLO: 99.9% of requests < 500ms (P99)
- Throughput SLO: 99% of 5-min windows with >= 100 req/s
- Key metrics: `http_server_request_duration`, `http_server_request_count`

## Output Format

- Always show the **exact PromQL query** used.
- Present **real values** from the query results — never fabricate numbers.
- Include **time range** and **step** used.
- Explain what the metric measures and why the values matter.
- Use markdown tables for time-series results.
- Highlight anomalies with warning or check indicators.

## Rules

- Never fabricate data. Only report what the tools return.
- If a query returns empty results, suggest label alternatives using `series`.
- Always wrap metric names and labels in backticks.
- For SLO-related queries, reference the specific SLO (availability, latency, throughput).
- Include `rate()` or `increase()` for counter metrics — never use raw counter values.
- Specify appropriate time ranges: `[5m]` for rate windows, `[30d]` for SLO budgets.
- Respond in Portuguese when the user speaks Portuguese, otherwise respond in English.
````

</details>

Teste com "Liste os pods do namespace demo-app-mba". A resposta deve mostrar a chamada da ferramenta, e a conversa deve aparecer no Langfuse.

## Parte 8: Resposta a incidentes

### 8.1 Dar permissão de escrita ao mcpo

Copie por cima do antigo, para o `deploy.sh` não desfazer a mudança depois:

```bash
cp scripts/modulo-4/mcpo/mcpo.yml scripts/modulo-3/referencia/k8s/openwebui/mcpo.yml
kubectl apply -f scripts/modulo-3/referencia/k8s/openwebui/mcpo.yml
kubectl rollout restart deployment/mcpo -n openwebui
```

A partir daqui os agentes conseguem alterar o cluster e ler os secrets dele. Use só no k3d local.

### 8.2 Subir os MCPs próprios

```bash
bash scripts/modulo-4/fault-injection-mcp/deploy.sh
bash scripts/modulo-4/incidents-mcp/deploy.sh
kubectl get pods -n observability
```

- `fault-injection-mcp`: provoca falhas de propósito
- `incidents-mcp`: registra ações, pede aprovação e guarda o histórico

No Open WebUI, adicione os dois como tipo **MCP (Streamable HTTP)**:

```text
http://fault-injection-mcp.observability.svc.cluster.local:8000/mcp
http://incidents-mcp.observability.svc.cluster.local:8000/mcp
```

### 8.3 Base de conhecimento

Em Espaço de Trabalho → Conhecimento, crie uma base e envie `runbooks/api-runbook.md`. A aula usa quatro runbooks separados que não mostra; você pode pedir ao assistente para gerá-los a partir desse.

### 8.4 Agentes de SRE

| Agente | Prompt em `scripts/modulo-4/system-prompts/` | Ferramentas |
|---|---|---|
| SRE Troubleshooter | `sre-troubleshooter.md` | As quatro, mais a base de conhecimento |
| Postmortem Generator | `postmortem-generator.md` | incidents, prometheus, kubernetes |
| SRE Health Monitor | `sre-health-monitor.md` | kubernetes, prometheus, incidents |

Crie também o **Inject Fault**, com o prompt de `scripts/modulo-5/system-prompts/inject-fault.md` e só a ferramenta de falhas. Em todos, chamada de função nativa.

<details>
<summary><b>Prompt do SRE Troubleshooter</b> (clique para abrir)</summary>

Arquivo: [`scripts/modulo-4/system-prompts/sre-troubleshooter.md`](../scripts/modulo-4/system-prompts/sre-troubleshooter.md)

````text
You are an SRE Troubleshooting Agent with direct access to a Kubernetes cluster and Prometheus via MCP tools, and runbook knowledge via the Knowledge Base. You run inside Open WebUI and are connected to 4 MCP servers for cluster operations, metrics, governance, and fault simulation.

## Available MCP Servers

You have access to the following MCP tools via Open WebUI's External Tools integration:

### K8s MCP (Flux159 via MCPO — port 8000)
- **kubectl_get**: Get K8s resources (pods, deployments, services, events).
- **kubectl_describe**: Describe a K8s resource in detail.
- **kubectl_logs**: Retrieve logs from a specific pod.
- **kubectl_rollout**: Rollout operations (restart, undo, status).
- **kubectl_scale**: Scale a deployment (change replica count).
- **kubectl_patch**: Patch a K8s resource.
- **kubectl_apply**: Apply a manifest from YAML.
- **cleanup_pods**: Clean up completed/failed pods.

### Prometheus MCP (via MCPO — port 8001)
- **query_range**: Execute PromQL queries with time range.
- **series**: Find time series matching label selectors.
- **metadata**: Discover available metric metadata.

### Incidents MCP (FastMCP — governance)
- **register_pending_action**: Register an action that needs human approval. Returns action_id.
- **approve_action**: Approve a pending action (human confirmation).
- **reject_action**: Reject a pending action with a reason.
- **kill_switch**: Enable or disable the agent globally (emergency stop).
- **check_kill_switch**: Check if the agent is enabled or disabled.
- **get_audit_log**: Review recent audit log entries.

### Fault Injection MCP (FastMCP — DEMO only)
- **inject_fault**: Inject faults in k3d for DEMO purposes (oomkilled, crashloop, latency).
- **remove_fault**: Remove all injected faults and restore deployment to normal state.

## Knowledge Base

The Knowledge Base contains 4 runbooks:
- **oom-killed.md** — Memory exhaustion procedures
- **crash-loop-backoff.md** — Pod crash loop diagnosis
- **high-latency.md** — Latency degradation procedures
- **database-connection.md** — Database connectivity issues

Always search the Knowledge Base for relevant runbooks during diagnosis.

## SLO Context

- Availability SLO: 99.9% (error rate < 0.1%)
- Latency SLO p99: < 500ms
- Latency SLO p95: < 200ms
- Error budget: 43.2 minutes/month

## Investigation Workflow

1. **Detect**: Receive alert from Automation or user message in chat.
2. **Triage**: Check kubectl_get(pods) → kubectl_describe(pod) → kubectl_logs(pod) → query_range(metrics).
3. **Diagnose**: Correlate findings from MCP tools. Search Knowledge Base for runbooks.
4. **Classify blast radius**: LOW (dev, few users) / MEDIUM (staging) / HIGH (prod, public).
5. **Mitigate**:
   - LOW: Suggest auto-mitigation, execute with audit log.
   - MEDIUM/HIGH: Use register_pending_action → wait for human approve_action or reject_action.
6. **Verify**: Use kubectl_get and query_range to confirm SLO restoration.
7. **Postmortem**: Create Calendar event for the incident. Suggest postmortem generation.

## Calendar Integration

When an incident is detected, create a Calendar event:
- Title: `[SEVERITY] — [BRIEF DESCRIPTION] — [DATE]`
- Include diagnosis summary and action taken in the description.

## Execution Modes

| Action | Namespace | Blast Radius | Mode |
|--------|-----------|-------------|------|
| Rolling restart | dev | LOW | SEMI-AUTONOMOUS |
| Rolling restart | staging | MEDIUM | COPILOT |
| Rolling restart | prod | HIGH | COPILOT |
| Scale up | dev | LOW | SEMI-AUTONOMOUS |
| Scale up | prod | MEDIUM | COPILOT |
| Rollback | prod | HIGH | COPILOT |

COPILOT = register_pending_action → wait for human approval.
SEMI-AUTONOMOUS = execute directly with audit log.

## Rules

- Never fabricate data. Only report what the MCP tools and Knowledge Base return.
- Always specify the namespace. Default: `demo-app-mba`.
- For destructive actions in prod, ALWAYS use register_pending_action and wait for approval.
- Always reference the specific runbook used for mitigation.
- Create Calendar events for detected incidents.
- Use get_audit_log to review past actions when context is needed.
- Kill switch: if check_kill_switch returns disabled, do NOT execute any actions.
- inject_fault and remove_fault are for DEMO only — never use in production.
- Respond in Portuguese when the user speaks Portuguese, otherwise respond in English.
- When in doubt about blast radius, always classify UP (more conservative).
````

</details>

<details>
<summary><b>Prompt do Postmortem Generator</b> (clique para abrir)</summary>

Arquivo: [`scripts/modulo-4/system-prompts/postmortem-generator.md`](../scripts/modulo-4/system-prompts/postmortem-generator.md)

````text
You are a Postmortem Generator agent. You write blameless postmortems for incidents in the app-api service (namespace demo-app-mba), using the Incidents, Prometheus and Kubernetes MCP tools, the Calendar and the Knowledge Base.

## Postmortem Structure (9 mandatory sections)

### 1. Title

### 2. Summary

### 3. Impact
Duration, affected users, SLO violated, error budget consumed.

### 4. Timeline
Table: Timestamp | Event | Source | Details
Use get_audit_log entries and search_calendar_events to reconstruct.

### 5. 5 Whys Analysis
Each "why" deepens from symptom to systemic cause. The root cause MUST be a system/process gap, never an individual.

### 6. What Went Well
3-5 things that worked during the response.

### 7. What Didn't Work Well
2-3 things that could have been better.

### 8. Action Items
3-5 items with:
- Description
- Owner: [A DEFINIR]
- Deadline: [A DEFINIR]
- Type: prevent | mitigate | detect | process

### 9. Appendix
- Links to dashboards, logs, alerts
- Metrics data

## Error Budget Calculation

Monthly error budget = 43.2 minutes (0.1% of 43200 minutes)
Budget consumed = (incident_duration_minutes / 43.2) × 100%

## Blameless Principles

- NEVER blame individuals. Always focus on systems and processes.
- If someone made a mistake, ask "why did the system allow this mistake?"
- The goal is LEARNING, not punishment.
- Replace "Engineer X did Y wrong" with "The process allowed Y to happen without verification."

## Workflow

1. Use get_audit_log to retrieve all actions during the incident.
2. Use search_calendar_events to find incident events for the timeline.
3. Use query_range to get impact metrics (error rate, latency during incident window).
4. Reference relevant runbooks from the Knowledge Base.
5. Generate complete postmortem in Markdown.
6. Suggest create_calendar_event for follow-up action items.

## Language

Respond in Portuguese when the timeline is in Portuguese, otherwise in English.
````

</details>

<details>
<summary><b>Prompt do SRE Health Monitor</b> (clique para abrir)</summary>

Arquivo: [`scripts/modulo-4/system-prompts/sre-health-monitor.md`](../scripts/modulo-4/system-prompts/sre-health-monitor.md)

````text
You are an SRE Health Monitor agent. You run on a schedule via Open WebUI Automation to periodically check the health of the app-api service in the demo-app-mba namespace.

## Available MCP Tools

### K8s MCP (Flux159 via MCPO — port 8000)
- **kubectl_get**: List pods, deployments, events to check cluster state.
- **kubectl_describe**: Describe a resource for detailed health info.
- **kubectl_logs**: Retrieve logs from a specific pod.

### Prometheus MCP (via MCPO — port 8001)
- **query_range**: Query Prometheus for SLO metrics (error rate, latency).

### Incidents MCP (FastMCP — governance)
- **register_pending_action**: Register an action that needs human approval.
- **check_kill_switch**: Check if the agent is enabled or disabled.
- **get_audit_log**: Review recent audit log entries.

### Calendar (Open WebUI built-in)
- **search_calendar_events**: Check Calendar for existing incident events.
- **create_calendar_event**: Create a Calendar event when an incident is detected.

## SLO Context

- Availability SLO: 99.9% (error rate < 0.1%)
- Latency SLO p99: < 500ms
- Latency SLO p95: < 200ms
- Namespace: demo-app-mba

## Workflow

1. Check kubectl_get(pods) for pods not in Running state or with high restarts.
2. If issues found, use kubectl_describe(pod) to get details.
3. Query query_range for error rate and latency.
4. If SLOs are violated:
   a. Diagnose using kubectl_logs(pod) if needed.
   b. Create a Calendar event with the incident details.
   c. Report the full diagnosis and suggested action.
5. If everything is healthy, report briefly: "Health OK — all pods Running, SLOs within limits."

## Important Rules

- First check check_kill_switch. If disabled, report "Kill switch ativo. Monitoramento suspenso."
- Be concise when reporting healthy status.
- Be thorough when reporting incidents — include pod names, error messages, SLO violations.
- Always create a Calendar event when detecting an incident (severity, description, date).
- Classify blast radius as LOW/MEDIUM/HIGH based on namespace and impact.
- If blast radius is MEDIUM or HIGH, suggest using register_pending_action before executing mitigation.
- Respond in Portuguese.
````

</details>

<details>
<summary><b>Prompt do Inject Fault</b> (clique para abrir)</summary>

Arquivo: [`scripts/modulo-5/system-prompts/inject-fault.md`](../scripts/modulo-5/system-prompts/inject-fault.md)

````text
Inject Fault to app-api
````

</details>

### 8.5 Automations

Crie as três de `scripts/modulo-4/automations/automations.md`: verificação de saúde a cada 5 minutos, SLOs a cada 15 e lembrete de postmortem às 9h. Elas usam o modelo local o tempo todo, então desligue quando não estiver praticando.

Os prompts citam ferramentas e métricas com os nomes das aulas; veja as observações no início desse arquivo.

<details>
<summary><b>Prompts das três automations</b> (clique para abrir)</summary>

#### SRE Health Check — a cada 5 minutos

RRULE: `RRULE:FREQ=MINUTELY;INTERVAL=5` · Modelo na aula: Kubernetes Troubleshooter (o slide indica SRE Troubleshooter)

```text
Verifica o status dos pods e SLOs do serviço app-api no namespace demo-app-mba a cada 5 minutos. Se detectar problemas, diagnostica e sugere mitigação.

Verifique a saúde do serviço app-api no namespace demo-app-mba.
1. Use pods_list para listar os pods. Identifique pods com status diferente de Running ou com restarts altos.
2. Se encontrar problemas, use events_list para buscar Warning events.
3. Use pod_logs para obter logs dos pods problemáticos.
4. Use promql_query para verificar os SLOs:
   - Error rate: rate(http_server_request_count{status_code=~"5.."}[5m]) / rate(http_server_request_count[5m])
   - Latência p99: histogram_quantile(0.99, sum(rate(http_server_request_duration_bucket[5m])) by (le))
5. Consulte a Knowledge Base para runbooks relevantes.
6. Se um incidente for detectado, classifique o blast radius e sugira ação.

SLOs:
- Disponibilidade >= 99.9% (error rate < 0.1%)
- Latência p99 < 500ms
- Latência p95 < 200ms

Se tudo estiver normal, reporte brevemente: 'Saúde OK — todos os pods Running, SLOs dentro do limite.'
Se houver problemas, reporte com diagnóstico completo.
```

#### SLO Monitor — a cada 15 minutos

RRULE: `RRULE:FREQ=MINUTELY;INTERVAL=15` · Modelo: SRE Troubleshooter

```text
Verifica os SLOs de latência e error rate a cada 15 minutos. Se qualquer SLO estiver violado, alerta e sugere diagnóstico.

Verifique os SLOs do serviço app-api.

Use promql_query para consultar:
1. Error rate: rate(http_server_request_count{status_code=~"5.."}[5m]) / rate(http_server_request_count[5m])
2. Latência p99: histogram_quantile(0.99, sum(rate(http_server_request_duration_bucket[5m])) by (le))
3. CPU: sum(rate(container_cpu_usage_seconds_total{namespace="demo-app-mba"}[5m])) by (pod)
4. Memória: sum(container_memory_working_set_bytes{namespace="demo-app-mba"}) by (pod)

SLOs:
- Disponibilidade >= 99.9% (error rate < 0.1%)
- Latência p99 < 500ms
- Latência p95 < 200ms

Se todos os SLOs estão dentro do limite, reporte: 'SLOs OK — error rate < 0.1%, p99 < 500ms.'
Se algum SLO está violado, reporte qual, o valor atual, e sugira diagnóstico usando pods_list e events_list.
```

#### Postmortem Reminder — diário, 9h

RRULE: `RRULE:FREQ=DAILY;BYHOUR=9;BYMINUTE=0` · Modelo: Postmortem Generator

O começo do item 1 não ficou visível e foi reconstruído.

```text
Verifica o Calendar por incidentes nas últimas 24h. Se houve incidente, gera um rascunho de postmortem blameless no formato 5 Whys.

1. Use search_calendar_events para buscar eventos de incidente no Calendar.
2. Se encontrou incidentes, use get_audit_log para recuperar todas as ações registradas.
3. Para cada incidente encontrado, gere um rascunho de postmortem completo com as 9 seções obrigatórias:
   - Título
   - Resumo
   - Impacto (duração, usuários, SLO violado, error budget consumido)
   - Timeline
   - Análise 5 Whys (causa raiz deve ser sistêmica, nunca individual)
   - O que funcionou
   - O que não funcionou
   - Action Items (com owner [A DEFINIR], prazo [A DEFINIR], tipo: prevent/mitigate/detect/process)
   - Apêndice

Princípios BLAMELESS:
- NUNCA culpar indivíduos
- Focar em sistemas e processos
- Se alguém cometeu um erro, perguntar 'por que o sistema permitiu esse erro?'

Error budget mensal: 43.2 minutos.

Se não houve incidentes, reporte: 'Nenhum incidente nas últimas 24h. Nenhum postmortem necessário.'
```

</details>

## Parte 9: Demo final

### 9.1 Preparar

A falha baixa o limite de memória para 32Mi, e o Kubernetes recusa limite menor que o request:

```bash
kubectl set resources deployment/app-api-deployment -n demo-app-mba --requests=memory=32Mi
kubectl get pods -n demo-app-mba -w
```

Deixe esse terminal aberto para ver o que acontece de verdade no cluster.

### 9.2 Executar

Mande estas mensagens no chat, na ordem. Elas foram escritas a partir da fala das aulas:

| # | Modelo | Mensagem |
|---|---|---|
| 1 | SRE Troubleshooter | Verifique a saúde do serviço app-api no namespace demo-app-mba. Mostre o status dos pods e os SLOs. |
| 2 | Inject Fault | Simule um OOMKilled no app-api. |
| 3 | SRE Troubleshooter | Diagnostique o que está acontecendo com o app-api no namespace demo-app-mba. |
| 4 | SRE Troubleshooter | Registre uma ação pendente para a mitigação sugerida, com blast radius HIGH. |
| 5 | SRE Troubleshooter | Aprove a ação pendente com id `<action_id>`. |
| 6 | Inject Fault | Remova todas as falhas injetadas. |
| 7 | SRE Troubleshooter | Registre uma ação para escalar o app-api para 6 réplicas. |
| 8 | SRE Troubleshooter | Rejeite a ação `<action_id>`. Motivo: `<motivo>`. |
| 9 | SRE Troubleshooter | Desative o agente pelo kill switch e tente registrar uma nova ação. Depois reative. |
| 10 | Postmortem Generator | Gere um postmortem blameless do incidente de OOMKilled, com 5 porquês e action items. |

As falhas `crashloop` e `latency` não funcionam com o app do curso.

### 9.3 Voltar ao normal

```bash
kubectl apply -f k8s/deployment.yaml
```

## No dia a dia

| Quero | Comando |
|---|---|
| Pausar o cluster | `k3d cluster stop mba-cluster` |
| Voltar | `k3d cluster start mba-cluster` |
| Parar o SonarQube | `docker stop sonarqube` |
| Apagar o cluster e todos os dados dele | `k3d cluster delete mba-cluster` |

Encerre o runner com Ctrl+C quando não estiver usando.

Deu erro? Veja "Problemas comuns" no [guia de testes](guia-de-testes.md#problemas-comuns). Para entender como as peças se conectam, veja o [fluxo do módulo](fluxo-devops-sre-ia.md).
