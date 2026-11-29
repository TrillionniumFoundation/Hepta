"""Run unchanged caller source controls inside their explicit prior source domain.

This entry preserves every original class and method ID.  A current checkout
executes the complete original class in a private historical source view; a
complete prior view executes the original class directly.  Neither path claims
current product execution or whole native qualification.
"""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import stat
import subprocess
import sys
import tempfile
import time
import unittest

SOURCE = 'tests/hia_caller_original_preparation.py'
EVIDENCE = 'HEPTA_HIA_CALLER_ORIGINAL_ENTRY_EVIDENCE'
ORIGINAL_TIMEOUT = 900
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_BYTES = _EXECUTED_PATH.read_bytes()
_EXECUTED_MODE = stat.S_IMODE(_EXECUTED_PATH.stat().st_mode)
ENTRIES = {'tests/test_hia_caller_qualifier_successor.py': {'class': 'CallerQualifierSuccessorSourceTests',
                                                  'current': {'bytes': 34504,
                                                              'sha256': '8c34338911aca11c4f0361bf579a157487fc3016b47dadf021a398b6c2c4893c'},
                                                  'footer': '\n'
                                                            '\n'
                                                            '# Bind this complete original source class to '
                                                            'its explicit historical fixture.\n'
                                                            'from tests.hia_caller_original_preparation '
                                                            'import bind_original_source_class as '
                                                            '_bind_original\n'
                                                            'CallerQualifierSuccessorSourceTests = '
                                                            '_bind_original(CallerQualifierSuccessorSourceTests, '
                                                            '__file__)\n'
                                                            'del _bind_original\n',
                                                  'methods': ['test_01_complete_qualifier_matrix_and_absent_authority_preserve_old_boundary',
                                                              'test_02_whole_source_authorities_exact_splices_and_actual_terminal_rereads'],
                                                  'original': {'bytes': 34209,
                                                               'sha256': '3d3ef94e841a7b3e29da749993b7d85e2aae7361d0602b0ca470353b529aeb2a'}},
 'tests/test_hia_caller_terminal_admission.py': {'class': 'CallerTerminalAdmissionSourceTests',
                                                 'current': {'bytes': 25651,
                                                             'sha256': 'b1659db0fde6e9b2f311131bcd2a498b30e6092f2bd33e296dd4cdb0d64fd9bc'},
                                                 'footer': '\n'
                                                           '\n'
                                                           '# Bind this complete original source class to '
                                                           'its explicit historical fixture.\n'
                                                           'from tests.hia_caller_original_preparation '
                                                           'import bind_original_source_class as '
                                                           '_bind_original\n'
                                                           'CallerTerminalAdmissionSourceTests = '
                                                           '_bind_original(CallerTerminalAdmissionSourceTests, '
                                                           '__file__)\n'
                                                           'del _bind_original\n',
                                                 'methods': ['test_01_all_five_original_admissions_and_three_exact_states',
                                                             'test_02_complete_refusal_table_and_terminal_readback_races'],
                                                 'original': {'bytes': 25358,
                                                              'sha256': 'b0ce7bfa05dfd2dab3b56680b6905bc2474c364d6130d258dbd7cf862ea5c14d'}},
 'tests/test_hia_caller_terminal_readback.py': {'class': 'CallerTerminalReadbackSourceTests',
                                                'current': {'bytes': 24760,
                                                            'sha256': '10036266fdaf1ffaf86f3f2bde39f92086e6035cebe133ebe000eec26934f533'},
                                                'footer': '\n'
                                                          '\n'
                                                          '# Bind this complete original source class to its '
                                                          'explicit historical fixture.\n'
                                                          'from tests.hia_caller_original_preparation import '
                                                          'bind_original_source_class as _bind_original\n'
                                                          'CallerTerminalReadbackSourceTests = '
                                                          '_bind_original(CallerTerminalReadbackSourceTests, '
                                                          '__file__)\n'
                                                          'del _bind_original\n',
                                                'methods': ['test_01_three_complete_original_source_states_and_old_return_api',
                                                            'test_02_complete_refusals_all_captured_file_drifts_and_inverse_bad_data'],
                                                'original': {'bytes': 24469,
                                                             'sha256': 'c5ae2494c8f2573a9a1fd5d34d34e02445e75398477f904c6e2b7a6ecfb4aa5b'}},
 'tests/test_hia_native_cold_caller_physical_history.py': {'class': 'NativeColdPhysicalHistoryTests',
                                                           'current': {'bytes': 19766,
                                                                       'sha256': '69626339298dbe55c35b19ecf8474f3418e354b38b6f28e0665be60f0b5f35c1'},
                                                           'footer': '\n'
                                                                     '\n'
                                                                     '# Bind this complete original source '
                                                                     'class to its explicit historical '
                                                                     'fixture.\n'
                                                                     'from '
                                                                     'tests.hia_caller_original_preparation '
                                                                     'import bind_original_source_class as '
                                                                     '_bind_original\n'
                                                                     'NativeColdPhysicalHistoryTests = '
                                                                     '_bind_original(NativeColdPhysicalHistoryTests, '
                                                                     '__file__)\n'
                                                                     'del _bind_original\n',
                                                           'methods': ['test_actual_journal_gate_keeps_original_21_methods_and_budgets',
                                                                       'test_actual_journal_late_real_inputs_and_supplied_predecessor_cannot_drift',
                                                                       'test_binding_rejects_cross_paths_numeric_aliases_and_false_terminal_claims',
                                                                       'test_complete_131_views_restore_and_keep_all_actual_captures',
                                                                       'test_different_reader_or_authoring_helper_is_refused',
                                                                       'test_distinct_executing_reader_is_bound_at_initial_and_terminal',
                                                                       'test_explicit_root_never_falls_back_and_views_cannot_escape',
                                                                       'test_known_new_domain_requires_complete_authority_and_reader',
                                                                       'test_late_changes_to_all_physical_inputs_are_refused',
                                                                       'test_lazy_initial_read_drift_is_refused',
                                                                       'test_lazy_other_caller_is_freshly_read_and_stays_physical',
                                                                       'test_legacy_domain_grants_no_exception_or_new_dependency',
                                                                       'test_original_entry_rereads_actual_source_and_both_authorities',
                                                                       'test_outer_terminal_reread_refuses_every_late_input_change',
                                                                       'test_reader_bytes_cannot_change_after_import_before_first_prepare',
                                                                       'test_three_reproduced_original_counterexamples_now_refuse',
                                                                       'test_typed_splices_pins_and_rebound_authority_cannot_use_numeric_aliases'],
                                                           'original': {'bytes': 19481,
                                                                        'sha256': 'dd94005be07817479bbe75a53a0b1127078210c13257f29d27e6e2fe34355461'}}}


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('original caller entry requires complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _stamp(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


def _root(value):
    absolute = Path(value).absolute()
    if absolute.resolve(strict=True) != absolute or not absolute.is_dir():
        raise ValueError('original caller source root is not canonical and physical')
    return absolute


def _physical(root, name):
    if (type(name) is not str or not name or name.startswith('/')
            or any(part in ('', '.', '..', '.git') for part in name.split('/'))):
        raise ValueError('original caller entry source name is not canonical')
    path = root / name
    cursor = path
    while cursor != root:
        if stat.S_ISLNK(cursor.lstat().st_mode):
            raise ValueError('original caller source uses a symlink: ' + name)
        cursor = cursor.parent
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError('original caller source is not an owned regular file: ' + name)
    raw = path.read_bytes()
    if _stamp(before) != _stamp(path.lstat()):
        raise ValueError('original caller source changed during physical read: ' + name)
    return raw, stat.S_IMODE(before.st_mode)


def verify_executed_source(root=None):
    if Path(__file__).absolute() != _EXECUTED_PATH:
        raise ValueError('original caller entry changed its executing source path')
    actual = _physical(_EXECUTED_PATH.parents[1], SOURCE)
    if actual != (_EXECUTED_BYTES, _EXECUTED_MODE):
        raise ValueError('original caller entry differs from its import-time source')
    if root is not None and _physical(_root(root), SOURCE) != actual:
        raise ValueError('original caller entry root contains another executing reader')


def original_control_source(name, raw):
    """Invert only one complete, reviewed class-entry addition, then replay it."""
    verify_executed_source()
    if type(name) is not str or name not in ENTRIES:
        raise ValueError('unlisted original caller source entry')
    row = ENTRIES[name]
    observed = pin(raw)
    if observed == row['original']:
        return raw
    if observed != row['current']:
        raise ValueError('unknown, truncated or partially reverted original caller entry: ' + name)
    footer = row['footer'].encode('utf-8')
    marker = b"\n\nif __name__ == '__main__':\n"
    if raw.count(footer + marker) != 1:
        raise ValueError('original caller complete entry splice differs')
    prior = raw.replace(footer + marker, marker, 1)
    if pin(prior) != row['original'] or prior.count(marker) != 1:
        raise ValueError('original caller complete predecessor differs')
    if prior.replace(marker, footer + marker, 1) != raw:
        raise ValueError('original caller complete current replay differs')
    return prior


def expected_ids(name):
    row = ENTRIES[name]
    selector = name[:-3].replace('/', '.') + '.' + row['class']
    return tuple(selector + '.' + method for method in row['methods'])


def _complete(value, wanted):
    if type(value) is not dict or type(wanted) is not tuple or not wanted:
        return False
    if any(type(item) is not str for item in wanted) or len(set(wanted)) != len(wanted):
        return False
    for key in ('planned', 'started', 'finished', 'successes'):
        if type(value.get(key)) is not list or value[key] != list(wanted):
            return False
    if type(value.get('tests_run')) is not int or value['tests_run'] != len(wanted):
        return False
    if any(type(value.get(key)) is not list or value[key] for key in
           ('failures', 'errors', 'skipped', 'expected_failures', 'unexpected_successes')):
        return False
    if value.get('successful') is not True:
        return False
    subtests = value.get('subtests')
    if (type(subtests) is not list or any(type(row) is not dict
            or row.get('method') not in wanted or row.get('success') is not True
            or type(row.get('case')) is not str for row in subtests)):
        return False
    fixed = {
        'tests/test_hia_caller_terminal_admission.py': (15, 125),
        'tests/test_hia_caller_terminal_readback.py': (3, 60),
        'tests/test_hia_caller_qualifier_successor.py': (108, 170),
    }
    for name, counts in fixed.items():
        if wanted == expected_ids(name):
            if Counter(row['method'] for row in subtests) != dict(zip(wanted, counts)):
                return False
    return True


_CHILD = r'''
import importlib,json,pathlib,sys,unittest
from tests import hia_caller_original_preparation as entry
name, target = sys.argv[1:]
row=entry.ENTRIES[name]
entry.verify_executed_source(pathlib.Path.cwd())
raw=(pathlib.Path.cwd()/name).read_bytes()
prior=entry.original_control_source(name,raw)
module=importlib.import_module(name[:-3].replace('/','.'))
case=getattr(module,row['class'])
suite=unittest.defaultTestLoader.loadTestsFromTestCase(case)
planned=[test.id() for test in suite]
wanted=entry.expected_ids(name)
if planned!=list(wanted): raise ValueError('original caller class discovery changed')
events={'planned':planned,'started':[],'finished':[],'successes':[],
 'subtests':[],'source_input':entry.pin(raw),'complete_original_source':entry.pin(prior)}
class Observed(unittest.TextTestResult):
 def startTest(self,test):
  events['started'].append(test.id());super().startTest(test)
 def stopTest(self,test):
  events['finished'].append(test.id());super().stopTest(test)
 def addSuccess(self,test):
  events['successes'].append(test.id());super().addSuccess(test)
 def addSubTest(self,test,subtest,error):
  events['subtests'].append({'method':test.id(),'case':subtest.id(),'success':error is None})
  super().addSubTest(test,subtest,error)
result=unittest.TextTestRunner(verbosity=2,resultclass=Observed).run(suite)
events.update(tests_run=result.testsRun,successful=result.wasSuccessful(),
 failures=[(test.id(),text) for test,text in result.failures],
 errors=[(test.id(),text) for test,text in result.errors],
 skipped=[(test.id(),reason) for test,reason in result.skipped],
 expected_failures=[(test.id(),text) for test,text in result.expectedFailures],
 unexpected_successes=[test.id() for test in result.unexpectedSuccesses])
events['complete_pass']=entry._complete(events,wanted)
pathlib.Path(target).write_text(json.dumps(events,sort_keys=True,indent=2)+'\n')
raise SystemExit(0 if events['complete_pass'] else 1)
'''


def _direct_prior(root):
    from tools import hia_current_source_generation as generation
    # The complete five-source historical domain is an explicit identity check,
    # never an environment switch or an acceptance of one matching prefix.
    matches = [pin(_physical(root, name)[0]) == wanted
               for name, wanted in generation.PRIOR.items()]
    return all(matches)


def _strict_receipt(path):
    def pairs(rows):
        out = {}
        for key, value in rows:
            if key in out:
                raise ValueError('duplicate original caller receipt field')
            out[key] = value
        return out
    return json.loads(path.read_bytes(), object_pairs_hook=pairs)


def _view_inventory(root, expected):
    expected_dirs = set()
    for name in expected:
        expected_dirs.update(str(parent) for parent in Path(name).parents
                             if str(parent) != '.')
    files, directories = set(), set()
    for directory, folder_names, file_names in os.walk(root, followlinks=False):
        parent = Path(directory)
        for name in folder_names:
            path = parent / name
            if path.is_symlink() or not stat.S_ISDIR(path.lstat().st_mode):
                raise ValueError('original caller view contains a special directory')
            directories.add(path.relative_to(root).as_posix())
        for name in file_names:
            path = parent / name
            relative = path.relative_to(root).as_posix()
            raw, mode = _physical(root, relative)
            if relative not in expected or {**pin(raw), 'mode': mode} != expected[relative]:
                raise ValueError('original caller complete projected source differs: ' + relative)
            files.add(relative)
    if files != set(expected) or directories != expected_dirs:
        raise ValueError('original caller projected file or directory inventory differs')


def run_original_class(root, name, output, *, python=None):
    """Execute every original method once with its original shared class fixture."""
    root = _root(root)
    verify_executed_source(root)
    if name not in ENTRIES:
        raise ValueError('unlisted original caller class')
    module_raw, module_mode = _physical(root, name)
    original_control_source(name, module_raw)
    output = Path(output).absolute()
    if output == root or root in output.parents:
        raise ValueError('original caller evidence must be outside its source root')
    output.mkdir(mode=0o700, exist_ok=False)
    paths = [item.decode('utf-8') for item in subprocess.check_output(
        ['git', 'ls-files', '-z'], cwd=root).split(b'\0') if item]
    paths = sorted(set(paths) | {SOURCE, *ENTRIES})
    from tools import hia_current_source_generation as generation
    if _physical(root, generation.SELF)[0] != Path(generation.__file__).read_bytes():
        raise ValueError('original caller entry imported another source-view reader')
    qualifier = name == generation.QUALIFIER_ORIGINAL_CONTROL['path']
    timeout_seconds = 1800 if qualifier else ORIGINAL_TIMEOUT
    result = {'schema': 'hepta.hia.original-caller-class-entry.v1',
              'source_root': str(root), 'class_source': name,
              'original_ids': list(expected_ids(name)),
              'complete_original_source': pin(original_control_source(name, module_raw)),
              'physical_current_class_source': {**pin(module_raw), 'mode': module_mode},
              'original_timeout_seconds': timeout_seconds,
              'current_product_execution_qualified': False,
              'whole_native_stack_qualified': False, 'passed': False}
    def save():
        (output / 'result.json').write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')
    save()
    try:
        with generation.original_source_view(root, output / 'source-view', paths,
                project_registration=True, project_store_sources=True,
                project_qualifier_caller=qualifier, project_caller_entries=True) as (view, review, history):
            result['source_preparation'] = review
            projected_inventory = dict(review['historical_sources'])
            _view_inventory(view, projected_inventory)
            selected = (view / name).read_bytes()
            if original_control_source(name, selected) != original_control_source(name, module_raw):
                raise ValueError('original caller class body changed during preparation')
            interpreter = Path(sys.executable if python is None else python).absolute()
            if not interpreter.resolve(strict=True).is_file() or not os.access(interpreter, os.X_OK):
                raise ValueError('original caller interpreter is not executable')
            receipt = output / 'original-methods.json'
            argv = [str(interpreter), '-B', '-c', _CHILD, name, str(receipt)]
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
            env.pop('PYTHONPATH', None)
            for key in ('HEPTA_HIA_CALLER_TERMINAL_SOURCE_EVIDENCE',
                        'HEPTA_HIA_CALLER_TERMINAL_READBACK_SOURCE_EVIDENCE',
                        'HEPTA_HIA_CALLER_QUALIFIER_SOURCE_EVIDENCE'):
                env[key] = str(output / key.lower())
            started = time.monotonic()
            with (output / 'stdout').open('xb') as stdout, (output / 'stderr').open('xb') as stderr:
                child = subprocess.Popen(argv, cwd=view, env=env, stdout=stdout,
                                         stderr=stderr, start_new_session=True)
                result['pid'] = child.pid
                save()
                timed_out = False
                try:
                    code = child.wait(timeout=timeout_seconds)
                except subprocess.TimeoutExpired:
                    timed_out = True
                    os.killpg(child.pid, signal.SIGKILL)
                    code = child.wait(timeout=3)
            result.update(returncode=code, timed_out=timed_out,
                          elapsed_seconds=time.monotonic() - started)
            result['stdout'] = pin((output / 'stdout').read_bytes())
            result['stderr'] = pin((output / 'stderr').read_bytes())
            observed = _strict_receipt(receipt) if receipt.is_file() else None
            result['original_observations'] = observed
            if (code != 0 or timed_out or not _complete(observed, expected_ids(name))
                    or observed.get('complete_original_source') != ENTRIES[name]['original']):
                raise AssertionError('complete original caller class did not pass: ' + str(output))
            generation.verify_unchanged(history)
            _view_inventory(view, projected_inventory)
        # Finish every nested callback before this independent physical reread.
        for path, (raw, mode) in history._initial.items():
            if _physical(root, path) != (raw, mode):
                raise ValueError('original caller physical source changed at terminal: ' + path)
        if _physical(root, name) != (module_raw, module_mode):
            raise ValueError('original caller class source changed at terminal')
        verify_executed_source(root)
        result['source_preparation'] = review
        result['physical_and_projected_unchanged'] = True
        result['passed'] = True
        save()
        return result
    except BaseException as error:
        result['error'] = repr(error)
        result['passed'] = False
        save()
        raise


def bind_original_source_class(original, filename):
    """Keep original IDs while giving current discovery the full prior fixture."""
    path = Path(filename).absolute()
    if path.resolve(strict=True) != path:
        raise ValueError('original caller class file is not canonical')
    root = _root(path.parents[1])
    name = path.relative_to(root).as_posix()
    verify_executed_source(root)
    raw, _ = _physical(root, name)
    original_control_source(name, raw)
    row = ENTRIES[name]
    methods = tuple(sorted(key for key in original.__dict__ if key.startswith('test')))
    if (not isinstance(original, type) or not issubclass(original, unittest.TestCase)
            or original.__name__ != row['class'] or methods != tuple(row['methods'])):
        raise ValueError('original caller class or method inventory differs')
    if _direct_prior(root):
        return original

    @classmethod
    def set_up(cls):
        selected = os.environ.get(EVIDENCE)
        if selected == '':
            raise ValueError('empty explicit original caller entry evidence path')
        if selected is None:
            temporary = tempfile.TemporaryDirectory(prefix='hia-original-caller-class-')
            cls.addClassCleanup(temporary.cleanup)
            parent = Path(temporary.name)
        else:
            parent = Path(selected).absolute()
            parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        directory = Path(tempfile.mkdtemp(prefix=Path(name).stem + '-', dir=parent))
        cls._original_receipt = run_original_class(root, name, directory / 'observations')

    namespace = {'__module__': original.__module__, '__doc__': original.__doc__,
                 '__qualname__': original.__qualname__, 'setUpClass': set_up}
    for method_name in row['methods']:
        def method(self, method_name=method_name):
            receipt = type(self)._original_receipt
            if (receipt.get('passed') is not True
                    or not _complete(receipt.get('original_observations'), expected_ids(name))
                    or expected_ids(name)[row['methods'].index(method_name)] not in
                        receipt['original_observations']['successes']):
                raise AssertionError('original caller method has no complete actual observation')
        method.__name__ = method_name
        method.__doc__ = getattr(original, method_name).__doc__
        namespace[method_name] = method
    return type(original.__name__, (unittest.TestCase,), namespace)
