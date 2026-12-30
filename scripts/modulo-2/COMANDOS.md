# Módulo 2: CI/CD e segurança

Os arquivos que estes prompts geram já estão no repositório.

| Prompt | Arquivo gerado |
|---|---|
| `prompts/01-deploy-workflow.md` | `.github/workflows/deploy.yml` |
| `prompts/02-security-agent.md` | `agent/security_agent.py` |
| `prompts/03-security-workflow.md` | `.github/workflows/security.yml` |
| `prompts/04-eval-gate-workflow.md` | `.github/workflows/eval-gate.yml` |

## Runner self-hosted

Os workflows usam `runs-on: self-hosted`. No GitHub: Settings → Actions → Runners → New self-hosted runner, e siga os comandos da página. Depois:

```bash
./config.sh --url https://github.com/<usuario>/<repo> --token <token-da-pagina>
./run.sh
```

Em repositório público, um pull request de terceiros pode executar código na sua máquina pelo runner. Exija aprovação para workflows de forks ou deixe o repositório privado.

## Secrets (Settings → Secrets and variables → Actions)

`SONAR_TOKEN`, `SONAR_HOST_URL`, `LLM_BASE_URL`, `LLM_MODEL`, `AGENT_PAT`

O `eval-gate.yml` usa o LM Studio em `http://localhost:1234/v1`, então o servidor local precisa estar ligado.

## Validação local

```bash
actionlint .github/workflows/*.yml
python3 -m py_compile agent/security_agent.py
```
