"""Run the complete three original composite owner suites against fresh native builds."""
from contextlib import ExitStack
from importlib import import_module
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import Observe, OWNERS, inputs, need, pin, read
from tools import build_hia_json_preflight as kernels
from tools.run_hia_unittest_gate import complete_result


def main(work):
    compiler, cold, options = inputs(work)
    compile_kernel = kernels.build
    observer = Observe()
    ids, candidates, groups = [], [], {}
    tests = [import_module('tests.test_hia_composite_' + group + '_native') for group in OWNERS]

    def use_group(group, module):
        original = module.build

        def selected_group(*args, **kwargs):
            if len(args) < 3 or args[2] != cold:
                return original(*args, **kwargs)
            with ExitStack() as stack:
                observer.block(stack, module)
                path = original(*args, **kwargs, **options)
            need(pin(path) == OWNERS[group] and group not in groups, 'unexpected composite selection')
            groups[group] = pin(path)
            return path

        return selected_group

    def candidate(*args, **kwargs):
        if len(args) < 3 or args[2] != cold or 'source_builder_manifest' in kwargs:
            return compile_kernel(*args, **kwargs)
        with ExitStack() as stack:
            observer.block(stack, kernels)
            result = compile_kernel(*args, **kwargs, **options)
        meta = read(result.parent / 'build.json')
        need(meta['python_compile_or_manifest_fallback'] is False
             and meta['source_builder_manifest_sha256'] == options['source_builder_manifest_sha256'],
             'candidate fallback')
        candidates.append({'role': kwargs['candidate'], 'manifest_sha256': pin(result)})
        return result

    class Result(unittest.TextTestResult):
        def startTest(self, test):
            ids.append(test.id())
            super().startTest(test)

    paths = {'HEPTA_HIA_COMPOSITE_FUNCTIONS_COLD_REPORT': str(cold),
             'HEPTA_HIA_COMPOSITE_FIXTURE_EVIDENCE': str(work / 'owner-native'),
             'HEPTA_HIA_CONSTRUCTOR_EVIDENCE': str(work / 'constructor-execution'),
             'HEPTA_HIA_OUTER_EVIDENCE': str(work / 'outer-execution')}
    with ExitStack() as stack:
        stack.enter_context(patch.dict(os.environ, paths))
        for group in OWNERS:
            module = import_module('tools.build_hia_composite_' + group)
            stack.enter_context(patch.object(module, 'build', use_group(group, module)))
        stack.enter_context(patch.object(kernels, 'build', candidate))
        suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(m) for m in tests)
        total = suite.countTestCases()
        result = unittest.TextTestRunner(verbosity=2, resultclass=Result).run(suite)
    need(complete_result(result, total) and len(set(ids)) == total
         and groups == OWNERS and len(candidates) == 2 and len(observer.starts) == 103 + 9*2,
         ('owner test and image coverage', len(groups), len(candidates), len(observer.starts)))
    print(json.dumps({'schema': 'hepta.hia.native-composite-consumers.v1', 'status': 'PASS',
                      'tests': sorted(ids), 'test_count': total, 'selected_groups': groups,
                      'other_images': candidates, 'observed_native_children': len(observer.starts),
                      'production_activated': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
