"""
Configuration-related errors with clear, beginner-friendly messages.
"""


class ConfigurationError(Exception):
    """Raised when .env or environment variables are missing or invalid."""

    def __init__(self, message: str, details: list[str] | None = None) -> None:
        self.details = details or []
        super().__init__(self.format_message(message))

    @staticmethod
    def format_message(message: str, details: list[str] | None = None) -> str:
        lines = [message]
        if details:
            lines.append("")
            lines.append("Fix the following:")
            lines.extend(f"  • {item}" for item in details)
        return "\n".join(lines)
