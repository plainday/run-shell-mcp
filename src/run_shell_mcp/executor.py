from __future__ import annotations

import shlex
import subprocess
from datetime import UTC, datetime
from time import perf_counter

from .config import Settings
from .logging_utils import (
    build_execution_log_path,
    cleanup_old_execution_logs,
    parse_execution_log,
    write_execution_log,
)
from .models import ExecutionResult, ScriptSpec
from .rate_limit import CooldownState, decide_cooldown, save_state


def execute_script(spec: ScriptSpec, raw_args: str, settings: Settings) -> dict[str, object]:
    cleanup_old_execution_logs(settings.run_logs_dir)

    cooldown = decide_cooldown(
        logs_dir=settings.run_logs_dir,
        script_name=spec.name,
        cooldown_seconds=settings.cooldown_seconds,
    )
    if cooldown.use_cached_result and cooldown.state.last_log_path:
        parsed = parse_execution_log(cooldown.state.last_log_path)
        return {
            "script_name": spec.name,
            "cached": True,
            "cache_reason": cooldown.reason,
            "stdout": parsed.get("stdout", ""),
            "stderr": parsed.get("stderr", ""),
            "exit_code": parsed.get("exit_code"),
            "started_at": parsed.get("started_at"),
            "finished_at": parsed.get("finished_at"),
            "duration_seconds": parsed.get("duration_seconds"),
            "log_path": str(cooldown.state.last_log_path),
        }

    return _run_and_log(spec=spec, raw_args=raw_args, settings=settings)


def _run_and_log(spec: ScriptSpec, raw_args: str, settings: Settings) -> dict[str, object]:
    started = datetime.now(UTC)
    started_monotonic = perf_counter()
    command = ["bash", str(spec.script_path), *parse_raw_args(raw_args)]

    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            cwd=spec.script_path.parent,
            text=True,
            timeout=settings.script_timeout_seconds,
            check=False,
        )
        stdout = completed.stdout
        stderr = completed.stderr
        exit_code = completed.returncode
    except subprocess.TimeoutExpired as error:
        stdout = error.stdout or ""
        stderr = (error.stderr or "") + f"\nTimed out after {settings.script_timeout_seconds} seconds."
        exit_code = 124

    finished = datetime.now(UTC)
    duration_seconds = perf_counter() - started_monotonic
    log_path = build_execution_log_path(settings.run_logs_dir, spec.name, started)
    result = ExecutionResult(
        script_name=spec.name,
        command=command,
        stdout=stdout,
        stderr=stderr.lstrip("\n"),
        exit_code=exit_code,
        started_at=started.isoformat(),
        finished_at=finished.isoformat(),
        duration_seconds=duration_seconds,
        log_path=str(log_path),
    )
    write_execution_log(log_path, result)
    save_state(
        settings.run_logs_dir,
        spec.name,
        CooldownState(
            last_run_at=finished,
            cooldown_seconds=settings.cooldown_seconds,
            last_log_path=log_path,
            last_exit_code=exit_code,
        ),
    )

    return {
        "script_name": result.script_name,
        "cached": result.cached,
        "stdout": result.stdout,
        "stderr": result.stderr,
        "exit_code": result.exit_code,
        "started_at": result.started_at,
        "finished_at": result.finished_at,
        "duration_seconds": round(result.duration_seconds, 3),
        "log_path": result.log_path,
    }


def parse_raw_args(raw_args: str) -> list[str]:
    if not raw_args.strip():
        return []
    return shlex.split(raw_args, posix=True)
