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
