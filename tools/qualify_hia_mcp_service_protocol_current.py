"""Run the full fixed-reference protocol gate with the explicit BOM observer successor."""
from pathlib import Path
from tools.hia_mcp_service_protocol_observer_history import load_current

_ENGINE = load_current("qualifier", Path(__file__))
OBSERVER_PROFILE = _ENGINE.OBSERVER_PROFILE
CASES_SHA256 = _ENGINE.CASES_SHA256
FIXTURES = _ENGINE.FIXTURES
PROFILES_SHA256 = _ENGINE.PROFILES_SHA256
REFERENCE_SHA256 = _ENGINE.REFERENCE_SHA256
compare_case = _ENGINE.compare_case
control_cases = _ENGINE.control_cases
framing_cases = _ENGINE.framing_cases
messages_equal = _ENGINE.messages_equal
correlated_messages_equal = _ENGINE.correlated_messages_equal

def main():
    return _ENGINE.main()

if __name__ == "__main__":
    raise SystemExit(main())
