from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect

from app.audit.audit_logger import audit_logger
from app.audit.service import audit_service
from app.core.enums import ConfirmationStatus, PermissionStatus
from app.core.errors import ConfirmationRequiredError, LunaError
from app.core.models import DeviceProfile, ToolExecutionRequest, UserCommand
from app.devices.service import device_service
from app.executor.service import tool_executor
from app.llm.ollama import ollama_adapter
from app.memory.service import memory_service
from app.modules.catalog import MODULES
from app.permissions.confirmations import confirmation_store
from app.planner.service import planner
from app.security.dependencies import require_local_api_key
from app.safety.policies import safety_engine
from app.tools.registry import tool_registry
from app.voice.adapters import voice_service


router = APIRouter(dependencies=[Depends(require_local_api_key)])


@router.post("/commands")
async def command(command: UserCommand) -> dict:
    decision = safety_engine.evaluate_text(command.text)
    audit_logger.log_incoming_command(command_id=command.id, actor_id=command.user_id, text=command.text, source=command.source)
    audit_logger.log_permission_decision(
        actor_id=command.user_id,
        command_id=command.id,
        subject="command",
        decision=decision,
    )
    plan = planner.create_plan(command)
    audit_logger.log_generated_plan(command_id=command.id, actor_id=command.user_id, plan=plan)
    if decision.status == PermissionStatus.BLOCKED:
        return {"message": decision.reason, "plan": plan.model_dump(mode="json"), "blocked": True}
    try:
        memories = memory_service.search(command.text, user_id=command.user_id, limit=5)
        prompt = f"User command: {command.text}\nRelevant local memories: {memories}\nAnswer as LUNA, local-first and concise."
        answer = await ollama_adapter.generate(prompt, system="You are LUNA, a safe local-first personal assistant.")
        if answer.startswith("Local model is not available"):
            answer = "I can help with that locally, but the Ollama model is not running yet. The request was safety-checked and planned."
        return {"message": answer, "plan": plan.model_dump(mode="json"), "blocked": False}
    except Exception as exc:
        audit_logger.log_error(error=exc, actor_id=command.user_id, command_id=command.id, context={"route": "commands"})
        raise


@router.get("/tools")
def list_tools() -> list[dict]:
    return [tool.model_dump(mode="json") for tool in tool_registry.list()]


@router.post("/tools/execute")
def execute_tool(request: ToolExecutionRequest, confirmed: bool = False) -> dict:
    try:
        return tool_executor.execute(request, actor_id="local-user", confirmed=confirmed).model_dump(mode="json")
    except ConfirmationRequiredError as exc:
        audit_logger.log_error(error=exc, actor_id="local-user", command_id=request.command_id, context={"tool_name": request.tool_name})
        raise HTTPException(status_code=409, detail=exc.to_dict()) from exc
    except LunaError as exc:
        audit_logger.log_error(error=exc, actor_id="local-user", command_id=request.command_id, context={"tool_name": request.tool_name})
        raise HTTPException(status_code=400, detail=exc.to_dict()) from exc


@router.get("/tools/history")
def tool_history() -> list[dict]:
    return tool_executor.history()


@router.get("/audit")
def audit_events(limit: int = 100) -> list[dict]:
    return audit_service.list_events(limit=limit)


@router.get("/memories")
def list_memories(query: str | None = None, user_id: str | None = None) -> list[dict]:
    return memory_service.search(query, user_id=user_id)


@router.post("/memories")
def create_memory(content: str, user_id: str | None = None) -> dict:
    item = memory_service.create(content, user_id=user_id)
    audit_service.record("memory.created", actor_id=user_id, payload={"memory_id": str(item.id)})
    return item.model_dump(mode="json")


@router.delete("/memories/{memory_id}")
def delete_memory(memory_id: str) -> dict:
    deleted = memory_service.delete(memory_id)
    audit_service.record("memory.deleted", payload={"memory_id": memory_id, "deleted": deleted})
    return {"deleted": deleted}


@router.get("/confirmations")
def pending_confirmations() -> list[dict]:
    return confirmation_store.list_pending()


@router.post("/confirmations/{confirmation_id}/{status}")
def set_confirmation(confirmation_id: str, status: ConfirmationStatus) -> dict:
    updated = confirmation_store.set_status(confirmation_id, status)
    audit_logger.log_confirmation_status(confirmation_id=confirmation_id, status=status.value, actor_id="local-user")
    return {"updated": updated}


@router.get("/devices")
def devices() -> list[dict]:
    return device_service.list_devices()


@router.post("/devices")
def register_device(profile: DeviceProfile) -> dict:
    registered = device_service.register(profile)
    audit_service.record("device.registered", actor_id=profile.owner_user_id, payload={"device_id": profile.device_id})
    return registered.model_dump(mode="json")


@router.websocket("/devices/ws/{device_id}")
async def device_socket(websocket: WebSocket, device_id: str) -> None:
    await device_service.connect(device_id, websocket)
    try:
        while True:
            payload = await websocket.receive_json()
            audit_service.record("device.message", actor_id=device_id, payload=payload)
            await websocket.send_json({"type": "ack", "device_id": device_id})
    except WebSocketDisconnect:
        device_service.disconnect(device_id)


@router.get("/voice/status")
def voice_status() -> dict:
    return voice_service.status().__dict__


@router.get("/modules")
def modules() -> list[dict]:
    return MODULES
