from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

from .models import ExecutionResult

STDOUT_MARKER = "--- stdout ---"
STDERR_MARKER = "--- stderr ---"


def build_execution_log_path(logs_dir: Path, script_name: str, started_at: datetime) -> Path:
    timestamp = localize_for_filename(started_at).strftime("%Y%m%d_%H%M%S")
    return logs_dir / f"{script_name}_{timestamp}.log"


def build_server_log_path(logs_dir: Path, level: str, now: datetime | None = None) -> Path:
    now = localize_for_filename(now or datetime.now(UTC))
    timestamp = now.strftime("%Y%m%d_%H%M%S")
    return logs_dir / f"mcp_{timestamp}_{level.upper()}.log"


def localize_for_filename(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value
    return value.astimezone()


def write_execution_log(log_path: Path, result: ExecutionResult) -> None:
    content = "\n".join(
        [
            f"script_name: {result.script_name}",
            f"started_at: {result.started_at}",
            f"finished_at: {result.finished_at}",
            f"duration_seconds: {result.duration_seconds:.3f}",
            f"exit_code: {result.exit_code}",
            f"cached: {str(result.cached).lower()}",
            f"command: {' '.join(result.command)}",
            STDOUT_MARKER,
            result.stdout.rstrip("\n"),
            STDERR_MARKER,
            result.stderr.rstrip("\n"),
            "",
        ]
    )
    log_path.write_text(content, encoding="utf-8")


def parse_execution_log(log_path: Path) -> dict[str, str | int | bool]:
    text = log_path.read_text(encoding="utf-8")
    stdout, stderr = "", ""
    header_part = text

    if STDOUT_MARKER in text and STDERR_MARKER in text:
        header_part, remainder = text.split(STDOUT_MARKER, maxsplit=1)
        stdout_part, stderr_part = remainder.split(STDERR_MARKER, maxsplit=1)
        stdout = stdout_part.strip("\n")
        stderr = stderr_part.strip("\n")

    metadata: dict[str, str | int | bool] = {"stdout": stdout, "stderr": stderr}
    for line in header_part.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", maxsplit=1)
        key = key.strip()
        value = value.strip()
        if key == "exit_code":
            metadata[key] = int(value)
        elif key == "cached":
            metadata[key] = value.lower() == "true"
        elif key == "duration_seconds":
            metadata[key] = float(value)
        else:
            metadata[key] = value

    return metadata


def cleanup_old_execution_logs(logs_dir: Path, retention_days: int = 10) -> None:
    threshold = datetime.now(UTC) - timedelta(days=retention_days)
    for log_path in logs_dir.glob("*.log"):
        modified = datetime.fromtimestamp(log_path.stat().st_mtime, tz=UTC)
        if modified < threshold:
            log_path.unlink(missing_ok=True)
