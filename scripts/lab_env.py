"""Environment shared by the repository scripts."""
from __future__ import annotations

import os
from pathlib import Path
import sys
import tempfile


def best_python() -> str:
    return os.environ.get("T3LAB_PYTHON") or sys.executable


def environment() -> dict[str, str]:
    env = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    if os.name == "nt":
        # Tools that compare resolved paths need the long TEMP spelling.
        env["TEMP"] = env["TMP"] = str(Path(tempfile.gettempdir()).resolve())
    return env
