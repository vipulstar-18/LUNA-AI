import json
from typing import Any

from app.core.database import db_connection
from app.core.enums import MemoryType
from app.core.models import MemoryItem
from app.core.time_utils import utc_now


class MemoryService:
    def create(
        self,
        content: str,
        *,
        memory_type: MemoryType = MemoryType.FACT,
        user_id: str | None = None,
        importance: float = 0.5,
        metadata: dict[str, Any] | None = None,
    ) -> MemoryItem:
        item = MemoryItem(
            memory_type=memory_type,
            content=content,
            user_id=user_id,
            importance=importance,
            metadata=metadata or {},
        )
        data = item.model_dump(mode="json")
        with db_connection() as db:
            db.execute(
                """
                INSERT INTO memories
                (id, memory_type, content, user_id, importance, metadata_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data["id"],
                    data["memory_type"],
                    data["content"],
                    data["user_id"],
                    data["importance"],
                    json.dumps(data["metadata"]),
                    data["created_at"],
                    data["updated_at"],
                ),
            )
        return item

    def search(self, query: str | None = None, *, user_id: str | None = None, limit: int = 25) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if query:
            clauses.append("content LIKE ?")
            params.append(f"%{query}%")
        if user_id:
            clauses.append("(user_id = ? OR user_id IS NULL)")
            params.append(user_id)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(limit)
        with db_connection() as db:
            rows = db.execute(
                f"SELECT * FROM memories {where} ORDER BY importance DESC, updated_at DESC LIMIT ?",
                params,
            ).fetchall()
        return [self._row_to_dict(row) for row in rows]

    def delete(self, memory_id: str) -> bool:
        with db_connection() as db:
            result = db.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
        return result.rowcount > 0

    def clear_for_user(self, user_id: str) -> int:
        with db_connection() as db:
            result = db.execute("DELETE FROM memories WHERE user_id = ?", (user_id,))
        return result.rowcount

    def remember_interaction_summary(self, user_id: str, summary: str) -> MemoryItem:
        return self.create(
            summary,
            memory_type=MemoryType.SUMMARY,
            user_id=user_id,
            importance=0.4,
            metadata={"source": "interaction"},
        )

    def _row_to_dict(self, row: Any) -> dict[str, Any]:
        return {
            "id": row["id"],
            "memory_type": row["memory_type"],
            "content": row["content"],
            "user_id": row["user_id"],
            "importance": row["importance"],
            "metadata": json.loads(row["metadata_json"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }


memory_service = MemoryService()
