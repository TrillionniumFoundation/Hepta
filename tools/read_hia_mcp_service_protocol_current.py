"""Independently read every original protocol capture under the BOM observer successor."""
from pathlib import Path
from tools.hia_mcp_service_protocol_observer_history import load_current
from tools.qualify_hia_mcp_service_protocol_current import OBSERVER_PROFILE as EXECUTION_PROFILE

_ENGINE = load_current("reader", Path(__file__), expected_execution=EXECUTION_PROFILE)
OBSERVER_PROFILE = _ENGINE.OBSERVER_PROFILE

def main():
    return _ENGINE.main()

if __name__ == "__main__":
    raise SystemExit(main())
