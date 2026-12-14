"""Explicit source-export launcher for the compile-only original-f0 Agent worker.

This entry is not an installed-package alias. The worker still requires the
exact source root, fixed compiler profile and four complete administrator owner
selections. No caller envelope may choose those values.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_worker import main

if __name__ == "__main__":
    raise SystemExit(main())
