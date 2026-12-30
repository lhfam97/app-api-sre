"""
Fault Injection MCP — FastMCP Server

Chaos engineering tools for DEMO purposes only:
- inject_fault: Inject faults (OOMKilled, CrashLoop, latency) into the cluster
- remove_fault: Remove all injected faults and restore normal state

Deployed as a pod in k3d, connected to Open WebUI via MCP (Streamable HTTP).
This MCP does NOT go to production — it is only for classroom DEMO simulation.
"""

from fastmcp import FastMCP
from starlette.responses import JSONResponse
import subprocess
import json
from datetime import datetime, timezone

mcp = FastMCP("fault-injection-mcp")

NAMESPACE = "demo-app-mba"
DEPLOYMENT = "app-api-deployment"


def _kubectl(*args: str) -> tuple[int, str, str]:
    result = subprocess.run(
        ["kubectl", *args],
        capture_output=True,
        text=True,
    )
    return result.returncode, result.stdout.strip(), result.stderr.strip()


def _get_deployment() -> dict:
    rc, stdout, stderr = _kubectl("get", "deployment", DEPLOYMENT, "-n", NAMESPACE, "-o", "json")
    if rc != 0:
        return {}
    return json.loads(stdout)


def _patch_deployment(patch: list) -> tuple[int, str, str]:
    patch_json = json.dumps(patch)
    return _kubectl("patch", "deployment", DEPLOYMENT, "-n", NAMESPACE, "--type", "json", "-p", patch_json)


@mcp.custom_route("/health", methods=["GET"])
async def health_check(request):
    return JSONResponse({"status": "healthy", "service": "fault-injection-mcp"})


@mcp.tool()
def inject_fault(
    fault_type: str = "oomkilled",
) -> str:
    """Inject a fault into the app-api deployment for DEMO purposes.
    Use this to simulate real incidents in the classroom. Always use remove_fault to restore after.

    Fault types:
    - oomkilled: Sets memory limit to 32Mi (causes OOMKilled restarts)
    - crashloop: Adds INVALID_ENV=true env var (causes CrashLoopBackOff)
    - latency: Adds a 5s startup delay env var (simulates high latency)
    """
    deploy = _get_deployment()
    if not deploy:
        return json.dumps({
            "status": "error",
            "message": f"Deployment {DEPLOYMENT} not found in namespace {NAMESPACE}. Certifique-se de que o deploy foi feito.",
        }, ensure_ascii=False)

    now = datetime.now(timezone.utc).isoformat()

    if fault_type == "oomkilled":
        patch = [
            {"op": "replace", "path": "/spec/template/spec/containers/0/resources/limits/memory", "value": "32Mi"},
        ]
        rc, out, err = _patch_deployment(patch)
        if rc != 0:
            return json.dumps({"status": "error", "message": f"Falha ao injetar OOMKilled: {err}"}, ensure_ascii=False)
        return json.dumps({
            "status": "injected",
            "fault_type": "oomkilled",
            "timestamp": now,
            "message": "Fault OOMKilled injetada. Memory limit setado para 32Mi. O pod vai reiniciar com OOMKilled. Use remove_fault para restaurar.",
            "expected_symptom": "Pods em OOMKilled, reiniciando em loop",
        }, ensure_ascii=False)

    elif fault_type == "crashloop":
        patch = [
            {"op": "add", "path": "/spec/template/spec/containers/0/env/-", "value": {"name": "CRASH_LOOP_INJECTED", "value": "true"}},
        ]
        rc, out, err = _patch_deployment(patch)
        if rc != 0:
            return json.dumps({"status": "error", "message": f"Falha ao injetar CrashLoop: {err}"}, ensure_ascii=False)
        return json.dumps({
            "status": "injected",
            "fault_type": "crashloop",
            "timestamp": now,
            "message": "Fault CrashLoopBackOff injetada. Env CRASH_LOOP_INJECTED=true adicionada. Use remove_fault para restaurar.",
            "expected_symptom": "Pods em CrashLoopBackOff",
            "note": "O app precisa tratar a env CRASH_LOOP_INJECTED para crashar. Se nao tratar, adicione logica no app ou use oomkilled.",
        }, ensure_ascii=False)

    elif fault_type == "latency":
        patch = [
            {"op": "add", "path": "/spec/template/spec/containers/0/env/-", "value": {"name": "INJECT_LATENCY_MS", "value": "5000"}},
        ]
        rc, out, err = _patch_deployment(patch)
        if rc != 0:
            return json.dumps({"status": "error", "message": f"Falha ao injetar latencia: {err}"}, ensure_ascii=False)
        return json.dumps({
            "status": "injected",
            "fault_type": "latency",
            "timestamp": now,
            "message": "Fault de latencia injetada. Env INJECT_LATENCY_MS=5000 adicionada. Use remove_fault para restaurar.",
            "expected_symptom": "Requests com latencia elevada (>5s)",
            "note": "O app precisa ler INJECT_LATENCY_MS para simular a latencia. Se nao tratar, use oomkilled.",
        }, ensure_ascii=False)

    else:
        return json.dumps({
            "status": "error",
            "message": f"Tipo de fault desconhecido: {fault_type}. Tipos validos: oomkilled, crashloop, latency",
        }, ensure_ascii=False)


@mcp.tool()
def remove_fault() -> str:
    """Remove all injected faults and restore the app-api deployment to normal state.
    Use after the DEMO to restore: resets memory limits to 256Mi and removes injected env vars.
    """
    deploy = _get_deployment()
    if not deploy:
        return json.dumps({"status": "error", "message": f"Deployment {DEPLOYMENT} not found."}, ensure_ascii=False)

    now = datetime.now(timezone.utc).isoformat()
    patches = []

    containers = deploy.get("spec", {}).get("template", {}).get("spec", {}).get("containers", [])
    if not containers:
        return json.dumps({"status": "error", "message": "Nenhum container encontrado no deployment."}, ensure_ascii=False)

    container = containers[0]

    # RECONSTRUIDO: o fim das duas linhas abaixo estava coberto por uma notificacao no video.
    current_memory_limit = container.get("resources", {}).get("limits", {}).get("memory", "")
    if current_memory_limit != "256Mi":
        patches.append({"op": "replace", "path": "/spec/template/spec/containers/0/resources/limits/memory", "value": "256Mi"})

    env_list = container.get("env", [])
    env_names_to_remove = {"CRASH_LOOP_INJECTED", "INJECT_LATENCY_MS"}
    # RECONSTRUIDO: a montagem de remove_indices nao aparece legivel no video.
    remove_indices = [i for i, env in enumerate(env_list) if env.get("name") in env_names_to_remove]

    for idx in reversed(remove_indices):
        patches.append({"op": "remove", "path": f"/spec/template/spec/containers/0/env/{idx}"})

    if not patches:
        return json.dumps({
            "status": "clean",
            "timestamp": now,
            "message": "Nenhuma fault injetada encontrada. Deployment ja esta em estado normal.",
        }, ensure_ascii=False)

    rc, out, err = _patch_deployment(patches)
    if rc != 0:
        return json.dumps({"status": "error", "message": f"Falha ao remover faults: {err}"}, ensure_ascii=False)

    return json.dumps({
        "status": "restored",
        "timestamp": now,
        "patches_applied": len(patches),
        "message": f"Todas as faults removidas. Deployment restaurado ao estado normal. {len(patches)} patch(es) aplicado(s).",
    }, ensure_ascii=False)


if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="0.0.0.0", port=8000)
