"""Run the historical kernel tests unchanged under explicit native selection."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import builder, inputs, need, pin, ORIGINAL
from tests import test_hia_controller_install_tools as tools


def main(work):
    options = inputs(work)
    calls, build = [], builder.build

    def selected(output):
        with redirect_stdout(io.StringIO()):
            report = build(output, **options)
        for file, row in ORIGINAL.items():
            need(pin(output / file) == row['sha256'], file)
        calls.append(len(report['native_build']['fresh_controller_abi_calls']))
        return report

    with patch.object(builder, 'build', selected):
        suite = unittest.defaultTestLoader.loadTestsFromModule(tools)
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        need(result.wasSuccessful() and result.testsRun == 11 and not result.skipped
             and not result.expectedFailures and not result.unexpectedSuccesses, 'incomplete replay')
    need(calls == [12], 'missing native build')
    print(json.dumps({'schema': 'hepta.hia.native-controller-tools-replay.v1', 'status': 'PASS',
                      'cold_report_sha256': pin(options['cold_report']), 'tests': result.testsRun,
                      'native_abi_calls': calls[0], 'production_activated': False}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
