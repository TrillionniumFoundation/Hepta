"""Compatibility command for the installed C declaration author API."""
from pathlib import Path
import sys
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hepta.hia_c_header import (describe_abi, describe_object_abi, generate_header,
                                generate_object_header, main)
if __name__ == "__main__":
    raise SystemExit(main())
