#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "=== Build e import da imagem incidents-mcp ==="
docker build -t incidents-mcp:latest -f "${SCRIPT_DIR}/Dockerfile" "${SCRIPT_DIR}/"
k3d image import incidents-mcp:latest -c mba-cluster

echo "=== Aplicando stack incidents-mcp ==="
kubectl apply -f "${SCRIPT_DIR}/k8s/"

echo "=== Reiniciando incidents-mcp ==="
# "-n observability" nao aparece na aula, mas e necessario: o deployment vive nesse namespace.
kubectl rollout restart deployment/incidents-mcp -n observability
