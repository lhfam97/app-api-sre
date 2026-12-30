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
