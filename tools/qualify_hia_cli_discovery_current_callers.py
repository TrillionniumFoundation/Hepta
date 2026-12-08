"""Current AArch64 discovery inputs through both original ordinary CLI routes."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools.qualify_hia_cli_discovery_current import main

_EXECUTED_SOURCE = Path(__file__).read_bytes()

if __name__ == '__main__':
    raise SystemExit(main(callers=True, caller_source=_EXECUTED_SOURCE))
