"""Execute every original CLI SourceHistory test at the explicit current input."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools.hia_cli_discovery_platform_scope import registered_source_tests, SOURCE_MODULE
from tools.run_hia_unittest_gate import load_declared_suite, run_suite


def main():
    if sys.argv[1:]:
        raise ValueError('the complete original CLI source gate has no subset selector')
    with registered_source_tests():
        suite, planned = load_declared_suite((SOURCE_MODULE,))
        if (len(planned) != 73 or len(planned) != len(set(planned))
                or any(not name.startswith(SOURCE_MODULE + '.') for name in planned)):
            raise ValueError('the complete original CLI source test inventory differs')
        return 0 if run_suite(suite) else 1


if __name__ == '__main__':
    raise SystemExit(main())
