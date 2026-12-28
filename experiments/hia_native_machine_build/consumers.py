"""Run the complete four original backend suites against fresh native builds."""
from contextlib import ExitStack
from importlib import import_module
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import Observe, ORIGINAL, OWNERS, inputs, need, pin, read
from tools.run_hia_unittest_gate import complete_result


def main(work):
    compiler, cold, options = inputs(work)
    observer = Observe()
    ids, builds, paths = [], [], {}
    tests = [import_module('tests.test_hia_' + group + '_native') for group in OWNERS]
    roles = [*OWNERS, 'machine_encoding']

    def choose(group, module):
        original = module.build

        def selected(*args, **kwargs):
            if len(args) < 3 or args[2] != cold:
                return original(*args, **kwargs)
            first = len(observer.starts)
            with ExitStack() as stack:
                observer.block(stack, module)
                path = original(*args, **kwargs, **options)
            expected = work / ('selected-' + group) / 'manifest.json'
            meta = read(path.parent / 'build.json')
            need(pin(path) == pin(expected) and meta['source_builder_manifest_sha256']
                 == options['source_builder_manifest_sha256'], 'product selection')
            if group in OWNERS:
                need(pin(path) == ORIGINAL[group]['manifest.json']['manifest_sha256']
                     and meta['python_compile_or_manifest_fallback'] is False, 'unexpected machine identity')
            else:
                need(meta['native_compile_receipt']['no_python_compile_fallback']
                     and not meta['runtime_manifest_receipt']['hosted_manifest_fallback'], 'encoder fallback')
            builds.append({'role': group, 'manifest_sha256': pin(path), 'native_children': len(observer.starts)-first})
            observer.runs.clear()
            return path

        return selected

    class Result(unittest.TextTestResult):
        def startTest(self, test):
            ids.append(test.id())
            super().startTest(test)

    for group in OWNERS:
        prefix = 'HEPTA_HIA_' + group.upper()
        paths[prefix + '_COLD_REPORT'] = str(cold)
        paths[prefix + '_FIXTURE_EVIDENCE'] = str(work / ('wheel-' + group))
    with ExitStack() as stack:
        stack.enter_context(patch.dict(os.environ, paths))
        for group in roles:
            module = import_module('tools.build_hia_' + group)
            stack.enter_context(patch.object(module, 'build', choose(group, module)))
        suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(m) for m in tests)
        total = suite.countTestCases()
        result = unittest.TextTestRunner(verbosity=2, resultclass=Result).run(suite)
    need(complete_result(result, total) and len(set(ids)) == total
         and sorted(row['role'] for row in builds) == sorted(roles + ['machine_state', 'machine_encoding'])
         and len(observer.starts) == 182, ('test and image coverage', total, builds, len(observer.starts)))
    wheels = {}
    for group in OWNERS:
        case = work / ('wheel-' + group) / 'installed-control'
        records = read(case / 'processes.json')
        wheel, = (case / 'wheels').glob('*.whl')
        codes = [row['returncode'] for row in records]
        need(codes == [0, 0, 0], 'incomplete wheel acceptance')
        wheels[group] = {'exit_codes': codes, 'wheel_sha256': pin(wheel),
                         'installed_execution_sha256': pin(case / 'installed-execution.stdout')}
    print(json.dumps({'schema': 'hepta.hia.native-machine-consumers.v1', 'status': 'PASS',
                      'tests': sorted(ids), 'test_count': total, 'selected_builds': builds,
                      'wheels': wheels, 'observed_native_children': len(observer.starts),
                      'production_activated': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
