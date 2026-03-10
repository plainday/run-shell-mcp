from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from run_shell_mcp.config import Settings
from run_shell_mcp.executor import execute_script, parse_raw_args
from run_shell_mcp.models import ScriptSpec


class ExecutorTests(unittest.TestCase):
    def test_parse_raw_args_handles_shell_quoting(self) -> None:
        self.assertEqual(parse_raw_args('hello "two words"'), ["hello", "two words"])

    def test_execute_script_runs_and_then_reuses_cached_result(self) -> None:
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

            script_path = scripts_dir / "echo.sh"
            script_path.write_text(
                "#!/usr/bin/env bash\n"
                "printf 'stdout:%s\\n' \"$1\"\n"
                "printf 'stderr:%s\\n' \"$1\" >&2\n",
                encoding="utf-8",
            )
            script_path.chmod(0o755)

            spec = ScriptSpec(
                name="echo",
                tool_name="run_echo",
                script_path=script_path,
                description_path=descriptions_dir / "echo.txt",
                description_text="Echo the first argument.",
                args_line="message",
            )
            settings = Settings(
                host="127.0.0.1",
                port=39000,
                run_scripts_dir=scripts_dir,
                run_descriptions_dir=descriptions_dir,
                run_logs_dir=run_logs_dir,
                server_logs_dir=server_logs_dir,
                log_level="INFO",
                cooldown_seconds=60,
                script_timeout_seconds=5,
                streamable_http_path="/mcp",
                mount_path="/",
                stateless_http=True,
                json_response=True,
                allowed_hosts=["*:*"],
                allowed_origins=["http://*:*", "https://*:*"],
                disable_dns_rebinding_protection=True,
            )

            first = execute_script(spec, '"hello world"', settings)
            second = execute_script(spec, '"ignored on cooldown"', settings)

            self.assertFalse(first["cached"])
            self.assertEqual(first["stdout"], "stdout:hello world\n")
            self.assertEqual(first["stderr"], "stderr:hello world\n")
            self.assertEqual(first["exit_code"], 0)
            self.assertTrue(Path(first["log_path"]).exists())

            self.assertTrue(second["cached"])
            self.assertEqual(second["stdout"], "stdout:hello world")
            self.assertEqual(second["stderr"], "stderr:hello world")
            self.assertEqual(second["cache_reason"], "Cooldown active. Returning the last execution result.")
            self.assertEqual(second["exit_code"], 0)


if __name__ == "__main__":
    unittest.main()
