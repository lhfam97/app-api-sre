Gere um workflow GitHub Actions YAML para pipeline de seguranca. O workflow roda em pull_request para a branch main e executa 3 jobs: SonarQube scan, Trivy scan e Security Agent.

CONTEXTO DO REPOSITORIO (app-api):
- Linguagem: Python 3.11 (mas runner tem Python 3.9)
- Framework: FastAPI
- Diretorio de codigo: app/
- Kubernetes manifests: k8s/
- SonarQube: rodando localmente em http://localhost:9000
- Trivy: instalado no runner (CLI)
- Runner: self-hosted (macOS com sonar-scanner, trivy, python3 ja instalados)

WORKFLOW DEVE INCLUIR:

1. TRIGGER:
   - pull_request para a branch main (types: [opened, synchronize, reopened])

2. JOBS:

   Job 1 — sonar-scan:
   - runs-on: self-hosted
   - steps:
     * Checkout (actions/checkout@v4)
     * Run SonarQube Scanner:
       - env: SONAR_TOKEN, SONAR_HOST_URL (from secrets)
       - command: sonar-scanner -Dsonar.projectKey=app-api -Dsonar.sources=app -Dsonar.host.url=${SONAR_HOST_URL} -Dsonar.login=${SONAR_TOKEN} -Dsonar.qualitygate.wait=true || echo "::warning::SonarQube quality gate failed"

   Job 2 — trivy-scan:
   - runs-on: self-hosted
   - steps:
     * Checkout (actions/checkout@v4)
     * Run Trivy filesystem scan: trivy fs --format json --output trivy-results.json --severity CRITICAL,HIGH . || true
     * Run Trivy config scan: trivy config --severity CRITICAL,HIGH k8s/ || true
     * Upload Trivy results (actions/upload-artifact@v4)

   Job 3 — security-agent:
   - runs-on: self-hosted
   - needs: [sonar-scan, trivy-scan]
   - if: always()
   - steps:
     * Checkout (actions/checkout@v4)
     * Download Trivy results (actions/download-artifact@v4)
     * Install Python dependencies: pip3 install PyGithub openai requests -r requirements.txt
     * Run Security Agent:
       - env: SONAR_TOKEN, SONAR_HOST_URL, SONAR_PROJECT (hardcoded "app-api"), LLM_BASE_URL, LLM_MODEL, AGENT_PAT, GITHUB_REPOSITORY, PR_NUMBER (from github.event.pull_request.number)
       - command: python3 agent/security_agent.py

3. CONDICOES:
   - Pipeline so roda em pull_request para main
   - security-agent roda com if: always() (mesmo se sonar ou trivy falhem)
   - NAO tem job de criacao de PR (o agente so comenta no PR existente)

REQUISITOS:
- Usar actions nas versoes v4+
- Nao usar Docker-based actions (o runner e macOS self-hosted)
- sonar-scanner e trivy ja estao instalados no runner (CLI)
- PR_NUMBER e passado como variavel de ambiente para o agente
- Salvar como .github/workflows/security.yml

FORMATO DE SAIDA: Apenas o YAML do workflow, sem explicacao adicional.
