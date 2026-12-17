"""Pure Python controls for the selected module producer's import boundary.

No HIA worker, native compiler, generated object, solver or foreign package code
is invoked. Each scenario imports the actual producer in a fresh interpreter;
foreign initializers would write a private sentinel if mistakenly executed.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
CASES = ('clean', 'preselected_local_namespaces', 'foreign_experiments_package',
         'foreign_tools_package', 'extra_experiments_namespace', 'cached_foreign_root',
         'cached_foreign_child', 'cached_foreign_leaf', 'cached_wrong_spec_origin',
         'cached_wrong_path', 'cached_non_module', 'changed_namespace_after_selection')


def child(case, directory):
    from importlib.machinery import ModuleSpec, PathFinder, SourceFileLoader
    from importlib.util import module_from_spec
    from types import ModuleType
    assert sys.flags.isolated and sys.dont_write_bytecode
    sys.path.insert(0, str(ROOT))
    marker = directory / 'foreign-package-executed'
    foreign = directory / 'foreign'
    foreign.mkdir()
    sys.path.append(str(foreign))
    if case in ('foreign_experiments_package', 'foreign_tools_package'):
        name = 'experiments' if case == 'foreign_experiments_package' else 'tools'
        package = foreign / name
        package.mkdir()
        (package / '__init__.py').write_text(
            'from pathlib import Path\nPath(' + repr(str(marker)) + ').write_text("BAD")\n'
            'raise RuntimeError("foreign package initializer executed")\n')
    elif case == 'extra_experiments_namespace':
        (foreign / 'experiments').mkdir()
    elif case.startswith('cached_'):
        name = ('experiments.hia_compiler_modules_v5_install.generate_bridge' if case == 'cached_foreign_leaf'
                else 'experiments.hia_compiler_modules_v5_install' if case == 'cached_foreign_child'
                else 'experiments')
        if case == 'cached_non_module':
            sys.modules[name] = object()
        else:
            module = ModuleType(name)
            if case in ('cached_wrong_spec_origin', 'cached_wrong_path'):
                spec = PathFinder.find_spec(name, [str(ROOT)])
                module = module_from_spec(spec)
                if case == 'cached_wrong_spec_origin':
                    module.__spec__.origin = str(foreign / 'wrong.py')
                else:
                    module.__path__ = [str(foreign)]
            else:
                path = foreign / 'cached.py'
                path.write_text('raise RuntimeError("must not execute cached foreign source")\n')
                module.__file__ = str(path)
                module.__spec__ = ModuleSpec(name, SourceFileLoader(name, str(path)), origin=str(path))
                module.__path__ = [str(foreign)]
            sys.modules[name] = module
    elif case == 'preselected_local_namespaces':
        for name in ('tools', 'experiments'):
            sys.modules[name] = module_from_spec(PathFinder.find_spec(name, [str(ROOT)]))
    positive = case in ('clean', 'preselected_local_namespaces', 'changed_namespace_after_selection')
    try:
        from hepta import hia_module_compiler_producer as policy
    except ValueError as exc:
        assert not positive and str(exc).startswith('E_HIA_MODULE_IMPORT:'), (case, str(exc))
        result = {'case': case, 'outcome': 'rejected_before_foreign_code', 'error': str(exc)}
    else:
        assert positive, case
        from hepta.hia_module_import_scope import check_repository_imports, NAMES
        check_repository_imports()
        assert all(list(sys.modules[name].__path__) == [str(ROOT.joinpath(*name.split('.')))] for name in NAMES)
        result = {'case': case, 'outcome': 'selected_exact_repository_namespaces'}
        if case == 'changed_namespace_after_selection':
            sys.modules['experiments'].__path__ = [str(foreign)]
            try:
                check_repository_imports()
            except ValueError as exc:
                assert str(exc).startswith('E_HIA_MODULE_IMPORT:')
                result['outcome'] = 'changed_cached_namespace_rejected'
            else:
                raise AssertionError('changed namespace accepted')
    assert not marker.exists(), 'foreign package code ran'
    result['foreign_package_code_executed'] = False
    result['native_calls'] = 0
    print(json.dumps(result, sort_keys=True))


def run(output):
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    report = {'schema': 'hepta.audit.module-import-boundary-controls.v1', 'status': 'PENDING',
        'cases': [], 'native_calls': 0, 'actual_hia_workers': 0, 'source_sha256': {}}
    sources = ('hepta/hia_module_import_scope.py', 'hepta/hia_module_compiler_producer.py',
               'experiments/hia_compiler_modules_v5_worker/check_import_scope.py')
    for name in sources:
        raw = (ROOT / name).read_bytes()
        report['source_sha256'][name] = sha256(raw).hexdigest()
        destination = output / 'source' / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(raw)
    try:
        for case in CASES:
            directory = output / case
            directory.mkdir(mode=0o700)
            result = subprocess.run([sys.executable, '-I', '-B', str(Path(__file__).resolve()),
                '--child', case, '--output', str(directory)], cwd=ROOT,
                env={'PATH': os.defpath}, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
            (directory / 'stdout.raw').write_bytes(result.stdout)
            (directory / 'stderr.raw').write_bytes(result.stderr)
            row = {'case': case, 'returncode': result.returncode,
                   'stdout_sha256': sha256(result.stdout).hexdigest(),
                   'stderr_sha256': sha256(result.stderr).hexdigest()}
            report['cases'].append(row)
            assert result.returncode == 0 and result.stderr == b'', row
            row['observation'] = json.loads(result.stdout)
        assert all(sha256((ROOT / name).read_bytes()).hexdigest() == pin
                   for name, pin in report['source_sha256'].items())
        report['status'] = 'PURE_IMPORT_BOUNDARY_CONTROLS_PASS'
    except BaseException as exc:
        report['status'] = 'FAIL'
        report['error'] = {'type': type(exc).__name__, 'message': str(exc)}
        raise
    finally:
        (output / 'report.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
    print(json.dumps({'status': report['status'], 'cases': len(report['cases']), 'native_calls': 0}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--child', choices=CASES)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.child:
        child(args.child, args.output.resolve())
    else:
        run(args.output.resolve())
