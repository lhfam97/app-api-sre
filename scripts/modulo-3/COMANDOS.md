# Módulo 3: monitoramento e observabilidade

## 1. Stack

`prompts/01-stack-observabilidade.md` gera 15 arquivos em `referencia/k8s/`. A aula só mostra parte deles.

- **Já nesta pasta:** `deploy.sh`, `mcpo.Dockerfile`, os dois `namespace.yml`, `observability/ingress.yml`, `openwebui/mcpo.yml`
- **Falta gerar com o prompt:** `prometheus.yml`, `grafana.yml`, `tempo.yml`, `loki.yml` e `otel-collector.yml` em `observability/`; `ingress.yml`, `langfuse-db.yml`, `langfuse.yml` e `open-webui.yml` em `openwebui/`

O `deploy.sh` só sobe a stack completa depois que esses arquivos existirem.

```bash
bash scripts/modulo-3/referencia/k8s/deploy.sh
echo "127.0.0.1 grafana.test prometheus.test tempo.test loki.test langfuse.test webui.test mcpo.test app-api.test" | sudo tee -a /etc/hosts
```

URLs: `http://<nome>.test:8080`. Grafana: admin/admin.

## 2. Instrumentação

`prompts/02-instrumentacao-otel.md` gera `app/telemetry.py`, já no repositório. O prompt cita o namespace `mba-cluster`; o correto é `demo-app-mba`.

```bash
kubectl apply -f k8s/networkpolicy.yaml
kubectl apply -f k8s/ingress.yaml
```

## 3. Open WebUI

1. **Ferramentas (tipo OpenAPI):** `http://mcpo:8000/kubernetes` e `http://mcpo:8000/prometheus`, com `openapi.json`
2. **Agentes (Espaço de Trabalho → Modelos):** `system-prompts/kubernetes-troubleshooter.md` e `system-prompts/prometheus-analyst.md`. Em parâmetros avançados, chamada de função: nativa
3. **Langfuse (Painel do Admin → Funções):** cole `langfuse/langfuse_filter.py`, preencha `public_key`, `secret_key` e `host`, e ative

O filtro depende de `langfuse<3.0.0` e do servidor Langfuse v2. O cabeçalho `requirements` instala a versão certa. O arquivo é a versão 1.8.0 da aula, com a linha `requirements` que o professor só acrescenta no módulo 5. Lá ele aparece como 2.0.0, com o import do Langfuse dentro de `try/except`; esse arquivo não é mostrado inteiro.

O Kubernetes Troubleshooter usa `mba-app` como namespace padrão. Troque por `demo-app-mba` ao colar.

## 4. Consultas PromQL que funcionam na aula

Os nomes de métrica dos prompts (`http_server_request_count`...) diferem dos que o Prometheus mostra:

```promql
rate(http_server_duration_milliseconds_count[5m])
histogram_quantile(0.99, sum(rate(http_server_duration_milliseconds_bucket[5m])) by (le))
rate(http_server_duration_milliseconds_count{http_status_code=~"5.."}[5m])
```

Na aula a terceira usa `http_response_status_code` e volta vazia. As séries exibidas têm o label `http_status_code`, usado acima.
