"""Run actual package controls and all 27 unchanged preceding source tests.

Current files stay under descriptor-bound custody. The named private fixture
contains complete inverse-derived data for the unchanged historical methods.
Neither that fixture nor these source controls confer native qualification.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import inspect
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).absolute().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

CURRENT_MODULE = 'tests.test_hia_release_package_support'
CURRENT_COUNT = 11
ORIGINAL_MODULES = ('tests.test_hia_borrowed_u64_ndu',
                    'tests.test_hia_current_caller_input_profile')


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


CHILD = r'''
import importlib,json,pathlib,sys,time,unittest
source=pathlib.Path(sys.argv[1]).absolute()
out=pathlib.Path(sys.argv[2]); expected=int(sys.argv[3])
cache=pathlib.Path(sys.argv[4]).absolute();modules=sys.argv[5:]
assert sys.dont_write_bytecode and sys.pycache_prefix==str(cache)
assert cache.is_dir() and not any(cache.iterdir())
sys.path.insert(0,str(source))
loaded=[importlib.import_module(name) for name in modules]
assert all(pathlib.Path(module.__file__).absolute()==source/(module.__name__.replace('.', '/')+'.py') for module in loaded)
suite=unittest.defaultTestLoader.loadTestsFromNames(modules)
def flatten(suite):
 for test in suite:
  if isinstance(test,unittest.TestCase):yield test
  else:yield from flatten(test)
ids=[test.id() for test in flatten(suite)]
assert len(ids)==expected and len(set(ids))==expected
started=time.monotonic_ns()
result=unittest.TextTestRunner(verbosity=2).run(suite)
report={'ids':ids,'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),
 'skips':len(result.skipped),'expected_failures':len(result.expectedFailures),
 'unexpected_successes':len(result.unexpectedSuccesses),'elapsed_seconds':(time.monotonic_ns()-started)/1e9,
 'fresh_pycache_prefix':str(cache),'bytecode_writes_disabled':sys.dont_write_bytecode,
 'pycache_prefix_still_empty':not any(cache.iterdir())}
report['passed']=bool(result.wasSuccessful() and result.testsRun==expected and not result.skipped
 and not result.expectedFailures and not result.unexpectedSuccesses
 and report['pycache_prefix_still_empty'])
out.write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
raise SystemExit(0 if report['passed'] else 1)
'''


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    root, output = args.source.absolute(), args.output.absolute()
    if root != ROOT or output == root or output.is_relative_to(root):
        raise ValueError('package qualifier requires its actual source and a separate output directory')
    output.mkdir(parents=True, exist_ok=False)
    cache = output / 'qualifier-import-cache'
    cache.mkdir(mode=0o700)
    sys.pycache_prefix = str(cache)
    sys.dont_write_bytecode = True
    from tools import hia_release_package_support as support
    capture = support.Inputs(root)
    selected = support.profile(capture.read)
    support._current_inputs(capture.read, selected)
    report = {'schema': 'hepta.hia.release-package-support-qualification.v1',
              'passed': False, 'scope': 'CURRENT_PACKAGE_AND_EXPLICIT_ORIGINAL27_DATA',
              'profile': {'path': support.PROFILE, **support.PROFILE_PIN},
              'current_native_execution_claimed': False,
              'whole_cold_qualified': False, 'whole_installation_qualified': False,
              'qualifier_fresh_pycache_prefix': str(cache),
              'calls': []}
    started = time.monotonic_ns()

    def save():
        report['elapsed_seconds'] = (time.monotonic_ns() - started) / 1e9
        (output / 'report.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')

    def run(label, source, names, count):
        row = {'label': label, 'scope': 'ACTUAL_CURRENT' if source == root else
               'EXPLICIT_PHYSICAL_HISTORICAL_FIXTURE', 'expected_count': count,
               'timeout_seconds': 120, 'status': 'started'}
        report['calls'].append(row)
        save()
        begin = time.monotonic_ns()
        try:
            child_cache = output / (label + '-import-cache')
            child_cache.mkdir(mode=0o700)
            row['fresh_pycache_prefix'] = str(child_cache)
            result = subprocess.run([sys.executable, '-I', '-B', '-X',
                'pycache_prefix=' + str(child_cache), '-c', CHILD,
                str(source), str(output / (label + '.json')), str(count), str(child_cache), *names],
                cwd=source, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120, check=False)
            (output / (label + '.stdout')).write_bytes(result.stdout)
            (output / (label + '.stderr')).write_bytes(result.stderr)
            row.update(returncode=result.returncode, stdout=pin(result.stdout), stderr=pin(result.stderr),
                       status='completed')
            actual = json.loads((output / (label + '.json')).read_bytes())
            row['result'] = actual
            support.require(result.returncode == 0 and actual['passed'] is True
                            and actual['tests'] == count,
                            'strict package source control failed: ' + label)
            return actual
        except BaseException as error:
            row['error'] = type(error).__name__ + ': ' + str(error)
            if isinstance(error, subprocess.TimeoutExpired):
                for suffix, data in (('stdout', error.stdout or b''), ('stderr', error.stderr or b'')):
                    (output / (label + '.' + suffix)).write_bytes(data)
                    row[suffix] = pin(data)
                row['status'] = 'timeout'
            raise
        finally:
            row['elapsed_seconds'] = (time.monotonic_ns() - begin) / 1e9
            save()

    try:
        run('current-package-controls', root, (CURRENT_MODULE,), CURRENT_COUNT)
        sources = support.historical_sources(capture, selected)
        methods = {}
        dump_options = {'include_attributes': False}
        if 'show_empty' in inspect.signature(ast.dump).parameters:
            dump_options['show_empty'] = True
        for name, expected in selected['historical_tests'].items():
            raw = sources[name][0]
            observed = {group.name + '.' + node.name: sha256(ast.dump(node, **dump_options).encode()).hexdigest()
                        for group in ast.parse(raw).body if isinstance(group, ast.ClassDef)
                        for node in group.body if isinstance(node, ast.FunctionDef) and node.name.startswith('test_')}
            support.require(pin(raw) == {key: expected[key] for key in ('bytes', 'sha256')}
                            and observed == expected['methods'] and len(observed) == expected['count'],
                            'original package test source or complete method domain changed')
            methods[name] = observed
        capture.verify()
        support.require(not any(cache.iterdir()), 'qualifier import cache was changed')
        with tempfile.TemporaryDirectory(prefix='hia-original-package27-', dir=output) as temporary:
            stage = Path(temporary)
            for name, (raw, mode) in sources.items():
                path = stage / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open('xb') as stream:
                    stream.write(raw)
                path.chmod(mode)
            fixture = support.Inputs(stage)
            for name, (raw, _) in sources.items():
                support.require(fixture.read(name) == raw, 'historical package fixture readback differs')
            expected_ids = sorted(name.removesuffix('.py').replace('/', '.') + '.' + method
                                  for name, group in methods.items() for method in group)
            report['historical_fixture'] = {
                'scope': selected['historical_fixture_scope'],
                'complete_original_test_ids': expected_ids,
                'complete_original_method_asts': methods,
                'files': {name: {**pin(raw), 'mode': oct(mode)} for name, (raw, mode) in sources.items()},
                'complete_inverse_and_forward_verified': True,
                'actual_current_capture_rewritten': False,
                'current_product_execution_qualified': False,
                'original_tests_passed': False,
                'terminal_fixture_verified': False,
            }
            save()
            actual = run('original-package27', stage, ORIGINAL_MODULES, 27)
            support.require(sorted(actual['ids']) == expected_ids,
                            'original package test IDs differ from the complete fixed domain')
            fixture.verify()
            report['historical_fixture']['original_tests_passed'] = True
            report['historical_fixture']['terminal_fixture_verified'] = True
        support._current_inputs(capture.read, selected)
        capture.verify()
        support.require(sys.pycache_prefix == str(cache) and sys.dont_write_bytecode
                        and not any(cache.iterdir()), 'qualifier import policy or cache changed')
        report['qualifier_import_cache_still_empty'] = True
        report['current_physical_sources'] = {name: pin(raw) for name, (raw, _) in capture.rows.items()}
        report['passed'] = True
        save()
        return 0
    except BaseException as error:
        report['passed'] = False
        report['error'] = type(error).__name__ + ': ' + str(error)
        save()
        raise


if __name__ == '__main__':
    raise SystemExit(main())
