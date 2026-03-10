from __future__ import annotations

import logging
from typing import Any, Callable

from mcp.server.fastmcp import FastMCP

from .catalog import discover_scripts
from .config import Settings, load_settings
from .executor import execute_script
from .logging_utils import build_server_log_path
from .models import ScriptSpec


def create_app(settings: Settings | None = None) -> FastMCP:
    settings = settings or load_settings()
    configure_logging(settings)

    app = FastMCP(settings.server_name)
    apply_network_settings(app, settings)
    specs = discover_scripts(settings.run_scripts_dir, settings.run_descriptions_dir)

    for spec in specs:
        app.tool(
            name=spec.tool_name,
            description=tool_description(spec),
        )(make_tool_handler(spec, settings))

    @app.tool(name="list_registered_scripts", description="List currently registered shell script tools.")
    def list_registered_scripts() -> list[dict[str, Any]]:
        return [
            {
                "script_name": spec.name,
                "tool_name": spec.tool_name,
                "script_path": str(spec.script_path),
                "description_path": str(spec.description_path),
                "args": spec.args_line,
            }
            for spec in specs
        ]

    return app


def main() -> None:
    settings = load_settings()
    app = create_app(settings)
    app.run(transport="streamable-http", mount_path=settings.mount_path)


def make_tool_handler(spec: ScriptSpec, settings: Settings) -> Callable[[str], dict[str, object]]:
    def run_script(args: str = "") -> dict[str, object]:
        return execute_script(spec=spec, raw_args=args, settings=settings)

    run_script.__name__ = f"tool_{spec.tool_name}"
    run_script.__doc__ = tool_description(spec)
    return run_script


def tool_description(spec: ScriptSpec) -> str:
    details = [spec.description_text.strip()]
    if spec.args_line:
        details.append(
            "Input format: pass a single raw string and the server will tokenize it with shlex.split()."
        )
    else:
        details.append("Input format: leave the argument empty.")
    return "\n\n".join(details)


def apply_network_settings(app: FastMCP, settings: Settings) -> None:
    server_settings = getattr(app, "settings", None)
    if server_settings is None:
        return

    for name, value in (
        ("host", settings.host),
        ("port", settings.port),
        ("mount_path", settings.mount_path),
        ("streamable_http_path", settings.streamable_http_path),
        ("stateless_http", settings.stateless_http),
        ("json_response", settings.json_response),
    ):
        if hasattr(server_settings, name):
            setattr(server_settings, name, value)

    transport_security = getattr(server_settings, "transport_security", None)
    if transport_security is not None:
        if hasattr(transport_security, "allowed_hosts"):
            transport_security.allowed_hosts = settings.allowed_hosts
        if hasattr(transport_security, "allowed_origins"):
            transport_security.allowed_origins = settings.allowed_origins
        if hasattr(transport_security, "enable_dns_rebinding_protection"):
            transport_security.enable_dns_rebinding_protection = (
                not settings.disable_dns_rebinding_protection
            )


def configure_logging(settings: Settings) -> None:
    log_path = build_server_log_path(settings.server_logs_dir, settings.log_level)
    root_logger = logging.getLogger()
    if root_logger.handlers:
        return

    root_logger.setLevel(settings.log_level)
    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s [%(name)s] %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S%z",
    )

    file_handler = logging.FileHandler(filename=str(log_path), encoding="utf-8")
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    root_logger.addHandler(stream_handler)

