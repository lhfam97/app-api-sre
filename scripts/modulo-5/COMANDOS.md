# Módulo 5: encerramento (demo de ponta a ponta)

## Preparação

- Filtro do Langfuse com `requirements: langfuse<3.0.0` no cabeçalho (já está em `modulo-3/langfuse/langfuse_filter.py`)
- Modelo **Inject Fault**: prompt em `system-prompts/inject-fault.md`, só com a ferramenta Fault-Injection-Mcp
- Request de memória ajustado, como em `modulo-4/COMANDOS.md`

## Roteiro no chat

Mensagens escritas a partir da fala das aulas, não copiadas da tela.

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

Acompanhamento em outro terminal:

```bash
kubectl get pods -n demo-app-mba -w
kubectl get events -n demo-app-mba --sort-by='.lastTimestamp'
```
