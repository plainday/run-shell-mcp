from __future__ import annotations

import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

from run_shell_mcp.rate_limit import CooldownState, decide_cooldown, load_state, save_state


class RateLimitTests(unittest.TestCase):
    def test_save_and_load_state_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            logs_dir = Path(temp_dir)
            log_path = logs_dir / "hello_20260309_120000.log"
            log_path.write_text("", encoding="utf-8")

            state = CooldownState(
                last_run_at=datetime(2026, 3, 9, 12, 0, tzinfo=UTC),
                cooldown_seconds=30,
                last_log_path=log_path,
                last_exit_code=7,
            )
            save_state(logs_dir, "hello", state)
            loaded = load_state(logs_dir, "hello", 30)

            self.assertEqual(loaded.last_run_at, state.last_run_at)
            self.assertEqual(loaded.cooldown_seconds, 30)
            self.assertEqual(loaded.last_log_path, log_path.resolve())
            self.assertEqual(loaded.last_exit_code, 7)

    def test_decide_cooldown_returns_cached_result_inside_window(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            logs_dir = Path(temp_dir)
            log_path = logs_dir / "hello_20260309_120000.log"
            log_path.write_text("cached log", encoding="utf-8")

            last_run_at = datetime.now(UTC) - timedelta(seconds=5)
            save_state(
                logs_dir,
                "hello",
                CooldownState(
                    last_run_at=last_run_at,
                    cooldown_seconds=30,
                    last_log_path=log_path,
                    last_exit_code=0,
                ),
            )

            decision = decide_cooldown(logs_dir, "hello", 30, now=datetime.now(UTC))

            self.assertTrue(decision.use_cached_result)
            self.assertEqual(decision.state.last_log_path, log_path.resolve())
            self.assertEqual(decision.reason, "Cooldown active. Returning the last execution result.")


if __name__ == "__main__":
    unittest.main()
