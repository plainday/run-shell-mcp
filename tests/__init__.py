from __future__ import annotations

import json
import sys
import types
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

try:
    import yaml  # noqa: F401
except ModuleNotFoundError:
    yaml_module = types.ModuleType("yaml")
    yaml_module.safe_dump = lambda payload, sort_keys=False: json.dumps(payload)
    yaml_module.safe_load = lambda text: json.loads(text) if text.strip() else {}
    sys.modules["yaml"] = yaml_module
