from __future__ import annotations

import importlib
import sys
import tempfile
import types
import unittest
from pathlib import Path
from types import SimpleNamespace

from run_shell_mcp.config import Settings
from run_shell_mcp.models import ScriptSpec


class FakeFastMCP:
    def __init__(self, name: str) -> None:
        self.name = name
        self.tools: list[dict[str, object]] = []
        self.run_calls: list[dict[str, object]] = []
        self.settings = SimpleNamespace(
            host=None,
            port=None,
            mount_path=None,
            streamable_http_path=None,
            stateless_http=None,
            json_response=None,
            transport_security=SimpleNamespace(
                enable_dns_rebinding_protection=True,
                allowed_hosts=None,
                allowed_origins=None,
            ),
        )

    def tool(self, *, name: str, description: str):
        def decorator(func):
            self.tools.append({"name": name, "description": description, "func": func})
            return func

        return decorator

    def run(self, **kwargs):
        self.run_calls.append(kwargs)


def install_fake_mcp() -> None:
    fastmcp_module = types.ModuleType("mcp.server.fastmcp")
    fastmcp_module.FastMCP = FakeFastMCP

    server_module = types.ModuleType("mcp.server")
    server_module.fastmcp = fastmcp_module

    mcp_module = types.ModuleType("mcp")
    mcp_module.server = server_module

    sys.modules["mcp"] = mcp_module
    sys.modules["mcp.server"] = server_module
    sys.modules["mcp.server.fastmcp"] = fastmcp_module


class ServerTests(unittest.TestCase):
    def test_create_app_registers_script_tools_and_listing_tool(self) -> None:
        install_fake_mcp()
        sys.modules.pop("run_shell_mcp.server", None)
        server = importlib.import_module("run_shell_mcp.server")

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            scripts_dir = root / "run-scripts"
            descriptions_dir = root / "run-descriptions"
            run_logs_dir = root / "run-logs"
            server_logs_dir = root / "logs"
            scripts_dir.mkdir()
            descriptions_dir.mkdir()
            run_logs_dir.mkdir()
            server_logs_dir.mkdir()

            (scripts_dir / "hello-world.sh").write_text("#!/usr/bin/env bash\n", encoding="utf-8")
            (descriptions_dir / "hello-world.txt").write_text(
                "Print a greeting.\nArgs: message",
                encoding="utf-8",
            )

            settings = Settings(
                host="127.0.0.1",
                port=39000,
                run_scripts_dir=scripts_dir,
                run_descriptions_dir=descriptions_dir,
                run_logs_dir=run_logs_dir,
                server_logs_dir=server_logs_dir,
                log_level="INFO",
                cooldown_seconds=30,
                script_timeout_seconds=5,
                streamable_http_path="/mcp",
                mount_path="/",
                stateless_http=True,
                json_response=True,
                allowed_hosts=["*:*"],
                allowed_origins=["http://*:*", "https://*:*"],
                disable_dns_rebinding_protection=True,
            )

            app = server.create_app(settings)
            tool_names = [tool["name"] for tool in app.tools]

            self.assertIn("run_hello_world", tool_names)
            self.assertIn("list_registered_scripts", tool_names)
            self.assertEqual(app.settings.host, "127.0.0.1")
            self.assertEqual(app.settings.port, 39000)
            self.assertEqual(app.settings.streamable_http_path, "/mcp")
            self.assertEqual(app.settings.mount_path, "/")
            self.assertTrue(app.settings.stateless_http)
            self.assertTrue(app.settings.json_response)
            self.assertEqual(app.settings.transport_security.allowed_hosts, ["*:*"])
            self.assertEqual(
                app.settings.transport_security.allowed_origins,
                ["http://*:*", "https://*:*"],
            )
            self.assertFalse(app.settings.transport_security.enable_dns_rebinding_protection)

    def test_make_tool_handler_delegates_to_execute_script(self) -> None:
        install_fake_mcp()
        sys.modules.pop("run_shell_mcp.server", None)
        server = importlib.import_module("run_shell_mcp.server")

        spec = ScriptSpec(
            name="hello",
            tool_name="run_hello",
            script_path=Path("/tmp/hello.sh"),
            description_path=Path("/tmp/hello.txt"),
            description_text="Say hello.",
            args_line="message",
        )
        settings = Settings(
            host="127.0.0.1",
            port=39000,
            run_scripts_dir=Path("/tmp/scripts"),
            run_descriptions_dir=Path("/tmp/descriptions"),
            run_logs_dir=Path("/tmp/logs"),
            server_logs_dir=Path("/tmp/server-logs"),
            log_level="INFO",
            cooldown_seconds=30,
            script_timeout_seconds=5,
            streamable_http_path="/mcp",
            mount_path="/",
            stateless_http=True,
            json_response=True,
            allowed_hosts=["*:*"],
            allowed_origins=["http://*:*", "https://*:*"],
            disable_dns_rebinding_protection=True,
        )

        calls: list[tuple[ScriptSpec, str, Settings]] = []

        def fake_execute_script(*, spec: ScriptSpec, raw_args: str, settings: Settings):
            calls.append((spec, raw_args, settings))
            return {"ok": True}

        server.execute_script = fake_execute_script
        handler = server.make_tool_handler(spec, settings)

        result = handler('hello "world"')

        self.assertEqual(result, {"ok": True})
        self.assertEqual(calls, [(spec, 'hello "world"', settings)])
        self.assertEqual(handler.__name__, "tool_run_hello")


if __name__ == "__main__":
    unittest.main()
