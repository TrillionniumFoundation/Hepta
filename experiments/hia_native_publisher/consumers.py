"""Run the unchanged native publisher consumers with explicit builder selection."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from tools import build_hia_artifact_publication as subject
from tools.run_hia_unittest_gate import complete_result

SUITES = {
    'publisher': ('tests.test_artifact_publication', 'tests.test_hia_artifact_publication_native',
                  'tests.test_hia_artifact_publication_route', 'tests.test_hia_agent_artifact_store_native'),
    'worker': ('tests.test_hia_worker_artifact_bundle',),
    'wheel': ('tests.test_hia_agent_installed_resources',),
    'selfhost': ('tests.test_hia_program_selfhost.SelfhostBuildNativeTests.'
                 'test_actual_native_publication_uses_captured_parent_and_rolls_back_own_link',),
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def main(work, group):
    cold = work / 'cold1.json'
    for key in ('ARTIFACT_PUBLICATION', 'WORKER_ARTIFACT', 'SOURCE_BUILD'):
        os.environ['HEPTA_HIA_' + key + '_COLD_REPORT'] = str(cold)
    record = work / 'builder/build.json'
    pin = digest(record)
    real = subject.build
    products = []
    tests = []

    def selected(*args, **kwargs):
        with patch.object(subject, 'compile_stage', side_effect=AssertionError('host fallback')), \
                patch.object(subject, 'invoke', side_effect=AssertionError('host pack fallback')):
            product = real(*args, **kwargs, source_builder_manifest=record,
                           source_builder_manifest_sha256=pin)
        proof = json.loads((product.parent / 'build.json').read_bytes())
        if (proof['cold_report_sha256'] != digest(cold) or proof['source_builder_manifest_sha256'] != pin
                or proof['host_pack_child_retained'] is not False
                or proof['python_compiler_children_started'] != 0
                or digest(product) != digest(work / 'ordinary/hia-artifact')):
            raise ValueError('unselected publisher fixture')
        products.append(digest(product))
        return product

    class Result(unittest.TextTestResult):
        def startTest(self, test):
            tests.append(test.id())
            super().startTest(test)

    with patch.object(subject, 'build', selected):
        suite = unittest.defaultTestLoader.loadTestsFromNames(SUITES[group])
        expected = suite.countTestCases()
        result = unittest.TextTestRunner(verbosity=2, resultclass=Result).run(suite)
    if (not complete_result(result, expected) or not products or len(set(tests)) != expected
            or not expected or digest(record) != pin):
        raise ValueError('strict test or builder selection accounting failed')
    print(json.dumps({'status': 'PASS', 'group': group, 'tests': sorted(tests),
                      'selected_builds': len(products), 'executable_sha256': products[0]},
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True), sys.argv[2])
