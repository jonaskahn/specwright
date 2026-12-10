"""Make the canonical shared library importable when tests run from the repository root.

Every test runs as one pinned person (kitlib/identity.py): the machine's own git identity and
~/.specwright never leak into a result. Identity tests clear these themselves.
"""

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SPECWRIGHT_USER", "tester")
os.environ.setdefault("SPECWRIGHT_USER_NAME", "Test Person")
os.environ.setdefault("SPECWRIGHT_HOME", tempfile.mkdtemp(prefix="specwright-home-"))

SHARED = Path(__file__).resolve().parents[2] / "skills" / "_shared" / "scripts"
if str(SHARED) not in sys.path:
    sys.path.insert(0, str(SHARED))
