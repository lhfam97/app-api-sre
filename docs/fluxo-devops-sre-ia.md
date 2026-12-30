# Fluxo do módulo DevOps e SRE com IA

Como as ferramentas dos módulos 1 a 5 se conectam, do código até o agente que age no cluster. Em roxo, as etapas que usam IA.

```mermaid
flowchart TD
    A["Código e manifestos<br/>OpenCode, VS Code"]
    B["PR: segurança<br/>SonarQube, Trivy, agente"]
    C["PR: eval gate<br/>Promptfoo, LM Studio"]
    D["PR: validação OTel<br/>Ruff, pytest"]
    E["Merge e deploy<br/>Docker, k3d, kubectl"]
    F["app-api no k3d<br/>FastAPI, PostgreSQL, Redis"]
    G["OTel Collector"]
    H["Telemetria<br/>Tempo, Prometheus, Loki"]
    I["Grafana<br/>dashboards"]
    J["Agentes no Open WebUI<br/>MCP, LM Studio"]
    K["Langfuse<br/>rastreio do LLM"]

    A --> B & C & D
    B & C & D --> E
    E --> F --> G --> H
    H --> I
    H --> J
    J --> K
    J -->|"ações via MCP"| F

    classDef ia fill:#EEEDFE,stroke:#534AB7,color:#26215C
    class A,B,C,J ia
```

## Passo a passo

1. **Escrever.** O OpenCode gera Dockerfile, manifestos, workflows e instrumentação a partir dos prompts em [`scripts/`](../scripts/README.md).
2. **Abrir o PR.** O GitHub Actions roda no runner self-hosted:
   - **Segurança** (`security.yml`): SonarQube e Trivy analisam o projeto. O agente em Python resume os achados com o LLM e comenta no PR.
   - **Eval gate** (`eval-gate.yml`): só roda se algo em `prompts/` mudar. Falha se menos de 85% dos testes do Promptfoo passarem.
   - **Validação OTel** (`validate_otel.yml`): lint com Ruff e testes da instrumentação.
3. **Fazer o merge.** O push na `main` dispara o `deploy.yml`: build da imagem, importação no k3d, `kubectl apply` e um smoke test.
4. **Observar.** O app envia telemetria ao OTel Collector, que manda traces para o Tempo e métricas para o Prometheus. O Grafana mostra os dois.
5. **Responder a incidentes.** Os agentes do Open WebUI consultam cluster e métricas pelos servidores MCP, diagnosticam e propõem uma ação.
6. **Aprovar e agir.** Ações de impacto médio ou alto são registradas no `incidents-mcp` e esperam aprovação humana. Depois o agente executa no cluster e gera o postmortem. O Langfuse guarda o rastro das conversas.

## O que o pipeline não garante

- **Segurança só avisa.** O resultado do SonarQube e do Trivy não reprova o PR.
- **O deploy ignora lint e testes.** No `deploy.yml`, os dois terminam em `|| true`, então o deploy segue mesmo se falharem.
- **Um check reprovado só impede o merge** se for obrigatório nas regras de proteção da `main` no GitHub.
- **O Loki não recebe logs do app.** O `app/telemetry.py` exporta apenas traces e métricas.
- **A aprovação humana depende do prompt.** As ferramentas `kubectl_*` não consultam o `incidents-mcp`.

## Ferramentas

### App

| Ferramenta | Papel |
|---|---|
| FastAPI, Uvicorn, Python 3.11 | API |
| SQLAlchemy, Alembic | Acesso ao banco e migrações |
| PostgreSQL 15, Redis 7 | Banco e cache |

### Ambiente local

| Ferramenta | Papel |
|---|---|
| Docker, Docker Compose | Imagens e ambiente sem Kubernetes |
| k3d | Cluster Kubernetes local (k3s em Docker) |
| kubectl, k9s | Operar o cluster; o k9s é a interface visual no terminal |
| Traefik | Ingress que já vem no k3d; atende as URLs `*.test:8080` |
| VS Code, iTerm2 | Editor e terminal |

### IA

| Ferramenta | Papel |
|---|---|
| OpenCode | Gera código e manifestos a partir dos prompts e roda as skills; em uma das aulas usa o GLM-5.1 |
| LM Studio com Qwen3.5 35B | Modelo local usado pelos agentes e pelo CI |

### CI/CD e segurança

| Ferramenta | Papel |
|---|---|
| GitHub Actions, runner self-hosted | Executa os workflows na própria máquina |
| actionlint | Valida os YAMLs dos workflows |
| SonarQube | Qualidade do código |
| Trivy | Vulnerabilidades e configurações inseguras |
| Agente em Python (PyGithub, SDK da OpenAI) | Resume os achados e comenta no PR |
| Promptfoo | Testa o prompt do agente |
| Ruff, pytest | Lint e testes |

### Observabilidade

| Ferramenta | Papel |
|---|---|
| OpenTelemetry (SDK e Collector) | Coleta e distribui a telemetria |
| Prometheus, Tempo, Loki | Métricas, traces e logs |
| Grafana | Dashboards |
| Langfuse v2 | Rastreia as conversas com o LLM |

### Agentes e incidentes

| Ferramenta | Papel |
|---|---|
| Open WebUI | Chat, agentes, Knowledge Base, automations e calendário |
| mcpo | Expõe servidores MCP como API para o Open WebUI |
| MCPs prontos | Kubernetes (`@strowk/mcp-k8s`, depois `mcp-server-kubernetes`), Prometheus e Loki |
| FastMCP | Base dos MCPs próprios, `fault-injection-mcp` e `incidents-mcp` |

## Para começar

1. **Base:** Docker, k3d, kubectl, k9s, Python, Node, OpenCode e LM Studio.
2. **CI:** actionlint, Trivy, sonar-scanner e um servidor SonarQube.
3. **Cluster:** gere os 9 manifestos que faltam no [módulo 3](../scripts/modulo-3/COMANDOS.md) e rode o `deploy.sh` de lá, que sobe a stack de observabilidade e o Open WebUI.
4. **Incidentes:** siga o [módulo 4](../scripts/modulo-4/COMANDOS.md) para subir os MCPs próprios e criar os agentes.

O Qwen3.5 35B pede bastante memória. Se a máquina não aguentar, use um modelo menor no LM Studio e troque o nome dele no `promptfooconfig.yaml`, no secret `LLM_MODEL` e nos agentes do Open WebUI.
