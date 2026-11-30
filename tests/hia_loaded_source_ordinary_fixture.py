"""Run one retained ordinary-emission source test in its explicit hosted domain.

The original test body, child command and sixty-second limit remain intact.
Only its repository input is a real private source package containing the
complete retained coordinator and freshly captured current dependencies.
This fixture never replaces the current public compiler in this process.
"""
from contextlib import contextmanager
from functools import wraps
from hashlib import sha256
import ast
import os
from pathlib import Path
import subprocess
import sys
import textwrap
from types import CodeType, FunctionType, ModuleType
from unittest.mock import patch

from hepta import hia_loaded_source as loaded
from hepta.hia_current_checker_sources import read_source_record
from tools.hia_selfhost_program_reference import REFERENCE, hosted_reference_scope

SOURCE = Path(__file__).resolve()
ROOT = SOURCE.parents[1]
EXECUTED_SOURCE = read_source_record(SOURCE)
TEST = 'tests/test_hia_verified_source.py'
ORIGINAL_BYTES = 19093
ORIGINAL_SHA256 = '1c76adbfed1712bb40ad503d66b4264d4a49a8e7d92570e69d205879cfb3aa00'
CLASS = 'VerifiedSourceBindingTests'
METHOD = 'test_ordinary_object_emission_does_not_run_source_proof_comparison'
FOOTER = (
    '\n\n# The retained ordinary-hosted case has an explicit physical source fixture.\n'
    'from tests.hia_loaded_source_ordinary_fixture import install_ordinary_reference_fixture as _install_ordinary_reference_fixture\n'
    '_install_ordinary_reference_fixture(sys.modules[__name__])\n'
)
RESOURCE_INPUTS = (
    'pyproject.toml',
    'docs/HIA_CORE_LOWERING_ABI.json',
    'docs/HIA_CORE_EMITTER_ABI.json',
    'docs/HIA_BYTE_WRAPPER_ABI.json',
    'docs/HIA_MACHINE_OBJECT_ABI.json',
)


def _require(condition, message):
    if not condition:
        raise ValueError('E_HIA_ORDINARY_SOURCE_FIXTURE: ' + message)


def _reader():
    _require(SOURCE == Path(__file__).resolve()
             and read_source_record(SOURCE) == EXECUTED_SOURCE,
             'executing fixture source changed')
    loaded._module_identity(__name__)


def _test_source():
    pair = read_source_record(ROOT / TEST)
    raw = pair[0]
    _require(raw[ORIGINAL_BYTES:] == FOOTER.encode()
             and sha256(raw[:ORIGINAL_BYTES]).hexdigest() == ORIGINAL_SHA256,
             'the complete retained test or its explicit footer differs')
    return pair


def _code(parent, name):
    choices = [value for value in parent.co_consts
               if isinstance(value, CodeType) and value.co_name == name]
    _require(len(choices) == 1, 'the retained function is not unique: ' + name)
    return choices[0]


def _stamp(function):
    _require(type(function) is FunctionType, 'a retained callable was replaced')
    _require(function.__defaults__ is None and function.__closure__ is None,
             'the retained source method gained defaults or a closure')
    keywords = function.__kwdefaults__
    _require(keywords is None or type(keywords) is dict
             and set(keywords) == {'probe'} and keywords['probe'] is False,
             'the retained source method keyword defaults changed')
    return (id(function), id(function.__code__), id(function.__globals__),
            None if keywords is None else (('probe', False),))


def _admit(module, original, wrapper=None):
    _reader()
    pair = _test_source()
    _require(type(module) is ModuleType
             and module.__name__ in ('tests.test_hia_verified_source', 'test_hia_verified_source')
             and sys.modules.get(module.__name__) is module
             and Path(module.__file__) == ROOT / TEST
             and module.ROOT == ROOT,
             'the retained test module has another origin or root')
    cls = getattr(module, CLASS)
    _require(cls.__module__ == module.__name__ and getattr(cls, METHOD) is (wrapper or original),
             'the retained class or method was replaced')
    child = cls.__dict__['child']
    compiled = compile(pair[0][:ORIGINAL_BYTES], str(ROOT / TEST), 'exec',
                       dont_inherit=True, optimize=sys.flags.optimize)
    class_code = _code(compiled, CLASS)
    for name, function in ((METHOD, original), ('child', child)):
        _stamp(function)
        _require(type(function) is FunctionType
                 and function.__globals__ is vars(module)
                 and function.__code__.co_filename == str(ROOT / TEST)
                 and loaded._code_shape(function.__code__) == loaded._code_shape(_code(class_code, name)),
                 'the executed retained method differs: ' + name)
    tree = ast.parse(pair[0][:ORIGINAL_BYTES])
    prelude = next(ast.literal_eval(node.value) for node in tree.body
                   if isinstance(node, ast.Assign)
                   and any(isinstance(target, ast.Name) and target.id == 'PRELUDE'
                           for target in node.targets))
    case = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == CLASS)
    method = next(node for node in case.body if isinstance(node, ast.FunctionDef) and node.name == METHOD)
    payload = method.body[0].value.args[0].func.value.value
    _require(type(payload) is str and module.PRELUDE == prelude,
             'the original child source prefix differs')
    return pair, cls, child, prelude, payload


@contextmanager
def _reference_environment():
    original = {name: value for name, value in os.environ.items()
                if name.startswith('HEPTA_HIA_')}
    for name in original:
        del os.environ[name]
    try:
        yield
    finally:
        unexpected = {name: value for name, value in os.environ.items()
                      if name.startswith('HEPTA_HIA_')}
        for name in unexpected:
            del os.environ[name]
        os.environ.update(original)
        _require(not unexpected, 'the isolated reference environment changed')


def _private_resources(owner):
    current = {name: (raw, mode) for name, raw, mode in owner.extra_current}
    _require(set(current) == set(RESOURCE_INPUTS) | {TEST, 'tests/hia_loaded_source_ordinary_fixture.py'},
             'the complete ordinary resource and reader custody differs')
    captured = owner.extra_copies
    _require({name for name, _, _ in captured} == set(RESOURCE_INPUTS),
             'the complete private resource inventory differs')
    return current, captured


def _check_resources(owner, current, resources):
    expected = set(owner.names) | {name for name, _, _ in resources}
    actual = set()
    for base, directories, filenames in os.walk(owner.private, followlinks=False):
        base = Path(base)
        _require(not base.is_symlink()
                 and not any((base / name).is_symlink() for name in directories),
                 'private resource directory is redirected')
        actual.update((base / name).relative_to(owner.private).as_posix() for name in filenames)
    _require(actual == expected, 'private source/resource inventory changed')
    for name, raw, mode in resources:
        _require(read_source_record(owner.private / name) == (raw, mode), 'private resource changed: ' + name)
    for name, pair in current.items():
        _require(read_source_record(ROOT / name) == pair, 'current resource changed: ' + name)


def install_ordinary_reference_fixture(module):
    """Wrap exactly the retained hosted case; all other original IDs stay current."""
    original = getattr(getattr(module, CLASS), METHOD)
    _admit(module, original)

    @wraps(original)
    def wrapped(case):
        pair, cls, child, prelude, payload = _admit(module, original, wrapped)
        method_stamp, child_stamp = _stamp(original), _stamp(child)
        _require(type(case) is cls and case.child.__self__ is case and case.child.__func__ is child,
                 'the original TestCase child caller was replaced')
        original_root, solver_root, case_root = module.ROOT, module.SOLVER_ROOT, case.root
        core = read_source_record(case_root / 'multiply_add.hepta')
        reference_reader = read_source_record(ROOT / 'tools/hia_selfhost_program_reference.py')
        calls = []
        actual_run = subprocess.run
        with _reference_environment(), hosted_reference_scope('ordinary-source') as owner:
            current, resources = _private_resources(owner)
            # Hold the complete current capture before any child or cleanup
            # callback.  Its terminal authority never comes from mutable owner
            # dictionaries after the hosted scope has been closed.
            terminal_inputs = tuple(
                (Path(path), owner.sources.raw[name], owner.sources.modes[name])
                for path, name in sorted(owner.sources.physical.items()))
            terminal_inputs += tuple((ROOT / name, raw, mode)
                                     for name, (raw, mode) in sorted(current.items()))
            terminal_inputs += (
                (ROOT / REFERENCE, *owner.reference),
                (ROOT / 'tools/hia_selfhost_program_reference.py', *reference_reader),
                (case_root / 'multiply_add.hepta', *core),
            )
            terminal_python_names = tuple(owner.names)
            expected_source = textwrap.dedent(prelude) + textwrap.dedent(
                payload.replace('REPOSITORY', repr(str(owner.private))))
            expected_command = [sys.executable, '-I', '-B', '-c', expected_source,
                                str(case_root), str(solver_root)]

            def observed(command, **options):
                _require(not calls and type(command) is list and command == expected_command
                         and options == {'capture_output': True, 'text': True, 'timeout': 60},
                         'the original isolated child command or budget differs')
                owner.check()
                _check_resources(owner, current, resources)
                calls.append({'argv': command[:4] + ['<complete-source-sha256>'] + command[5:],
                              'source_bytes': len(expected_source.encode()),
                              'source_sha256': sha256(expected_source.encode()).hexdigest(),
                              'timeout': 60})
                completed = actual_run(command, **options)
                calls[-1]['returncode'] = completed.returncode
                return completed

            try:
                module.ROOT = owner.private
                with patch.object(subprocess, 'run', observed):
                    result = original(case)
            finally:
                root_stable = module.ROOT == owner.private
                module.ROOT = original_root
                _require(root_stable and module.SOLVER_ROOT == solver_root and case.root == case_root,
                         'test fixture inputs changed')
                _require(_stamp(original) == method_stamp and _stamp(child) == child_stamp,
                         'the original executing method changed')
                _admit(module, original, wrapped)
                _require(read_source_record(case_root / 'multiply_add.hepta') == core,
                         'the original scalar input changed')
                owner.check()
                _check_resources(owner, current, resources)
                _require(read_source_record(ROOT / TEST) == pair
                         and read_source_record(SOURCE) == EXECUTED_SOURCE,
                         'test or reader source changed after child execution')
            _require(len(calls) == 1 and calls[0]['returncode'] == 0,
                     'the complete original child did not finish')
            evidence = owner.ordinary_source_evidence()
            evidence['original_test'] = {'path': TEST, 'bytes': ORIGINAL_BYTES,
                                         'sha256': ORIGINAL_SHA256, 'method': METHOD}
            evidence['child'] = calls[0]
            evidence['original_method_body_unchanged'] = True
            evidence['child_source_unchanged_except_repository_fixture'] = True
            evidence['full_loaded_source_suite_qualified'] = False
            owner.check()
            _check_resources(owner, current, resources)
            _require(read_source_record(ROOT / TEST) == pair
                     and read_source_record(SOURCE) == EXECUTED_SOURCE,
                     'test or reader source changed during evidence creation')
        # The hosted context's last callbacks and cleanup have now completed.
        # Finish with immutable function metadata and ordinary physical reads.
        _require(module.ROOT == original_root and module.SOLVER_ROOT == solver_root
                 and case.root == case_root and _stamp(original) == method_stamp
                 and _stamp(child) == child_stamp,
                 'the original test changed during final reference cleanup')
        names = []
        for base, directories, filenames in os.walk(ROOT / 'hepta', followlinks=False):
            base = Path(base)
            _require(not base.is_symlink()
                     and not any((base / name).is_symlink() for name in directories),
                     'current package directory changed during final cleanup')
            names.extend((base / name).relative_to(ROOT).as_posix()
                         for name in filenames if name.endswith('.py'))
        _require(tuple(sorted(names)) == terminal_python_names,
                 'current package inventory changed during final cleanup')
        for path, raw, mode in terminal_inputs:
            _require(read_source_record(path) == (raw, mode),
                     'ordinary fixture input changed during final cleanup: ' + str(path))
        _require(read_source_record(ROOT / TEST) == pair
                 and read_source_record(SOURCE) == EXECUTED_SOURCE,
                 'test or reader source changed during final reference cleanup')
        case._hia_ordinary_source_reference = evidence
        return result

    setattr(getattr(module, CLASS), METHOD, wrapped)


loaded.register_loaded_module(__name__)
