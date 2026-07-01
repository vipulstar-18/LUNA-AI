from typing import Any


class LunaError(Exception):
    """Base exception for LUNA domain errors."""

    def __init__(self, message: str, *, code: str = "luna_error", details: dict[str, Any] | None = None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "details": self.details,
        }


class ValidationError(LunaError):
    def __init__(self, message: str, *, details: dict[str, Any] | None = None):
        super().__init__(message, code="validation_error", details=details)


class PermissionDeniedError(LunaError):
    def __init__(self, message: str = "Permission denied", *, details: dict[str, Any] | None = None):
        super().__init__(message, code="permission_denied", details=details)


class ConfirmationRequiredError(LunaError):
    def __init__(self, message: str = "Confirmation required", *, details: dict[str, Any] | None = None):
        super().__init__(message, code="confirmation_required", details=details)

