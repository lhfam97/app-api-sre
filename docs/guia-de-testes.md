# Guia de testes: do código ao agente

Roteiro para testar na sua máquina tudo o que está em [Fluxo do módulo](fluxo-devops-sre-ia.md). Cada etapa termina com um critério de "Passou se". Só avance quando ele for atendido, porque cada etapa depende da anterior.

Os comandos são para Mac e rodam na raiz do repositório, salvo quando indicado.

| Etapa | O que testa | Precisa de |
|---|---|---|
| [0](#0-preparar-a-máquina) | Ferramentas instaladas | Homebrew |
| [1](#1-app-sem-kubernetes) | App, banco, cache e testes | Docker |
| [2](#2-telemetria-local) | OpenTelemetry | Etapa 1 |
| [3](#3-app-no-kubernetes) | k3d e manifestos | Docker |
| [4](#4-modelo-local-e-eval-do-prompt) | LM Studio e Promptfoo | Memória para o modelo |
| [5](#5-pipeline-no-github) | GitHub Actions, SonarQube, Trivy, agente | Etapas 3 e 4 |
| [6](#6-stack-de-observabilidade) | Prometheus, Grafana, Tempo, Loki | Etapas 3 e 4 |
| [7](#7-open-webui-agentes-e-langfuse) | Agentes de consulta | Etapa 6 |
| [8](#8-mcps-de-incidentes) | Servidores MCP próprios | Etapa 7 |
| [9](#9-demo-completa-de-incidente) | Falha, diagnóstico, aprovação, postmortem | Etapa 8 |

**O que já foi verificado (30/12/2026):** os 37 testes, o app com Postgres e Redis, a subida dos dois MCPs, as ferramentas do `incidents-mcp`, a sintaxe dos workflows e a configuração do Promptfoo. O que depende de Docker, k3d, GitHub ou LM Studio foi escrito a partir dos arquivos e das aulas, sem execução.

## 0. Preparar a máquina

```bash
brew install k3d kubectl k9s node trivy actionlint sonar-scanner
npm install -g opencode-ai promptfoo
```

Instale também o Docker (Docker Desktop ou OrbStack) e o [LM Studio](https://lmstudio.ai).

Ambiente Python, usado em todas as etapas:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Passou se** `docker info`, `k3d version`, `kubectl version --client` e `python3 -c "import fastapi"` rodam sem erro.

## 1. App sem Kubernetes

```bash
pytest tests/ -v
./infra-local.sh up
python3 -m app.main
```

Em outro terminal:

```bash
curl -s http://localhost:8000/health
curl -s http://localhost:8000/ready
curl -s -X POST http://localhost:8000/api/v1/items \
  -H 'Content-Type: application/json' \
  -d '{"name":"Teclado","price":199.9}'
curl -s http://localhost:8000/api/v1/items
```

**Passou se** os 37 testes passam, o `/ready` responde `"database":"connected"`, o POST devolve um item com `id` e a lista mostra esse item.

**Normal nesta etapa:**

- `Alembic: migration failed, falling back to create_all`. Falta o pacote `psycopg2` no `requirements.txt`, então o app cria as tabelas sem usar as migrações.
- `Transient error ... port=4318`. Ainda não há coletor de telemetria. A etapa 2 resolve.

## 2. Telemetria local

Deixe o app da etapa 1 rodando e suba só o coletor:

```bash
docker compose up -d otel-collector
for i in $(seq 1 30); do curl -s -o /dev/null http://localhost:8000/api/v1/items; done
sleep 20
docker compose logs otel-collector | grep -i "service.name" | head
curl -s http://localhost:8889/metrics | grep http_server | head
```

**Passou se** os logs mostram `service.name` com `app-api` e a porta 8889 lista métricas `http_server_*`.

Não use `docker compose up` completo para testar telemetria: o `docker-compose.yml` aponta para o IP fixo `172.21.0.8:4317`. O certo ali seria `http://otel-collector:4318`.

Antes de seguir, pare o app (Ctrl+C) e libere as portas:

```bash
docker compose down
./infra-local.sh down
```

## 3. App no Kubernetes

```bash
k3d cluster create mba-cluster --agents 2 --port '8080:80@loadbalancer' --wait
docker build -t app-api:latest .
k3d image import app-api:latest -c mba-cluster
```

Aplique nesta ordem. Num cluster novo, `kubectl apply -f k8s/` falha, porque tenta criar recursos antes do namespace:

```bash
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/configmap.yaml -f k8s/secret.yaml
kubectl apply -f k8s/postgresql-statefulset.yaml -f k8s/redis-statefulset.yaml
kubectl rollout status statefulset/postgresql -n demo-app-mba --timeout=180s
kubectl rollout status statefulset/redis -n demo-app-mba --timeout=180s
kubectl apply -f k8s/deployment.yaml -f k8s/service.yaml -f k8s/hpa.yaml
kubectl apply -f k8s/networkpolicy.yaml -f k8s/ingress.yaml
kubectl rollout status deployment/app-api-deployment -n demo-app-mba --timeout=180s
```

O `alert-rules.yaml` usa o tipo `PrometheusRule`, que o k3d não conhece. Instale a definição antes, senão o deploy pelo GitHub também falha na etapa 5:

```bash
kubectl apply --server-side -f https://raw.githubusercontent.com/prometheus-operator/prometheus-operator/main/example/prometheus-operator-crd/monitoring.coreos.com_prometheusrules.yaml
kubectl apply -f k8s/alert-rules.yaml
```

Isso só faz o cluster aceitar o arquivo. Os alertas não disparam, porque nenhum Prometheus Operator lê essas regras.

Teste pelo ingress:

```bash
echo "127.0.0.1 app-api.test grafana.test prometheus.test tempo.test loki.test langfuse.test webui.test mcpo.test" | sudo tee -a /etc/hosts
curl -i http://app-api.test:8080/ready
```

**Passou se** `kubectl get pods -n demo-app-mba` mostra tudo `Running` e o `/ready` responde `connected`. Para acompanhar visualmente, rode `k9s -n demo-app-mba`.

## 4. Modelo local e eval do prompt

No LM Studio, baixe e carregue `qwen/qwen3.5-35b-a3b`, com contexto de pelo menos 10.000 tokens. Na aba de servidor, inicie na porta 1234 e ative o acesso pela rede local, que os pods vão precisar na etapa 7.

```bash
curl -s http://localhost:1234/v1/models
OPENAI_API_KEY=lm-studio promptfoo eval --config promptfooconfig.yaml
```

**Passou se** o modelo aparece na lista e pelo menos 85% dos casos passam, o mesmo limite do CI.

Se o modelo não couber na memória, use um menor e troque o nome no `promptfooconfig.yaml`. O percentual pode cair. O aviso `Unknown OpenAI model type` é normal.

## 5. Pipeline no GitHub

### 5.1 Antes de ligar o runner

O fork é público, e um runner na sua máquina executa o que os workflows mandarem. Torne o repositório privado ou, em Settings → Actions → General, exija aprovação para todos os colaboradores externos. Desligue o runner quando terminar.

Forks vêm com Actions desativado: abra a aba **Actions** e habilite.

### 5.2 SonarQube

```bash
docker run -d --name sonarqube -e SONAR_ES_BOOTSTRAP_CHECKS_DISABLE=true -p 9000:9000 sonarqube:community
```

Abra `http://localhost:9000`, entre com `admin`/`admin`, troque a senha, crie um projeto com a chave `app-api` e gere um token.

### 5.3 Secrets

Em Settings → Secrets and variables → Actions:

| Secret | Valor |
|---|---|
| `SONAR_HOST_URL` | `http://localhost:9000` |
| `SONAR_TOKEN` | Token do SonarQube |
| `LLM_BASE_URL` | `http://localhost:1234/v1` |
| `LLM_MODEL` | `qwen/qwen3.5-35b-a3b` |
| `AGENT_PAT` | Token do GitHub só para este repositório, com escrita em Pull requests |

### 5.4 Runner

Em Settings → Actions → Runners → New self-hosted runner, siga o download para macOS ARM64 numa pasta **fora** do repositório. Com o `.venv` ativado, para que o `pip3` dos workflows funcione no Python do Homebrew:

```bash
source <caminho-do-repo>/.venv/bin/activate
./config.sh --url https://github.com/lhfam97/app-api-sre --token <token-da-pagina>
./run.sh
```

### 5.5 Corrigir o que reprovaria o PR

O `validate_otel.yml` instala a versão mais nova do Ruff, que acusa 54 problemas no código atual. Com a 0.14.0 passa. No arquivo, troque:

```yaml
run: python3 -m pip install ruff==0.14.0 pytest
```

### 5.6 Abrir o PR

Crie a branch com `git checkout -b teste/pipeline`, faça a troca do 5.5 e uma pequena mudança em `prompts/system.md`. Depois:

```bash
actionlint
git add .github/workflows/validate_otel.yml prompts/system.md
git commit -m "test: valida o pipeline completo"
git push -u origin teste/pipeline
```

Ao abrir o PR, confira se a base é `lhfam97/app-api-sre`. Por ser fork, o GitHub sugere o repositório do professor.

A mudança em `prompts/` é necessária: sem ela o eval gate não roda.

**Passou se** os três workflows terminam verdes e aparece um comentário "Security Agent Report" no PR. O workflow de segurança fica verde mesmo com vulnerabilidades; leia o comentário.

### 5.7 Merge e deploy

O smoke test usa a porta 8000, então deixe-a livre. Faça o merge e acompanhe o workflow "Deploy app-api".

**Passou se** ele termina verde. Abra também os logs: falhas de lint, testes e smoke test viram só aviso.

O deploy sempre usa a tag `app-api:latest`. Se o manifesto não mudou, os pods antigos continuam no ar. Para carregar a imagem nova:

```bash
kubectl rollout restart deployment/app-api-deployment -n demo-app-mba
```

## 6. Stack de observabilidade

Faltam 9 manifestos, que você gera com o prompt da aula. A IA pode sobrescrever os arquivos que já existem, por isso o `git restore` traz os originais de volta:

```bash
cd scripts/modulo-3
opencode
```

Cole o conteúdo de `prompts/01-stack-observabilidade.md`, espere os arquivos serem criados e saia do OpenCode. Depois:

```bash
cd ../..
git restore scripts/modulo-3/referencia
ls scripts/modulo-3/referencia/k8s/observability scripts/modulo-3/referencia/k8s/openwebui
```

Devem existir 7 arquivos em `observability/` e 6 em `openwebui/`. Então:

```bash
bash scripts/modulo-3/referencia/k8s/deploy.sh
for i in $(seq 1 200); do curl -s -o /dev/null http://app-api.test:8080/api/v1/items; done
```

Confira:

1. **Prometheus** (`http://prometheus.test:8080`): rode `rate(http_server_duration_milliseconds_count[5m])`
2. **Grafana** (`http://grafana.test:8080`, admin/admin): em Explore, escolha Tempo e procure traces de `app-api`

**Passou se** todos os pods de `observability` e `openwebui` estão `Running`, a consulta devolve séries e há traces no Tempo. O Loki fica sem logs do app, porque o código só envia traces e métricas.

## 7. Open WebUI, agentes e Langfuse

Siga a seção 3 do [guia do módulo 3](../scripts/modulo-3/COMANDOS.md): conecte os MCPs, crie os dois agentes e instale o filtro.

Para o Langfuse, crie conta, organização e projeto em `http://langfuse.test:8080` e gere as chaves. No filtro, o `host` é `http://langfuse:3000`.

Pergunte:

- **Kubernetes Troubleshooter:** "Liste os pods do namespace demo-app-mba."
- **Prometheus Analyst:** "Qual a latência p99 do app-api nos últimos 15 minutos? Use a métrica http_server_duration_milliseconds."

**Passou se** a resposta mostra a chamada da ferramenta, os pods conferem com `kubectl get pods -n demo-app-mba` e a conversa aparece no Langfuse. Se o agente responder sem chamar ferramenta, ele pode estar inventando: confira se "chamada de função" está em nativa.

## 8. MCPs de incidentes

Siga as seções 1 a 3 do [guia do módulo 4](../scripts/modulo-4/COMANDOS.md). Depois confira os dois servidores:

```bash
kubectl port-forward svc/incidents-mcp -n observability 8001:8000 &
kubectl port-forward svc/fault-injection-mcp -n observability 8002:8000 &
sleep 3
curl -s http://localhost:8001/health; curl -s http://localhost:8002/health
kill %1 %2
```

No chat do SRE Troubleshooter: "Verifique o kill switch e mostre o audit log."

**Passou se** os dois respondem `healthy` e o agente mostra o kill switch como ATIVADO, que aqui quer dizer agente funcionando.

## 9. Demo completa de incidente

Prepare o deployment, senão o Kubernetes recusa a falha:

```bash
kubectl set resources deployment/app-api-deployment -n demo-app-mba --requests=memory=32Mi
kubectl rollout status deployment/app-api-deployment -n demo-app-mba
kubectl get pods -n demo-app-mba -w
```

Com o último comando aberto, siga o [roteiro do módulo 5](../scripts/modulo-5/COMANDOS.md) no chat. O que conferir em cada momento:

| Momento | O que deve acontecer |
|---|---|
| Injetar `oomkilled` | Pod novo reinicia com `OOMKilled` |
| Diagnosticar | O agente cita o limite de 32Mi e o motivo do reinício |
| Registrar ação | Volta um `action_id` com status `pending` |
| Aprovar | Status `approved` no audit log |
| Remover a falha | Pods voltam a `Running`, com limite de 256Mi |
| Desligar o agente | Registrar nova ação responde `BLOQUEADO` |
| Postmortem | Documento com 9 seções e sem culpar pessoas |

Use só a falha `oomkilled`. As outras duas não funcionam com o app atual.

**Passou se** todas as linhas da tabela se confirmam. Confira sempre no `kubectl`, não só no que o agente diz.

Para voltar ao estado original:

```bash
kubectl apply -f k8s/deployment.yaml
```

## Problemas comuns

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| `namespaces "demo-app-mba" not found` | Ordem do `apply` | Siga a ordem da etapa 3 |
| `no matches for kind "PrometheusRule"` | Falta a definição | Instale-a, como na etapa 3 |
| `ImagePullBackOff` ou `ErrImageNeverPull` | Imagem fora do k3d | `k3d image import <imagem> -c mba-cluster` |
| `no available server` | Nenhum pod do app pronto | `kubectl get pods -n demo-app-mba`; veja a tabela da etapa 3.3 do [passo a passo](passo-a-passo.md) |
| `port is already allocated` | Porta ocupada | `lsof -i :<porta>` e encerre o que estiver usando |
| `externally-managed-environment` no runner | `.venv` inativo ao configurar | Ative o `.venv` e refaça o 5.4 |
| `app-api.test` não resolve | Falta no `/etc/hosts` | Refaça o comando da etapa 3 |
| Agente sem resposta | LM Studio inacessível para os pods | Ative o acesso pela rede local e confira se o modelo está carregado |
| `must be less than or equal to memory limit` | Request acima de 32Mi | Rode a preparação da etapa 9 |

## Pausar ou limpar

```bash
k3d cluster stop mba-cluster
docker stop sonarqube
```

Para voltar: `k3d cluster start mba-cluster` e `docker start sonarqube`.

Para apagar tudo, inclusive os dados do banco, do Langfuse e do Open WebUI:

```bash
k3d cluster delete mba-cluster
docker rm -f sonarqube
```

Encerre também o runner (Ctrl+C no terminal dele) e remova-o em Settings → Actions → Runners.
