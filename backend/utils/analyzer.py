"""
Static code analysis using pylint, flake8, and bandit.

These tools work on Python source code. For other languages, empty lists
are returned until additional analyzers are added.

Usage:
    from utils.analyzer import get_code_analyzer

    analyzer = get_code_analyzer()
    result = analyzer.analyze(code="def foo(): pass", language="python")
    # result == {"bugs": [...], "security": [...], "style": [...]}
"""

import json
import re
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Any

from utils.exceptions import AnalyzerError

# Map common language names to file extensions for temp files
LANGUAGE_EXTENSIONS: dict[str, str] = {
    "python": ".py",
    "py": ".py",
}

# How long each tool may run (seconds) before we stop waiting
TOOL_TIMEOUT_SECONDS = 30


class CodeAnalyzer:
    """
    Run pylint, flake8, and bandit on a code snippet.

    - pylint  → logic / bug issues        → "bugs"
    - flake8  → PEP 8 style issues        → "style"
    - bandit  → security vulnerabilities  → "security"
    """

    def analyze(self, code: str, language: str) -> dict[str, list[dict[str, Any]]]:
        """
        Analyze code and return grouped findings.

        Args:
            code: Source code as a string.
            language: Programming language (e.g. "python").

        Returns:
            {
                "bugs": [...],       # from pylint
                "security": [...],   # from bandit
                "style": [...],      # from flake8
            }
        """
        self._validate_input(code, language)

        # Only Python is supported by these three tools today
        if not self._is_python(language):
            return {"bugs": [], "security": [], "style": []}

        # Write code to a temporary .py file so CLI tools can read it
        temp_path = self._write_temp_file(code, language)

        try:
            bugs = self._run_pylint(temp_path)
            style = self._run_flake8(temp_path)
            security = self._run_bandit(temp_path)
        finally:
            # Always delete the temp file when we are done
            temp_path.unlink(missing_ok=True)

        return {
            "bugs": bugs,
            "security": security,
            "style": style,
        }

    # -------------------------------------------------------------------------
    # Tool runners (each calls one CLI tool via subprocess)
    # -------------------------------------------------------------------------

    def _run_pylint(self, file_path: Path) -> list[dict[str, Any]]:
        """
        Run pylint and parse JSON output into the "bugs" list.

        pylint checks for errors, warnings, and code smells.
        """
        command = [
            sys.executable,
            "-m",
            "pylint",
            str(file_path),
            "--output-format=json",
            "--score=no",  # skip rating line; we only want issues
            # Disable noisy checks that often appear on short pasted snippets
            "--disable=C0114,C0115,C0116,R0903",
        ]

        stdout, stderr = self._run_command(command, tool_name="pylint")

        # pylint exits with non-zero when issues exist — that is expected
        if not stdout.strip():
            return []

        try:
            raw_issues = json.loads(stdout)
        except json.JSONDecodeError as exc:
            raise AnalyzerError(
                "Could not parse pylint output.",
                code="parse_error",
                details={"stderr": stderr[:300]},
            ) from exc

        findings: list[dict[str, Any]] = []
        for issue in raw_issues:
            findings.append(
                {
                    "tool": "pylint",
                    "line": issue.get("line"),
                    "column": issue.get("column"),
                    "message": issue.get("message", ""),
                    "rule": issue.get("message-id", issue.get("symbol", "")),
                    "severity": self._map_pylint_severity(issue.get("type", "")),
                }
            )

        return findings

    def _run_flake8(self, file_path: Path) -> list[dict[str, Any]]:
        """
        Run flake8 and parse line-based output into the "style" list.

        flake8 enforces PEP 8 style and simple syntax checks.
        """
        command = [
            sys.executable,
            "-m",
            "flake8",
            str(file_path),
            "--format=%(row)d:%(col)d:%(code)s:%(text)s",
        ]

        stdout, stderr = self._run_command(command, tool_name="flake8")

        # flake8 also uses non-zero exit when issues are found
        if not stdout.strip():
            return []

        findings: list[dict[str, Any]] = []
        # Example line: 3:1:E302:expected 2 blank lines, found 1
        pattern = re.compile(
            r"^(?P<line>\d+):(?P<column>\d+):(?P<rule>[A-Z]\d+):(?P<message>.+)$"
        )

        for line in stdout.splitlines():
            match = pattern.match(line.strip())
            if not match:
                continue

            findings.append(
                {
                    "tool": "flake8",
                    "line": int(match.group("line")),
                    "column": int(match.group("column")),
                    "message": match.group("message").strip(),
                    "rule": match.group("rule"),
                    "severity": "style",
                }
            )

        return findings

    def _run_bandit(self, file_path: Path) -> list[dict[str, Any]]:
        """
        Run bandit and parse JSON output into the "security" list.

        bandit scans for common security issues (e.g. hardcoded passwords).
        """
        command = [
            sys.executable,
            "-m",
            "bandit",
            "-f",
            "json",
            "-q",  # quiet — less console noise
            str(file_path),
        ]

        stdout, stderr = self._run_command(command, tool_name="bandit")

        if not stdout.strip():
            return []

        try:
            report = json.loads(stdout)
        except json.JSONDecodeError as exc:
            raise AnalyzerError(
                "Could not parse bandit output.",
                code="parse_error",
                details={"stderr": stderr[:300]},
            ) from exc

        findings: list[dict[str, Any]] = []
        for issue in report.get("results", []):
            findings.append(
                {
                    "tool": "bandit",
                    "line": issue.get("line_number"),
                    "column": issue.get("col_offset"),
                    "message": issue.get("issue_text", ""),
                    "rule": issue.get("test_id", ""),
                    "severity": str(issue.get("issue_severity", "UNDEFINED")).lower(),
                }
            )

        return findings

    # -------------------------------------------------------------------------
    # Helpers
    # -------------------------------------------------------------------------

    def _run_command(
        self,
        command: list[str],
        *,
        tool_name: str,
    ) -> tuple[str, str]:
        """
        Run a CLI tool and return (stdout, stderr).

        Many linters exit with code 1 when they find issues — that is normal.
        We only raise if the tool cannot be started or times out.
        """
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=TOOL_TIMEOUT_SECONDS,
                check=False,  # do not raise on non-zero exit (issues = non-zero)
            )
        except FileNotFoundError as exc:
            raise AnalyzerError(
                f"{tool_name} is not installed. Run: pip install {tool_name}",
                code="tool_not_found",
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise AnalyzerError(
                f"{tool_name} timed out after {TOOL_TIMEOUT_SECONDS} seconds.",
                code="timeout",
            ) from exc

        return result.stdout, result.stderr

    @staticmethod
    def _write_temp_file(code: str, language: str) -> Path:
        """Save code to a temporary file with the correct extension."""
        extension = LANGUAGE_EXTENSIONS.get(language.strip().lower(), ".py")

        # delete=False because we need the path after the context manager closes
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=extension,
            prefix="codementor_",
            delete=False,
            encoding="utf-8",
        ) as temp_file:
            temp_file.write(code)
            temp_path = Path(temp_file.name)

        return temp_path

    @staticmethod
    def _is_python(language: str) -> bool:
        """Return True if the language is Python (the only supported one for now)."""
        return language.strip().lower() in LANGUAGE_EXTENSIONS

    @staticmethod
    def _validate_input(code: str, language: str) -> None:
        """Make sure we have something to analyze."""
        if not code or not code.strip():
            raise AnalyzerError(
                "Code cannot be empty.",
                code="invalid_input",
            )
        if not language or not language.strip():
            raise AnalyzerError(
                "Programming language is required.",
                code="invalid_input",
            )

    @staticmethod
    def _map_pylint_severity(issue_type: str) -> str:
        """Convert pylint type (error, warning, ...) to a simple severity string."""
        mapping = {
            "error": "high",
            "warning": "medium",
            "convention": "low",
            "refactor": "low",
            "info": "info",
        }
        return mapping.get(issue_type.lower(), "medium")


@lru_cache
def get_code_analyzer() -> CodeAnalyzer:
    """Return a shared CodeAnalyzer instance (reused across requests)."""
    return CodeAnalyzer()
