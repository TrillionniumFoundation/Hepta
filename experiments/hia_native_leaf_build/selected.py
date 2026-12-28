"""Run the original consumer methods with only the optional builder selection supplied."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import BUILDERS, need, read, pin, inputs, MANIFEST, PROFILES


def main(work):
    compiler, cold, options = inputs(work)
    evidence = work / 'selected-consumers'
    calls = []

    def select(build, role):
        def run(*args, **kwargs):
            manifest = build(*args, **kwargs, **options)
            selected = work / ('selected-' + PROFILES[role].module)
            need(manifest.read_bytes() == (selected / MANIFEST).read_bytes()
                 and (manifest.parent / 'build.json').read_bytes() == (selected / 'build.json').read_bytes(),
                 'unexpected fixture selection')
            calls.append(role)
            return manifest
        return run

    names = ['tests.test_hia_scalar_leaf_native', 'tests.test_hia_scalar_leaf_frame_native',
             'tests.test_hia_scalar_leaf_immediates_native', 'tests.test_hia_agent_native_scalar_leaf']
    with ExitStack() as stack:
        stack.enter_context(patch.dict(os.environ, {'HEPTA_HIA_SOURCE_BUILD_COLD_REPORT': str(cold),
                                                   'HEPTA_HIA_LEAF_V2_EVIDENCE': str(evidence)}))
        for i, builder in BUILDERS.items():
            stack.enter_context(patch.object(builder, 'build', select(builder.build, i)))
        suite = unittest.defaultTestLoader.loadTestsFromNames(names)
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        need(result.wasSuccessful() and result.testsRun == 39 and not result.skipped
             and not result.expectedFailures and not result.unexpectedSuccesses, 'incomplete runtime gates')
    need(calls.count(1) == 4 and calls.count(2) == 1, 'selection not exercised')
    objects = sorted(evidence.glob('*.o'))
    checked = list(evidence.glob('*-validation.json'))
    need(len(objects) == len(checked) and len(checked) > 0, 'validation inventory')
    for path in checked:
        report = read(path)
        need(report['ok'] and not report['checker']['producer_reemission_used']
             and [r['result'] for r in report['obligations']] == ['sat'] + ['unsat']*4, 'final byte validation')
    packaging = evidence / 'packaging'
    wheel, = (packaging / 'wheels').glob('*.whl')
    archive, = (packaging / 'sdist').glob('*.tar.gz')
    observed = read(packaging / 'consumer.log')
    need(observed == {'installed_modules_only': True, 'actual_calls': 1024, 'independent_final_byte_proof': True,
                      'same_object_bytes': True, 'live_bytes_stable': True}, 'installed consumer')
    print(json.dumps({'schema': 'hepta.hia.native-leaf-selected-tests.v1', 'status': 'PASS',
                      'selected_replays': result.testsRun, 'builder_versions': calls, 'consumer': observed,
                      'object_count': len(objects), 'validation_count': len(checked), 'sdist_sha256': pin(archive),
                      'wheel_sha256': pin(wheel), 'source_builder_manifest_sha256': options['source_builder_manifest_sha256'],
                      'production_activated': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
