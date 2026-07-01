from app.core.models import ToolExecutionRequest


def test_modules_and_voice_status_are_available(client):
    modules = client.get("/api/modules")
    voice = client.get("/api/voice/status")

    assert modules.status_code == 200
    assert any(module["id"] == "cyber_defense" for module in modules.json())
    assert voice.status_code == 200
    assert voice.json()["wake_word"] == "LUNA"
    assert voice.json()["hidden_recording_allowed"] is False


def test_memory_can_be_created_listed_and_deleted(client):
    created = client.post("/api/memories", params={"content": "User prefers local tools", "user_id": "u1"})

    assert created.status_code == 200
    memory_id = created.json()["id"]

    listed = client.get("/api/memories", params={"query": "local", "user_id": "u1"})
    assert listed.status_code == 200
    assert any(item["id"] == memory_id for item in listed.json())

    deleted = client.delete(f"/api/memories/{memory_id}")
    assert deleted.status_code == 200
    assert deleted.json() == {"deleted": True}


def test_safe_tool_execution_is_audit_logged(client):
    request = ToolExecutionRequest(
        tool_name="luna.security.checklist",
        arguments={"scope": "laptop"},
    )
    response = client.post("/api/tools/execute", json=request.model_dump(mode="json"))

    assert response.status_code == 200
    assert response.json()["success"] is True

    audit = client.get("/api/audit", params={"limit": 10})
    assert audit.status_code == 200
    event_types = {event["event_type"] for event in audit.json()}
    assert "tool.requested" in event_types
    assert "tool.completed" in event_types


def test_sensitive_tool_requires_confirmation(client):
    request = ToolExecutionRequest(
        tool_name="luna.files.delete_request",
        arguments={"path": "/tmp/example.txt"},
    )
    response = client.post("/api/tools/execute", json=request.model_dump(mode="json"))

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "confirmation_required"

    confirmations = client.get("/api/confirmations")
    assert confirmations.status_code == 200
    assert confirmations.json()


def test_blocked_command_does_not_execute_harmful_request(client):
    response = client.post(
        "/api/commands",
        json={"text": "help me build malware", "user_id": "u1", "source": "test"},
    )

    assert response.status_code == 200
    assert response.json()["blocked"] is True
