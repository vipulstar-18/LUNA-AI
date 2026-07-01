from app.core.enums import RiskLevel
from app.memory.service import memory_service
from app.tools.registry import register_tool


@register_tool("luna.memory.create", "Store an inspectable user memory.", risk_level=RiskLevel.LOW)
def create_memory(arguments: dict) -> dict:
    item = memory_service.create(
        content=arguments["content"],
        user_id=arguments.get("user_id"),
        importance=float(arguments.get("importance", 0.5)),
        metadata={"created_by": "tool"},
    )
    return item.model_dump(mode="json")


@register_tool("luna.memory.search", "Search local memories.", risk_level=RiskLevel.SAFE)
def search_memory(arguments: dict) -> list[dict]:
    return memory_service.search(
        arguments.get("query"),
        user_id=arguments.get("user_id"),
        limit=int(arguments.get("limit", 10)),
    )


@register_tool(
    "luna.communication.draft",
    "Draft a message without sending it.",
    risk_level=RiskLevel.MEDIUM,
    requires_confirmation=False,
)
def draft_message(arguments: dict) -> dict:
    return {
        "recipient": arguments.get("recipient"),
        "channel": arguments.get("channel", "manual"),
        "body": arguments.get("body", ""),
        "status": "draft_only",
        "send_requires_confirmation": True,
    }


@register_tool(
    "luna.files.delete_request",
    "Prepare a file deletion request. Actual deletion requires confirmation and OS permissions.",
    risk_level=RiskLevel.HIGH,
    requires_confirmation=True,
)
def file_delete_request(arguments: dict) -> dict:
    return {"path": arguments.get("path"), "status": "confirmation_required"}


@register_tool("luna.security.checklist", "Return defensive security recommendations.", risk_level=RiskLevel.SAFE)
def defensive_security_checklist(arguments: dict) -> dict:
    scope = arguments.get("scope", "local device")
    return {
        "scope": scope,
        "mode": "defensive_only",
        "checks": [
            "Apply OS and browser updates.",
            "Enable disk encryption and screen lock.",
            "Review app permissions for microphone, camera, contacts, and files.",
            "Use a password manager and hardware-backed MFA where possible.",
            "Back up important files before changing security settings.",
        ],
    }
