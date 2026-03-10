from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class ScriptSpec:
    name: str
    tool_name: str
    script_path: Path
    description_path: Path
    description_text: str
    args_line: str | None


@dataclass(slots=True)
class ExecutionResult:
    script_name: str
    command: list[str]
    stdout: str
    stderr: str
    exit_code: int
    started_at: str
    finished_at: str
    duration_seconds: float
    log_path: str
    cached: bool = False
    cache_reason: str | None = None
