from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class Settings:
    host: str
    port: int
    run_scripts_dir: Path
    run_descriptions_dir: Path
    run_logs_dir: Path
    server_logs_dir: Path
    log_level: str
    cooldown_seconds: int
    script_timeout_seconds: int
    streamable_http_path: str
    mount_path: str
    stateless_http: bool
    json_response: bool
    allowed_hosts: list[str]
    allowed_origins: list[str]
    disable_dns_rebinding_protection: bool
    server_name: str = "run-shell-mcp"


def load_settings() -> Settings:
    root_dir = Path(__file__).resolve().parents[2]
    log_level = os.getenv("LOG_LEVEL") or os.getenv("LOG_LEVLE") or "INFO"

    settings = Settings(
        host=os.getenv("MCP_LISTEN_ADDRESS", "0.0.0.0"),
        port=int(os.getenv("MCP_LISTEN_PORT", "39000")),
        run_scripts_dir=Path(os.getenv("RUN_SCRIPTS_DIR", root_dir / "run-scripts")).resolve(),
        run_descriptions_dir=Path(
            os.getenv("RUN_DESCRIPTIONS_DIR", root_dir / "run-descriptions")
        ).resolve(),
        run_logs_dir=Path(os.getenv("RUN_LOGS_DIR", root_dir / "run-logs")).resolve(),
        server_logs_dir=Path(os.getenv("SERVER_LOGS_DIR", root_dir / "logs")).resolve(),
        log_level=log_level.upper(),
        cooldown_seconds=int(os.getenv("SCRIPT_COOLDOWN_SECONDS", "30")),
        script_timeout_seconds=int(os.getenv("SCRIPT_TIMEOUT_SECONDS", "300")),
        streamable_http_path=os.getenv("MCP_STREAMABLE_HTTP_PATH", "/mcp"),
        mount_path=os.getenv("MCP_MOUNT_PATH", "/"),
        stateless_http=os.getenv("MCP_STATELESS_HTTP", "true").lower() == "true",
        json_response=os.getenv("MCP_JSON_RESPONSE", "true").lower() == "true",
        allowed_hosts=parse_allowed_hosts(os.getenv("MCP_ALLOWED_HOSTS", "*")),
        allowed_origins=parse_allowed_origins(os.getenv("MCP_ALLOWED_ORIGINS", "*")),
        disable_dns_rebinding_protection=os.getenv(
            "MCP_DISABLE_DNS_REBINDING_PROTECTION", "true"
        ).lower()
        == "true",
    )

    for directory in (
        settings.run_scripts_dir,
        settings.run_descriptions_dir,
        settings.run_logs_dir,
        settings.server_logs_dir,
    ):
        directory.mkdir(parents=True, exist_ok=True)

    return settings


def parse_allowed_hosts(value: str) -> list[str]:
    hosts = [item.strip() for item in value.split(",") if item.strip()]
    if not hosts:
        return ["*:*"]
    if hosts == ["*"]:
        return ["*:*"]

    normalized: list[str] = []
    for host in hosts:
        normalized.append(host if ":" in host else f"{host}:*")
    return normalized


def parse_allowed_origins(value: str) -> list[str]:
    origins = [item.strip() for item in value.split(",") if item.strip()]
    if not origins:
        return ["http://*:*", "https://*:*"]
    if origins == ["*"]:
        return ["http://*:*", "https://*:*"]
    return origins
