from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from run_shell_mcp.catalog import build_tool_name, discover_scripts, extract_args_line


class CatalogTests(unittest.TestCase):
    def test_extract_args_line_returns_trimmed_value(self) -> None:
        description = "Print something.\nArgs:   message text   \n"
        self.assertEqual(extract_args_line(description), "message text")

    def test_build_tool_name_normalizes_script_name(self) -> None:
        self.assertEqual(build_tool_name("Hello World.sh"), "run_hello_world_sh")

    def test_discover_scripts_reads_description_and_args(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            scripts_dir = root / "run-scripts"
            descriptions_dir = root / "run-descriptions"
            scripts_dir.mkdir()
            descriptions_dir.mkdir()

            script_path = scripts_dir / "hello-world.sh"
            script_path.write_text("#!/usr/bin/env bash\n", encoding="utf-8")
            (descriptions_dir / "hello-world.txt").write_text(
                "Print host information.\nArgs: message",
                encoding="utf-8",
            )

            specs = discover_scripts(scripts_dir, descriptions_dir)

            self.assertEqual(len(specs), 1)
            self.assertEqual(specs[0].name, "hello-world")
            self.assertEqual(specs[0].tool_name, "run_hello_world")
            self.assertEqual(specs[0].args_line, "message")

    def test_discover_scripts_requires_matching_description(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            scripts_dir = root / "run-scripts"
            descriptions_dir = root / "run-descriptions"
            scripts_dir.mkdir()
            descriptions_dir.mkdir()
            (scripts_dir / "hello.sh").write_text("#!/usr/bin/env bash\n", encoding="utf-8")

            with self.assertRaises(FileNotFoundError):
                discover_scripts(scripts_dir, descriptions_dir)


if __name__ == "__main__":
    unittest.main()
