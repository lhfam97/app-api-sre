# Automations do Open WebUI

Menu do usuário → Automações → Nova Automação. Na aula os prompts foram colados com `\n` literais; aqui eles viraram quebras de linha. O campo "Personalizado" recebe uma RRULE. As RRULEs abaixo foram escritas a partir do intervalo dito na aula, porque o campo aparece cortado na tela.

> Os prompts da aula citam o namespace `mba-app`, que não existe no cluster; o agente tenta, falha e só então usa `demo-app-mba`. **Aqui já está corrigido para `demo-app-mba`.** Também mantêm nomes de ferramentas do módulo 3 (`pods_list`, `promql_query`...). No módulo 4 as equivalentes são `kubectl_get`, `kubectl_logs` e `query_range`.

> As métricas citadas (`http_server_request_count`, `status_code`) também não são as que aparecem no Prometheus da aula. Veja `modulo-3/COMANDOS.md`.

## SRE Health Check — a cada 5 minutos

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

## SLO Monitor — a cada 15 minutos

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

## Postmortem Reminder — diário, 9h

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
