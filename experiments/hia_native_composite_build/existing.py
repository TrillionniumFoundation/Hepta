"""Run unmodified record and wheel gates with explicit selected native builder arguments."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from importlib import import_module
from experiments.hia_native_workspace_build.audit import block, builder
from audit import Observe, OWNERS, inputs, need, pin, read
from tools import build_hia_json_preflight as kernels
from tools.run_hia_unittest_gate import complete_result
from tests import test_hia_scalar_record_pipeline_source as records
from tests import test_hia_typed_workspace_installed_pipeline as typed


def main(work):
    compiler, cold, options = inputs(work)
    build, compile_kernel = builder.build, kernels.build
    observer = Observe()
    ids, candidates, selected, groups = [], [], [], {}

    def use_group(group, module):
        original = module.build

        def selected_group(*args, **kwargs):
            if args[2] != cold:
                return original(*args, **kwargs)
            with ExitStack() as stack:
                observer.block(stack, module)
                path = original(*args, **kwargs, **options)
            need(pin(path) == OWNERS[group] and group not in groups, 'unexpected composite selection')
            groups[group] = pin(path)
            return path

        return selected_group

    def pipeline(*args, **kwargs):
        if args[2] != cold:
            return build(*args, **kwargs)
        with ExitStack() as stack:
            block(observer, stack)
            result = build(*args, **kwargs, **options)
        need(result.read_bytes() == (work / 'selected/hia-workspace-compile').read_bytes()
             and (result.parent / 'build.json').read_bytes() == (work / 'selected/build.json').read_bytes(),
             'workspace API output')
        selected.append(pin(result))
        return result

    def candidate(*args, **kwargs):
        if args[2] != cold or 'source_builder_manifest' in kwargs:
            return compile_kernel(*args, **kwargs)
        with ExitStack() as stack:
            block(observer, stack)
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

    paths = {'HEPTA_HIA_SCALAR_RECORD_PIPELINE_COLD_REPORT': str(cold),
             'HEPTA_HIA_SCALAR_RECORD_PIPELINE_EVIDENCE': str(work / 'scalar-public'),
             'HEPTA_HIA_COMPOSITE_FUNCTIONS_COLD_REPORT': str(cold),
             'HEPTA_HIA_COMPOSITE_FIXTURE_EVIDENCE': str(work / 'scalar-public/native-owner-builds'),
             'HEPTA_HIA_TYPED_WORKSPACE_INSTALLED_COLD_REPORT': str(cold),
             'HEPTA_HIA_TYPED_WORKSPACE_INSTALLED_FIXTURE_EVIDENCE': str(work / 'installed-public')}
    with ExitStack() as stack:
        stack.enter_context(patch.dict(os.environ, paths))
        for group in OWNERS:
            module = import_module('tools.build_hia_composite_' + group)
            stack.enter_context(patch.object(module, 'build', use_group(group, module)))
        stack.enter_context(patch.object(builder, 'build', pipeline))
        stack.enter_context(patch.object(kernels, 'build', candidate))
        suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(m) for m in (records, typed))
        total = suite.countTestCases()
        result = unittest.TextTestRunner(verbosity=2, resultclass=Result).run(suite)
    need(complete_result(result, total) and len(set(ids)) == total
         and len(selected) == 1 and groups == OWNERS and len(candidates) == 5 and len(observer.starts) == 53 + 103 + 9*5,
         ('test and native image coverage', len(selected), len(candidates), len(observer.starts)))
    native = read(work / 'scalar-public/native-result.json')
    package = read(work / 'installed-public/real-installed-package/processes.json')
    print(json.dumps({'schema': 'hepta.hia.native-composite-existing-gates.v1', 'status': 'PASS',
                      'tests': sorted(ids), 'test_count': total, 'selected_workspace_builds': len(selected),
                      'groups': groups, 'selected_images': candidates, 'observed_native_children': len(observer.starts),
                      'scalar_status': native['status'], 'product_sha256': selected[0],
                      'packaging_exit_codes': [item['returncode'] for item in package],
                      'wheel_used_original_three_owners': True, 'production_activated': False},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
