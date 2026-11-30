"""Shared standard-library helpers used by every Specwright skill script."""

import sys

# Skill folders are installed copies; never leave __pycache__ folders behind in them.
sys.dont_write_bytecode = True
