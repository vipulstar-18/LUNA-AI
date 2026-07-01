from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.audit_routes import audit_router
from app.api.routes import router
from app.config import get_settings
from app.storage.database import initialize_database


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=f"{settings.assistant_name} AI", version="0.1.0")
    initialize_database(settings.database_path)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/identity")
    def identity() -> dict[str, str]:
        return {
            "assistant_name": settings.assistant_name,
            "wake_word": settings.wake_word,
        }

    app.include_router(router, prefix="/api")
    app.include_router(audit_router)
    if settings.dashboard_enabled:
        app.mount("/", StaticFiles(directory="app/dashboard", html=True), name="dashboard")

    return app


app = create_app()
