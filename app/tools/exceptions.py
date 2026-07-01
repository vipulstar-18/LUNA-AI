class ToolError(Exception):
    """Base exception for tool failures that should be returned as structured results."""


class ToolValidationError(ToolError):
    """Raised when tool input does not satisfy the tool input schema."""
