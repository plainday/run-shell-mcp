from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import yaml


@dataclass(slots=True)
class CooldownState:
    last_run_at: datetime | None
    cooldown_seconds: int
    last_log_path: Path | None
    last_exit_code: int | None


@dataclass(slots=True)
class CooldownDecision:
    use_cached_result: bool
    state: CooldownState
    reason: str | None = None


def state_file_path(logs_dir: Path, script_name: str) -> Path:
    return logs_dir / f"{script_name}.state.yml"


def load_state(logs_dir: Path, script_name: str, cooldown_seconds: int) -> CooldownState:
    path = state_file_path(logs_dir, script_name)
    if not path.exists():
        return CooldownState(
            last_run_at=None,
            cooldown_seconds=cooldown_seconds,
            last_log_path=None,
            last_exit_code=None,
        )

    payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    last_run_at = payload.get("last_run_at")
    return CooldownState(
        last_run_at=datetime.fromisoformat(last_run_at) if last_run_at else None,
        cooldown_seconds=int(payload.get("cooldown_seconds", cooldown_seconds)),
        last_log_path=Path(payload["last_log_path"]).resolve()
        if payload.get("last_log_path")
        else None,
        last_exit_code=payload.get("last_exit_code"),
    )


def save_state(logs_dir: Path, script_name: str, state: CooldownState) -> None:
    payload = {
        "last_run_at": state.last_run_at.isoformat() if state.last_run_at else None,
        "cooldown_seconds": state.cooldown_seconds,
        "last_log_path": str(state.last_log_path) if state.last_log_path else None,
        "last_exit_code": state.last_exit_code,
    }
    state_file_path(logs_dir, script_name).write_text(
        yaml.safe_dump(payload, sort_keys=False),
        encoding="utf-8",
    )


def decide_cooldown(
    logs_dir: Path,
    script_name: str,
    cooldown_seconds: int,
    now: datetime | None = None,
) -> CooldownDecision:
    now = now or datetime.now(UTC)
    state = load_state(logs_dir, script_name, cooldown_seconds)
    if (
        state.last_run_at
        and state.last_log_path
        and state.last_log_path.exists()
        and now < state.last_run_at + timedelta(seconds=state.cooldown_seconds)
    ):
        return CooldownDecision(
            use_cached_result=True,
            state=state,
            reason="Cooldown active. Returning the last execution result.",
        )

    return CooldownDecision(use_cached_result=False, state=state)
