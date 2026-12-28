"""Replay the unchanged Agent stdio suite with paired HIA selection and original fixtures."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import builder, inputs, need, pin, PROFILES
from tests import test_hia_agent_stdio as agent


def main(work):
    compiler, cold, options = inputs(work)
    calls = []

    def selected(output, supplied, report, **kwargs):
        result = builder.build(output, supplied, report, **kwargs, **options)
        mode = kwargs.get('output_profile', 'flat')
        approved = work / ('selected-' + mode)
        need(report == cold and compiler == supplied and result.read_bytes() == (approved / 'hia-native').read_bytes()
             and (output / 'build.json').read_bytes() == (approved / 'build.json').read_bytes(),
             'different native Agent product')
        calls.append(mode)
        return result

    with ExitStack() as stack:
        stack.enter_context(patch.dict(os.environ, {'HEPTA_HIA_AGENT_STDIO_COLD_REPORT': str(cold)}))
        stack.enter_context(patch.object(agent, 'build', selected))
        suite = unittest.defaultTestLoader.loadTestsFromModule(agent)
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        need(result.wasSuccessful() and result.testsRun == 19 and not result.skipped
             and not result.expectedFailures and not result.unexpectedSuccesses, 'incomplete replay')
    need(calls == list(PROFILES), 'not all profiles selected')
    print(json.dumps({'schema': 'hepta.hia.native-agent-stdio-replay.v1', 'status': 'PASS',
                      'cold_report_sha256': pin(cold), 'tests': result.testsRun, 'selected_profiles': calls,
                      'production_activated': False}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
