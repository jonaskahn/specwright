"""Load workshop/tools/draw_shells.py once for the drawing tests."""

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

if "draw_shells" in sys.modules:
    SHELLS = sys.modules["draw_shells"]
else:
    _spec = importlib.util.spec_from_file_location(
        "draw_shells", ROOT / "workshop/tools/draw_shells.py"
    )
    SHELLS = importlib.util.module_from_spec(_spec)
    sys.modules["draw_shells"] = SHELLS
    _spec.loader.exec_module(SHELLS)

SCRIPTS = SHELLS.SCRIPTS
