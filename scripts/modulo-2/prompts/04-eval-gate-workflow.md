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
