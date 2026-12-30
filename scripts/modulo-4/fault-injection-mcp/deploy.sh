#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "=== Build e import da imagem fault-injection-mcp ==="
# Na aula o contexto era "${SCRIPT_DIR}/.." e o COPY falhava; corrigido para a propria pasta.
docker build -t fault-injection-mcp:latest -f "${SCRIPT_DIR}/Dockerfile" "${SCRIPT_DIR}"
k3d image import fault-injection-mcp:latest -c mba-cluster

echo "=== Aplicando stack fault-injection-mcp ==="
kubectl apply -f "${SCRIPT_DIR}/k8s/"
