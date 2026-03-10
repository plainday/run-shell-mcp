from __future__ import annotations

import re
from pathlib import Path

from .models import ScriptSpec

ARGS_PREFIX = "Args:"


def discover_scripts(scripts_dir: Path, descriptions_dir: Path) -> list[ScriptSpec]:
    specs: list[ScriptSpec] = []

    for script_path in sorted(scripts_dir.glob("*.sh")):
        description_path = descriptions_dir / f"{script_path.stem}.txt"
        if not description_path.exists():
            raise FileNotFoundError(
                f"Description file is missing for script '{script_path.name}': {description_path}"
            )

        description_text = description_path.read_text(encoding="utf-8").strip()
        args_line = extract_args_line(description_text)
        specs.append(
            ScriptSpec(
                name=script_path.stem,
                tool_name=build_tool_name(script_path.stem),
                script_path=script_path,
                description_path=description_path,
                description_text=description_text,
                args_line=args_line,
            )
        )

    return specs


def extract_args_line(description_text: str) -> str | None:
    for raw_line in description_text.splitlines():
        line = raw_line.strip()
        if line.startswith(ARGS_PREFIX):
            value = line[len(ARGS_PREFIX) :].strip()
            return value or None
    return None


def build_tool_name(script_name: str) -> str:
    normalized = re.sub(r"[^a-zA-Z0-9]+", "_", script_name).strip("_").lower()
    return f"run_{normalized}"
