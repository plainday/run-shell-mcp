from __future__ import annotations

import unittest
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from run_shell_mcp.logging_utils import (
    build_execution_log_path,
    build_server_log_path,
)


class LoggingUtilsTests(unittest.TestCase):
    def test_build_execution_log_path_uses_local_timezone_for_filename(self) -> None:
        with patch("run_shell_mcp.logging_utils.localize_for_filename") as mocked_localize:
            mocked_localize.return_value = datetime(
                2026, 3, 10, 9, 30, tzinfo=timezone(timedelta(hours=9))
            )
            path = build_execution_log_path(
                Path("/tmp"), "hello", datetime(2026, 3, 10, 0, 30, tzinfo=UTC)
            )

        self.assertEqual(path.name, "hello_20260310_093000.log")

    def test_build_server_log_path_uses_local_timezone_for_filename(self) -> None:
        with patch("run_shell_mcp.logging_utils.localize_for_filename") as mocked_localize:
            mocked_localize.return_value = datetime(
                2026, 3, 10, 9, 30, tzinfo=timezone(timedelta(hours=9))
            )
            path = build_server_log_path(
                Path("/tmp"), "info", datetime(2026, 3, 10, 0, 30, tzinfo=UTC)
            )

        self.assertEqual(path.name, "mcp_20260310_093000_INFO.log")


if __name__ == "__main__":
    unittest.main()
