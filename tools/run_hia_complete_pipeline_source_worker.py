"""Fixed explicit-source complete-pipeline Agent worker entry.

Use only the administrator-configured source export with the ordinary worker's
six explicit pipeline fields. This launcher grants no native execution scope.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_worker import main

if __name__ == "__main__":
    raise SystemExit(main())
