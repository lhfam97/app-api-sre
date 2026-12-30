"""
Incidents MCP — FastMCP Server

Governance tools for SRE incident response:
- register_pending_action: Register actions requiring human approval
- approve_action: Approve pending actions
- reject_action: Reject pending actions
- kill_switch: Enable/disable agent globally
- check_kill_switch: Check agent status
- get_audit_log: Retrieve audit log entries

Deployed as a pod in k3d, connected to Open WebUI via MCP (Streamable HTTP).
"""

from fastmcp import FastMCP
from pydantic import BaseModel, Field
from typing import Optional
from starlette.responses import JSONResponse
import json
import os
from datetime import datetime, timezone
from pathlib import Path

mcp = FastMCP("incidents-mcp")

AUDIT_LOG_PATH = os.getenv("AUDIT_LOG_PATH", "/data/audit_log.jsonl")
KILL_SWITCH_FILE = os.getenv("KILL_SWITCH_FILE", "/data/kill_switch_status.json")


def _ensure_data_dir():
    data_dir = Path(AUDIT_LOG_PATH).parent
    data_dir.mkdir(parents=True, exist_ok=True)


def _write_audit(event: str, details: dict) -> None:
    _ensure_data_dir()
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event,
        "details": details,
    }
    with open(AUDIT_LOG_PATH, "a") as f:
        # RECONSTRUIDO: linha nao visivel no video (get_audit_log le um JSON por linha).
        f.write(json.dumps(entry, default=str, ensure_ascii=False) + "\n")


# RECONSTRUIDO: corpo nao visivel no video. Sem arquivo, o agente comeca habilitado.
def _read_kill_switch() -> bool:
    try:
        with open(KILL_SWITCH_FILE, "r") as f:
            return json.load(f).get("enabled", True)
    except FileNotFoundError:
        return True


def _write_kill_switch(enabled: bool) -> None:
    _ensure_data_dir()
    with open(KILL_SWITCH_FILE, "w") as f:
        json.dump({"enabled": enabled, "updated_at": datetime.now(timezone.utc).isoformat()}, f)


_pending_actions: dict[str, dict] = {}


@mcp.tool()
def register_pending_action(
    action: str,
    command: str,
    blast_radius: str,
    justification: str = "",
) -> str:
    """Register a pending action that requires human confirmation before execution.
    Use when the SRE agent suggests a mitigation action with HIGH or MEDIUM blast radius.
    Returns an action_id that must be approved or rejected by a human operator.

    Args:
        action: Description of the action (e.g. 'Rolling restart deployment app-api').
        command: The kubectl command that would be executed (e.g. 'kubectl rollout restart deployment/app-api-deployment -n demo-app-mba').
        blast_radius: Impact classification: 'LOW', 'MEDIUM', or 'HIGH'.
        justification: Why this action is being suggested.
    """
    if not _read_kill_switch():
        _write_audit("kill_switch_blocked", {"action": action, "reason": "kill_switch_active"})
        return "BLOQUEADO: Kill switch esta ativo. Nenhuma acao pode ser registrada. Desative o kill switch primeiro."

    action_id = f"act-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"

    _pending_actions[action_id] = {
        "action": action,
        "command": command,
        "blast_radius": blast_radius,
        "justification": justification,
        "registered_at": datetime.now(timezone.utc).isoformat(),
        "status": "pending",
    }

    _write_audit("action_registered", {
        "action_id": action_id,
        "action": action,
        "command": command,
        "blast_radius": blast_radius,
        "justification": justification,
    })

    mode = "COPILOT (requer aprovacao humana)" if blast_radius in ("HIGH", "MEDIUM") else "SEMI-AUTONOMOUS"

    return json.dumps({
        "action_id": action_id,
        "action": action,
        "command": command,
        "blast_radius": blast_radius,
        "justification": justification,
        "mode": mode,
        "status": "pending",
        # Fim da mensagem (a partir de "Para rejeitar") RECONSTRUIDO: cortado no video.
        "message": f"Acao pendente registrada. ID: {action_id}. Para aprovar: approve_action(action_id='{action_id}'). Para rejeitar: reject_action(action_id='{action_id}', reason='...').",
    }, ensure_ascii=False)


@mcp.tool()
def approve_action(
    action_id: str,
    approver: str = "human",
) -> str:
    """Approve a pending action that was registered by the SRE agent.
    Use this when a human operator confirms that the suggested action should be executed.
    After approval, the action's command can be executed by the K8s MCP (kubectl_rollout, kubectl_scale, etc.).

    Args:
        action_id: The ID of the pending action to approve (e.g. 'act-20240615093200').
        approver: Name or identifier of the person approving. Defaults to 'human'.
    """
    if not _read_kill_switch():
        _write_audit("approve_blocked", {"action_id": action_id, "reason": "kill_switch_active"})
        return "BLOQUEADO: Kill switch esta ativo."

    if action_id not in _pending_actions:
        # RECONSTRUIDO ate o fim de _write_audit("action_approved"), espelhando reject_action.
        _write_audit("approve_not_found", {"action_id": action_id})
        return f"Acao pendente nao encontrada: {action_id}."

    action = _pending_actions.pop(action_id)

    _write_audit("action_approved", {
        "action_id": action_id,
        "approver": approver,
        "action": action.get("action"),
        "command": action.get("command"),
        "blast_radius": action.get("blast_radius"),
    })

    return json.dumps({
        "action_id": action_id,
        "status": "approved",
        "approver": approver,
        "action": action.get("action"),
        "command": action.get("command"),
        "blast_radius": action.get("blast_radius"),
        "message": f"Acao APROVADA por {approver}. Prossiga com a execucao via kubectl_rollout_restart ou kubectl_scale.",
    }, ensure_ascii=False)


@mcp.tool()
def reject_action(
    action_id: str,
    reason: str = "",
) -> str:
    """Reject a pending action with a reason.
    Use this when the human operator decides not to proceed with the suggested action.

    Args:
        action_id: The ID of the pending action to reject.
        reason: Reason for rejection. Always provide a reason for the audit log.
    """
    if action_id not in _pending_actions:
        _write_audit("reject_not_found", {"action_id": action_id})
        return f"Acao pendente nao encontrada: {action_id}."

    action = _pending_actions.pop(action_id)

    _write_audit("action_rejected", {
        "action_id": action_id,
        "reason": reason,
        "action": action.get("action"),
        "blast_radius": action.get("blast_radius"),
    })

    return json.dumps({
        "action_id": action_id,
        "status": "rejected",
        "reason": reason,
        "action": action.get("action"),
        "blast_radius": action.get("blast_radius"),
        "message": f"Acao REJEITADA. Motivo: {reason}. Sugira uma acao alternativa.",
    }, ensure_ascii=False)


@mcp.tool()
def kill_switch(
    enable: bool,
) -> str:
    """Enable or disable the SRE agent globally. When disabled (enable=False), ALL actions are blocked.
    This is the emergency stop button. Use enable=True to re-enable the agent.

    Args:
        enable: True to enable the agent (normal operation), False to disable (block everything).
    """
    _write_kill_switch(enable)
    state = "ATIVADO" if enable else "DESATIVADO"

    _write_audit("kill_switch_toggled", {"enabled": enable})

    if enable:
        return "Kill switch ATIVADO. Agente reabilitado. Acoes normais retomadas."
    else:
        return "Kill switch DESATIVADO. Agente bloqueado. Nenhuma acao sera executada."


@mcp.tool()
def check_kill_switch() -> str:
    """Check if the SRE agent is currently enabled or disabled.
    Use before executing any action to verify the agent is operational."""
    enabled = _read_kill_switch()
    state = "ATIVADO (agente funcionando normalmente)" if enabled else "DESATIVADO (agente bloqueado, nenhuma acao)"
    _write_audit("kill_switch_checked", {"enabled": enabled})
    return f"Kill switch: {state}"


@mcp.tool()
def get_audit_log(
    last_n: int = 10,
) -> str:
    """Retrieve the last N entries from the audit log.
    Use to review recent actions, approvals, rejections, and kill switch events.

    Args:
        last_n: Number of recent entries to retrieve. Defaults to 10.
    """
    try:
        with open(AUDIT_LOG_PATH, "r") as f:
            lines = f.readlines()
        entries = lines[-last_n:]
        parsed = [json.loads(line) for line in entries]
        return json.dumps(parsed, indent=2, default=str, ensure_ascii=False)
    except FileNotFoundError:
        return "Audit log vazio. Nenhuma acao registrada ainda."
    except Exception as e:
        return f"Erro ao ler audit log: {e}"


@mcp.custom_route("/health", methods=["GET"])
async def health_check(request):
    return JSONResponse({"status": "healthy", "service": "incidents-mcp"})


if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="0.0.0.0", port=8000)
