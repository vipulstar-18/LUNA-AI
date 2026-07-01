from fastapi.testclient import TestClient
import pytest

from app.audit.audit_logger import REDACTED, audit_logger, sanitize_for_audit
from app.config import get_settings
from app.core.enums import ConfirmationStatus, PermissionStatus, RiskLevel
from app.core.models import ConfirmationRequest, Plan, PlanStep, ToolExecutionRequest
from app.main import create_app
from app.storage.database import get_connection, json_loads


@pytest.fixture(autouse=True)
def isolated_database(monkeypatch, tmp_path):
    monkeypatch.setenv("LUNA_DATABASE_PATH", str(tmp_path / "audit-test.sqlite3"))
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_audit_logger_redacts_raw_secrets_from_payload():
    event = audit_logger.log_event(
        "secret.test",
        actor_id="local-user",
        payload={
            "password": "correct-horse-battery-staple",
            "command": "login with password=inline-secret",
            "nested": {"api_key": "sk-test-secret", "safe": "visible"},
            "headers": {"Authorization": "Bearer abc123"},
        },
    )

    stored = audit_logger.get_event(event.id)

    assert stored is not None
    assert stored.payload["password"] == REDACTED
    assert stored.payload["nested"]["api_key"] == REDACTED
    assert stored.payload["nested"]["safe"] == "visible"
    assert stored.payload["headers"]["Authorization"] == REDACTED
    assert "inline-secret" not in stored.payload["command"]

    with get_connection() as connection:
        raw_payload = connection.execute(
            "SELECT payload_json FROM audit_events WHERE id = ?",
            (str(event.id),),
        ).fetchone()["payload_json"]
    assert "correct-horse-battery-staple" not in raw_payload
    assert "inline-secret" not in raw_payload
    assert "sk-test-secret" not in raw_payload
    assert "Bearer abc123" not in raw_payload


def test_audit_logger_logs_required_event_types():
    command_id = "command-1"
    plan = Plan(
        command_id=None,
        goal="Check laptop security",
        risk_level=RiskLevel.LOW,
        steps=[PlanStep(name="Review", description="Review request", order=0)],
    )
    confirmation = ConfirmationRequest(prompt="Allow tool?", risk_level=RiskLevel.HIGH)

    audit_logger.log_incoming_command(command_id=command_id, actor_id="user-1", text="hello", source="test")
    audit_logger.log_generated_plan(command_id=command_id, actor_id="user-1", plan=plan)
    audit_logger.log_permission_decision(actor_id="user-1", command_id=command_id, subject="tool:x", decision=PermissionStatus.ALLOWED)
    audit_logger.log_confirmation_request(confirmation=confirmation, actor_id="user-1")
    audit_logger.log_confirmation_status(confirmation_id=str(confirmation.id), status=ConfirmationStatus.APPROVED.value, actor_id="user-1")
    audit_logger.log_confirmation_status(confirmation_id=str(confirmation.id), status=ConfirmationStatus.DENIED.value, actor_id="user-1")
    audit_logger.log_tool_execution(tool_name="luna.security.checklist", actor_id="user-1", command_id=command_id, success=True)
    audit_logger.log_error(error="boom", actor_id="user-1", command_id=command_id)

    event_types = {event.event_type for event in audit_logger.list_events(limit=20)}

    assert {
        "command.received",
        "plan.generated",
        "permission.decision",
        "confirmation.requested",
        "confirmation.approved",
        "confirmation.denied",
        "tool.execution",
        "error",
    }.issubset(event_types)


def test_list_and_get_audit_event_by_id():
    event = audit_logger.log_event("lookup.test", payload={"ok": True})

    listed = audit_logger.list_events(limit=10)
    fetched = audit_logger.get_event(event.id)

    assert any(item.id == event.id for item in listed)
    assert fetched is not None
    assert fetched.id == event.id
    assert fetched.payload == {"ok": True}


def test_audit_api_lists_and_gets_events():
    app = create_app()
    client = TestClient(app)
    event = audit_logger.log_event("api.lookup", payload={"route": "audit"})

    list_response = client.get("/audit")
    get_response = client.get(f"/audit/{event.id}")
    missing_response = client.get("/audit/not-found")

    assert list_response.status_code == 200
    assert any(item["id"] == str(event.id) for item in list_response.json())
    assert get_response.status_code == 200
    assert get_response.json()["event_type"] == "api.lookup"
    assert missing_response.status_code == 404


def test_tool_execution_audit_redacts_secret_arguments():
    app = create_app()
    client = TestClient(app)
    request = ToolExecutionRequest(
        tool_name="luna.security.checklist",
        arguments={"scope": "laptop", "api_key": "sk-never-store-this"},
    )

    response = client.post("/api/tools/execute", json=request.model_dump(mode="json"))

    assert response.status_code == 200
    events = audit_logger.list_events(limit=20)
    tool_events = [event for event in events if event.event_type in {"tool.requested", "tool.execution"}]
    assert tool_events
    assert all(event.payload.get("arguments", {}).get("api_key") == REDACTED for event in tool_events)

    with get_connection() as connection:
        rows = connection.execute("SELECT payload_json FROM audit_events").fetchall()
    raw_payloads = [json_loads(row["payload_json"], default={}) for row in rows]
    assert "sk-never-store-this" not in str(raw_payloads)
