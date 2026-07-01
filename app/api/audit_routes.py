from fastapi import APIRouter, Depends, HTTPException, status

from app.audit.audit_logger import audit_logger
from app.security.dependencies import require_local_api_key


audit_router = APIRouter(prefix="/audit", tags=["audit"], dependencies=[Depends(require_local_api_key)])


@audit_router.get("")
def list_audit_events(limit: int = 100, offset: int = 0) -> list[dict]:
    events = audit_logger.list_events(limit=min(max(limit, 1), 500), offset=max(offset, 0))
    return [event.model_dump(mode="json") for event in events]


@audit_router.get("/{event_id}")
def get_audit_event(event_id: str) -> dict:
    event = audit_logger.get_event(event_id)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audit event not found")
    return event.model_dump(mode="json")
