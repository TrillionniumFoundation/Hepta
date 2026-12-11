#!/usr/bin/env python3
"""Source-tree compatibility entry for the installed HIA macro CLI."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Retain the original import boundary used by source-tree callers and tests.
from hepta.hia_agent_macro_cli import _read_input, main


if __name__ == "__main__":
    raise SystemExit(main())
