"""Compatibility command for the installed source-location author API."""
from pathlib import Path
import sys
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hepta.hia_source_locations import format_compact, locate_assembly, main
if __name__ == "__main__":
    raise SystemExit(main())
