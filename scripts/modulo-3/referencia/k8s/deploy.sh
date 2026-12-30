#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "=== Verificando cluster k3d ==="
if ! k3d cluster list | grep -q "mba-cluster"; then
    echo "ERRO: Cluster k3d 'mba-cluster' nao encontrado!"
    echo "Crie o cluster com: k3d cluster create mba-cluster --agents 2 --port '8080:80@loadbalancer' --wait --timeout 60s"
    exit 1
fi

echo "=== Verificando mapeamento de porta 8080 ==="
if ! k3d cluster list -o json 2>/dev/null | grep -q "8080" && ! k3d cluster list 2>/dev/null | grep -q "8080"; then
    echo "AVISO: Porta 8080 pode nao estar mapeada no LoadBalancer."
    echo "O Ingress nao vai funcionar corretamente."
    echo "Recrie o cluster com: k3d cluster create mba-cluster --agents 2 --port '8080:80@loadbalancer' --wait --timeout 60s"
fi

echo "=== Criando namespaces ==="
kubectl apply -f "${SCRIPT_DIR}/observability/namespace.yml"
kubectl apply -f "${SCRIPT_DIR}/openwebui/namespace.yml"

echo "=== Build e import da imagem mcpo ==="
docker build -t mcpo:latest -f "${SCRIPT_DIR}/mcpo.Dockerfile" "${SCRIPT_DIR}/.."
k3d image import mcpo:latest -c mba-cluster

echo "=== Aplicando stack de observability ==="
kubectl apply -f "${SCRIPT_DIR}/observability/"

echo "=== Aplicando stack openwebui ==="
kubectl apply -f "${SCRIPT_DIR}/openwebui/"

echo "=== Aguardando pods Ready ==="
kubectl wait --for=condition=Ready pods --all --namespace observability --timeout=180s || true
kubectl wait --for=condition=Ready pods --all --namespace openwebui --timeout=180s || true

echo ""
echo "=== Status dos pods ==="
kubectl get pods -n observability
echo ""
kubectl get pods -n openwebui

echo ""
echo "=== Instrucoes de /etc/hosts ==="
echo "Adicione ao /etc/hosts:"
echo "127.0.0.1 grafana.test prometheus.test tempo.test loki.test langfuse.test webui.test mcpo.test"

echo ""
echo "=== URLs de acesso (porta 8080 via Ingress) ==="
echo "Grafana:     http://grafana.test:8080 (admin/admin)"
echo "Prometheus:  http://prometheus.test:8080"
echo "Tempo:       http://tempo.test:8080"
echo "Loki:        http://loki.test:8080"
echo "LangFuse:    http://langfuse.test:8080"
echo "Open WebUI:  http://webui.test:8080"
echo "mcpo:        http://mcpo.test:8080"
