# Módulo 4: resposta a incidentes

## 1. mcpo com permissão de escrita

Troca o MCP de Kubernetes por `mcp-server-kubernetes` e amplia o ClusterRole.

```bash
kubectl apply -f scripts/modulo-4/mcpo/mcpo.yml
kubectl rollout restart deployment/mcpo -n openwebui
```

O ClusterRole passa a ler `secrets` do cluster inteiro. Use só no k3d local.

Ao rodar de novo o `deploy.sh` do módulo 3, ele volta para a versão antiga. Para evitar isso, copie este arquivo sobre `scripts/modulo-3/referencia/k8s/openwebui/mcpo.yml`.

## 2. Servidores MCP

O namespace `observability` precisa existir (módulo 3).

```bash
bash scripts/modulo-4/fault-injection-mcp/deploy.sh
bash scripts/modulo-4/incidents-mcp/deploy.sh
kubectl get pods -n observability
```

No Open WebUI, adicione como tipo **MCP (Streamable HTTP)**:

- `http://fault-injection-mcp.observability.svc.cluster.local:8000/mcp`
- `http://incidents-mcp.observability.svc.cluster.local:8000/mcp`

### Antes de injetar falhas

A ferramenta não casa com o `k8s/deployment.yaml` deste repositório:

- **`oomkilled`** baixa o limite para 32Mi, mas o request é 128Mi, e o Kubernetes recusa limite menor que o request. Ajuste antes:

  ```bash
  kubectl set resources deployment/app-api-deployment -n demo-app-mba --requests=memory=32Mi
  ```

- **`crashloop` e `latency`** acrescentam um item à lista `env`, que o deployment não tem (só `envFrom`), então o patch falha. Além disso, o app não lê `CRASH_LOOP_INJECTED` nem `INJECT_LATENCY_MS`.
- **`remove_fault`** restaura o limite para 256Mi, não para os 512Mi originais. Para voltar ao original: `kubectl apply -f k8s/deployment.yaml`.

### Kill switch

O nome engana: `enable=true` deixa o agente **funcionando**; `enable=false` bloqueia tudo. O bloqueio só vale para registrar e aprovar ações. As ferramentas `kubectl_*` do mcpo não o consultam; quem respeita é o prompt.

As ações pendentes ficam em memória e somem se o pod reiniciar. O audit log fica no PVC.

## 3. Agentes e automations

| Modelo | Prompt | Ferramentas |
|---|---|---|
| SRE Troubleshooter | `system-prompts/sre-troubleshooter.md` | as 4 + Knowledge |
| Postmortem Generator | `system-prompts/postmortem-generator.md` | Incidents, Prometheus, Kubernetes |
| SRE Health Monitor | `system-prompts/sre-health-monitor.md` | Kubernetes, Prometheus, Incidents |

Automations: `automations/automations.md`.

## 4. Knowledge Base

A aula sobe quatro runbooks sem mostrar o conteúdo: `oom-killed.md`, `crash-loop-backoff.md`, `high-latency.md`, `database-connection.md`. Eles não estão aqui. O `runbooks/api-runbook.md` do repositório pode ser usado no lugar.

## 5. Alertas

```bash
kubectl apply -f k8s/alert-rules.yaml
```

Os alertas de erro e latência usam `http_requests_total` e `http_request_duration_seconds_bucket`, que não são as métricas vistas no Prometheus da aula (ver `modulo-3/COMANDOS.md`). Sem ajuste, não disparam.
