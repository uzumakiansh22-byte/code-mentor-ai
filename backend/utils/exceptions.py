"""
Shared exceptions for utility / service layers.
"""


class AnalyzerError(Exception):
    """Raised when static analysis input or tooling fails."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "analyzer_error",
        details: dict | None = None,
    ) -> None:
        self.message = message
        self.code = code
        self.details = details or {}
        super().__init__(message)

    def to_dict(self) -> dict:
        """Format error as a JSON-serializable dictionary."""
        return {
            "success": False,
            "service": "analyzer",
            "error": {
                "code": self.code,
                "message": self.message,
                "details": self.details,
            },
        }


class GeminiServiceError(Exception):
    """Raised when a configured AI provider call or response processing fails."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "ai_service_error",
        service: str = "ai",
        details: dict | None = None,
    ) -> None:
        self.message = message
        self.code = code
        self.service = service
        self.details = details or {}
        super().__init__(message)

    def to_dict(self) -> dict:
        """Format error as a JSON-serializable dictionary."""
        return {
            "success": False,
            "service": self.service,
            "error": {
                "code": self.code,
                "message": self.message,
                "details": self.details,
            },
        }
