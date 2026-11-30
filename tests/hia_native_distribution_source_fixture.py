"""Two retained source tests, with exact history and an explicit private oracle.

The default native wheel and its public selector are never replaced.  One
history test reads its reviewed complete predecessor domain.  One reference
Worker test runs its unchanged child against the retained whole coordinator
and the complete current package/resources.  Neither scope qualifies a wheel.
"""
from contextlib import contextmanager
from functools import wraps
from hashlib import sha256
import ast
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import CodeType, FunctionType, ModuleType
from unittest.mock import patch

from hepta import hia_loaded_source as loaded
from hepta.hia_current_checker_sources import read_source_record
from tools import hia_selfhost_program_reference as hosted

SOURCE = Path(__file__).resolve()
ROOT = SOURCE.parents[1]
EXECUTED_SOURCE = read_source_record(SOURCE)
HOSTED_READER = 'tools/hia_selfhost_program_reference.py'
DEFAULT_TEST = 'tests/test_hia_native_default_distribution.py'
REFERENCE_TEST = 'tests/test_hia_reference_distribution.py'
DOMAINS = {
    'default-history': {
        'test': DEFAULT_TEST, 'bytes': 8465,
        'sha256': '2cc2be3f7cd037c18bb920fefa528358b0b526179d5557abf48ad9cc97dbb576',
        'class': 'NativeFrontendSourceControls',
        'method': 'test_all_changed_sources_have_exact_whole_predecessors',
    },
    'worker-reference': {
        'test': REFERENCE_TEST, 'bytes': 7745,
        'sha256': 'b1a531a5c215e4c2e84b7860fbcd1fd68d33e763c7cd3f72af13a962adcc7ead',
        'class': 'ReferenceWheelSelectionTests',
        'method': 'test_actual_source_python_entry_is_observed_without_native_worker_substitution',
    },
}
FOOTERS = {
    key: ('\n# Retain this complete original method in its explicit source domain.\n'
          'from tests.hia_native_distribution_source_fixture import install_source_fixture as _install_source_fixture\n'
          f'_install_source_fixture(__import__("sys").modules[__name__], {key!r})\n'
          'del _install_source_fixture\n')
    for key in DOMAINS
}
BACKEND = 'tools/hia_wheel_backend.py'
BACKEND_CURRENT = (6000, '01553251198b4f78d3276efea52a258677bf7a57cad12ee429f036e0e0856d08')
BACKEND_PRIOR = (5955, 'feb3d64a2dcb773afe383cd1b19036a080bd05c5b96ef18a0098e4dded0a3e5b')
BACKEND_RELATION = (
    (b'    from tools.replay_hia_selfhost_cold import cold_replay\n',
     b'    from tools.replay_hia_selfhost_cold import cold_replay\n'
     b'    from tools.hia_cold_compiler import compiler_from_cold_report\n'),
    (b"    report = work / 'cold.json'\n    cold_replay(report)\n"
     b"    return work / 'cold.cold/qualification.evidence/B3.image.bin', report\n",
     b"    report = work / 'cold.json'\n    cold_replay(report)\n"
     b'    return compiler_from_cold_report(report), report\n'),
)


def _require(ok, message):
    if not ok:
        raise ValueError('E_HIA_DISTRIBUTION_SOURCE_FIXTURE: ' + message)


def _pin(raw):
    _require(type(raw) is bytes, 'source identity needs immutable bytes')
    return len(raw), sha256(raw).hexdigest()


def backend_predecessor(raw):
    """Full efdd276 current -> 507e8e3 source; replay both reviewed edits."""
    _require(_pin(raw) == BACKEND_CURRENT, 'the complete current backend differs')
    prior = raw
    for before, after in BACKEND_RELATION:
        _require(prior.count(after) == 1, 'the backend successor splice is not unique')
        prior = prior.replace(after, before, 1)
    _require(_pin(prior) == BACKEND_PRIOR, 'the complete predecessor backend differs')
    replay = prior
    for before, after in BACKEND_RELATION:
        _require(replay.count(before) == 1, 'the backend predecessor splice is not unique')
        replay = replay.replace(before, after, 1)
    _require(replay == raw, 'the complete backend forward replay differs')
    return prior


def _original_test(raw, domain):
    row = DOMAINS[domain]
    footer = FOOTERS[domain].encode()
    _require(raw.count(footer) == 1, 'the retained test fixture hook is not unique')
    prior = raw.replace(footer, b'', 1)
    _require(_pin(prior) == (row['bytes'], row['sha256']),
             'the complete original test differs')
    marker = b'\nif __name__ == '
    _require(prior.count(marker) == 1, 'the retained main guard differs')
    offset = prior.index(marker)
    _require(prior[:offset] + footer + prior[offset:] == raw,
             'the complete test fixture replay differs')
    return prior


def reviewed_current_source(name, raw):
    """Only these two complete successors extend the unchanged old authority."""
    _reader()
    if name == BACKEND:
        return backend_predecessor(raw)
    if name == REFERENCE_TEST:
        return _original_test(raw, 'worker-reference')
    raise ValueError('unreviewed current native distribution source: ' + str(name))


REFERENCE_SUCCESSORS = {
    'tests/test_hia_agent_installed_resources.py': {
        'current': (75642, '6868bf47f02881d8776a85451af9431dfe2ff095446a7adaa1bf01a9a05591fc'),
        'prior': (74769, '03ef282856ab2f587a120a4b7e38e55c78c5f74d29dcd3a37716cdf54f8b09da'),
        'reader': 'tests/hia_installed_resource_history.py',
        'reader_pin': (17692, 'f981d0522dfe72668fcd0669b68b79a024be1f62dc533300b1265bc81148c2f3'),
    },
    'tests/test_hia_execution_budget_native.py': {
        'current': (59209, '0643d25bd07bcf3a48b9b40e20c9c11f373e5e9c46f090eb812aa1fa80daff78'),
        'prior': (56700, '0e78c223a6b905a13497db0090405e81b42d99f75ec321f92c491e4e362b6d36'),
        'reader': 'tools/hia_caller_view_source_history.py',
        'reader_pin': (12966, 'b3d3046167f13d7a5a61e07c64b7159f2c670beabf4ef5141e1997f087da59e5'),
    },
}


def reviewed_reference_successor(root, name, raw, *, take=Path.read_bytes):
    """Reuse two existing full-file relations at their exact reference stop point."""
    _reader()
    _require(name in REFERENCE_SUCCESSORS, 'unknown reference successor')
    row = REFERENCE_SUCCESSORS[name]
    _require(_pin(raw) == row['current'], 'the complete reference successor differs')
    root = Path(root)
    captured = {}

    def capture(path):
        path = Path(path)
        relative = path.relative_to(root)
        _require(str(relative) == relative.as_posix() and '..' not in relative.parts,
                 'the reference successor input escaped its root')
        value = take(path)
        pair = read_source_record(path)
        _require(type(value) is bytes and value == pair[0],
                 'the reference successor capture is not its physical source')
        if path in captured:
            _require(captured[path] == pair, 'a reference successor input changed')
        captured[path] = pair
        return value

    try:
        _require(capture(root / name) == raw, 'the reference successor argument differs')
        _require(capture(root / SOURCE.relative_to(ROOT)) == EXECUTED_SOURCE[0],
                 'the reference successor fixture differs')
        reader = capture(root / row['reader'])
        _require(_pin(reader) == row['reader_pin'], 'the exact successor reader differs')
        if name == 'tests/test_hia_agent_installed_resources.py':
            from tests import hia_installed_resource_history as history
            _require(Path(history.__file__).resolve() == (ROOT / row['reader']).resolve()
                     and read_source_record(history.__file__)[0] == reader,
                     'the installed successor reader belongs to another source')
            prior = history.current_predecessor(name, raw, root=root, take=capture)
        else:
            from tools import hia_caller_view_source_history as history
            _require(Path(history.__file__).resolve() == (ROOT / row['reader']).resolve()
                     and read_source_record(history.__file__)[0] == reader,
                     'the caller successor reader belongs to another source')
            projected, state = history.prepare(root, {name: raw}, take=capture)
            history.verify_unchanged(state)
            _require(state is not None and set(projected) == {name},
                     'the caller successor complete relation was not consumed')
            prior = projected[name]
        _require(_pin(prior) == row['prior'], 'the exact reference predecessor stop point differs')
        return prior
    finally:
        terminal = tuple((path, *pair) for path, pair in captured.items())
        for path, raw, _ in terminal:
            _require(capture(path) == raw, 'a reference successor terminal callback changed')
        _reread(terminal, 'a reference successor input changed after the final callback')


def _code(parent, name):
    rows = [x for x in parent.co_consts if isinstance(x, CodeType) and x.co_name == name]
    _require(len(rows) == 1, 'the original callable is not unique: ' + name)
    return rows[0]


def _stamp(function):
    _require(type(function) is FunctionType and function.__defaults__ is None
             and function.__kwdefaults__ is None and function.__closure__ is None,
             'the original method or its call convention differs')
    return id(function), id(function.__code__), id(function.__globals__)


def _reader():
    _require(SOURCE == Path(__file__).resolve()
             and read_source_record(SOURCE) == EXECUTED_SOURCE,
             'the executed fixture source changed')
    loaded._module_identity(__name__)


def _admit(module, domain, original, wrapper=None):
    _reader()
    _require(type(domain) is str and domain in DOMAINS, 'unknown source fixture domain')
    row = DOMAINS[domain]
    pair = read_source_record(ROOT / row['test'])
    raw = _original_test(pair[0], domain)
    stem = Path(row['test']).stem
    _require(type(module) is ModuleType and module.__name__ in ('tests.' + stem, stem)
             and sys.modules.get(module.__name__) is module
             and Path(module.__file__) == ROOT / row['test'] and module.ROOT == ROOT,
             'the original test module has another physical root')
    cls = getattr(module, row['class'])
    _require(cls.__module__ == module.__name__
             and getattr(cls, row['method']) is (wrapper or original),
             'the original method binding changed')
    compiled = compile(raw, str(ROOT / row['test']), 'exec',
                       dont_inherit=True, optimize=sys.flags.optimize)
    expected = _code(_code(compiled, row['class']), row['method'])
    _stamp(original)
    _require(original.__globals__ is vars(module)
             and original.__code__.co_filename == str(ROOT / row['test'])
             and loaded._code_shape(original.__code__) == loaded._code_shape(expected),
             'the executed original method differs')
    return pair, cls


def _capture(paths):
    return tuple((Path(path), *read_source_record(path))
                 for path in sorted(set(map(str, paths))))


def _reread(captured, label):
    for path, raw, mode in captured:
        _require(read_source_record(path) == (raw, mode), label + ': ' + str(path))


def _private_inventory(root, copies):
    actual = []
    for base, directories, filenames in os.walk(root, followlinks=False):
        base = Path(base)
        _require(not base.is_symlink()
                 and not any((base / n).is_symlink() for n in directories),
                 'the private fixture directory is redirected')
        actual.extend((base / n).relative_to(root).as_posix() for n in filenames)
    _require(set(actual) == {name for name, _, _ in copies},
             'the complete private fixture inventory changed')
    _reread(tuple((root / n, raw, mode) for n, raw, mode in copies),
            'a private fixture source changed')


@contextmanager
def _reference_environment():
    prior = {k: v for k, v in os.environ.items() if k.startswith('HEPTA_HIA_')}
    for key in prior:
        del os.environ[key]
    try:
        yield
    finally:
        unexpected = {k: v for k, v in os.environ.items() if k.startswith('HEPTA_HIA_')}
        for key in unexpected:
            del os.environ[key]
        os.environ.update(prior)
        _require(not unexpected, 'the explicit reference environment changed')


def _history_view(root):
    from tests import hia_native_default_source_history as history
    authority = read_source_record(ROOT / history.FIXTURE)
    _require(sha256(authority[0]).hexdigest() == history.FIXTURE_SHA256,
             'the original complete history authority changed')
    data = json.loads(authority[0])
    _require(data.get('schema') == 'hepta.hia.native-default-source-predecessors.v1'
             and data.get('base_commit') == history.BASE_COMMIT
             and type(data.get('files')) is dict, 'the original history domain differs')
    names = set(data['files']) | {history.SOURCE, history.HELPER, history.FIXTURE,
                                DEFAULT_TEST, str(SOURCE.relative_to(ROOT))}
    captured = _capture(ROOT / n for n in names)
    actual = {str(p.relative_to(ROOT)): (raw, mode) for p, raw, mode in captured}
    copies = []
    for name in sorted(set(data['files']) | {history.SOURCE, history.HELPER, history.FIXTURE}):
        raw = actual[name][0]
        if name == BACKEND:
            raw = backend_predecessor(raw)
        elif name == REFERENCE_TEST:
            raw = _original_test(raw, 'worker-reference')
        if name in data['files']:
            expected = data['files'][name]['current']
            _require(_pin(raw) == (expected['bytes'], expected['sha256']),
                     'the complete reviewed predecessor view differs: ' + name)
        path = root / name
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(raw)
            os.fchmod(stream.fileno(), 0o400)
        copies.append((name, raw, 0o400))
    _reread(captured, 'a physical history source changed during materialization')
    return captured, tuple(copies)


def _history_case(module, original, wrapper, case):
    pair, cls = _admit(module, 'default-history', original, wrapper)
    _require(type(case) is cls, 'the original history TestCase differs')
    stamp = _stamp(original)
    with TemporaryDirectory(prefix='hia-native-default-history-') as tmp:
        private = Path(tmp)
        captured, copies = _history_view(private)
        try:
            module.ROOT = private
            answer = original(case)
        finally:
            stable = module.ROOT == private
            module.ROOT = ROOT
            _require(stable and _stamp(original) == stamp, 'history fixture state changed')
            _private_inventory(private, copies)
            _reread(captured, 'a physical history source changed')
            _admit(module, 'default-history', original, wrapper)
    _reread(captured, 'a history input changed after cleanup')
    _require(read_source_record(ROOT / DEFAULT_TEST) == pair, 'the original history test changed')
    case._hia_distribution_source_scope = {
        'scope': 'EXACT_NATIVE_DEFAULT_SOURCE_PREDECESSORS',
        'original_method_body_unchanged': True, 'historical_authority_changed': False,
        'whole_native_distribution_qualified': False,
    }
    return answer


def _worker_case(module, original, wrapper, case):
    pair, cls = _admit(module, 'worker-reference', original, wrapper)
    _require(type(case) is cls, 'the original reference TestCase differs')
    stamp = _stamp(original)
    reference = module.reference
    reference_path = ROOT / 'tools/build_hia_reference_release.py'
    _require(Path(reference.__file__).resolve() == reference_path,
             'the reference probe belongs to another source root')
    reference_pair = read_source_record(reference_path)
    tree = ast.parse(reference_pair[0])
    probe = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id == 'PROBE' for t in n.targets))
    _require(reference.PROBE == probe, 'the complete original child source differs')
    functions = hosted._function_stamps(reference)
    actual_run = subprocess.run
    calls = []
    with _reference_environment(), hosted.hosted_reference_scope('worker-manifest-source') as owner:
        terminal = tuple((Path(path), owner.sources.raw[name], owner.sources.modes[name])
                         for path, name in sorted(owner.sources.physical.items()))
        terminal += tuple((ROOT / name, raw, mode) for name, raw, mode in owner.extra_current)
        terminal += ((ROOT / hosted.REFERENCE, *owner.reference),
                     (ROOT / HOSTED_READER, *read_source_record(ROOT / HOSTED_READER)),
                     (SOURCE, *EXECUTED_SOURCE), (ROOT / REFERENCE_TEST, *pair))
        names = tuple(owner.names)
        copies = tuple(owner.copies) + tuple(owner.extra_copies)
        expected = [sys.executable, '-I', '-S', '-c', probe, str(owner.private),
                    sha256((owner.private / 'hepta/hia_agent_worker.py').read_bytes()).hexdigest()]
        environment = reference._clean_environment()
        # The original -I -S argv is retained.  Read-only directories prevent
        # that independent Python process from adding untracked bytecode.
        for directory in sorted((p for p in owner.private.rglob('*') if p.is_dir()),
                                key=lambda p: len(p.parts), reverse=True):
            directory.chmod(0o500)
        owner.private.chmod(0o500)

        def observed(command, **options):
            _require(not calls and command == expected
                     and options == {'env': environment, 'capture_output': True, 'timeout': 90},
                     'the original reference argv, environment or ninety-second budget differs')
            owner.check()
            _private_inventory(owner.private, copies)
            calls.append({'argv': command[:4] + ['<complete-original-probe>'] + command[5:],
                          'probe_bytes': len(probe.encode()), 'probe_sha256': sha256(probe.encode()).hexdigest(),
                          'timeout': 90})
            result = actual_run(command, **options)
            calls[-1].update(returncode=result.returncode,
                            stdout_sha256=sha256(result.stdout).hexdigest(),
                            stderr_sha256=sha256(result.stderr).hexdigest())
            return result

        try:
            module.ROOT = owner.private
            with patch.object(subprocess, 'run', observed):
                answer = original(case)
        finally:
            stable = module.ROOT == owner.private
            module.ROOT = ROOT
            _require(stable and _stamp(original) == stamp, 'reference fixture state changed')
            _require(reference.PROBE == probe and hosted._function_stamps(reference) == functions,
                     'the original reference probe changed during execution')
            owner.check()
            _private_inventory(owner.private, copies)
            _reread(terminal, 'a reference source changed during execution')
            _admit(module, 'worker-reference', original, wrapper)
        _require(len(calls) == 1 and calls[0]['returncode'] == 0,
                 'the complete original Worker reference child did not finish')
        evidence = owner.worker_source_evidence()
        evidence.update(original_test_sha256=DOMAINS['worker-reference']['sha256'],
                        original_method_body_unchanged=True, original_probe_unchanged=True,
                        child=calls[0], installed_native_qualified=False)
    # All owner close/environment/temporary callbacks have finished.  Do not
    # consult mutable owner dictionaries to reconstruct terminal authority.
    _require(hosted._python_names() == names, 'the terminal current package inventory changed')
    _reread(terminal, 'a reference input changed after final cleanup')
    _require(module.ROOT == ROOT and _stamp(original) == stamp
             and reference.PROBE == probe and hosted._function_stamps(reference) == functions,
             'the original reference test changed after cleanup')
    _admit(module, 'worker-reference', original, wrapper)
    case._hia_distribution_source_scope = evidence
    return answer


def install_source_fixture(module, domain):
    _require(type(domain) is str and domain in DOMAINS, 'unknown source fixture domain')
    row = DOMAINS[domain]
    original = getattr(getattr(module, row['class']), row['method'])
    _admit(module, domain, original)

    @wraps(original)
    def wrapped(case):
        if domain == 'default-history':
            return _history_case(module, original, wrapped, case)
        return _worker_case(module, original, wrapped, case)

    setattr(getattr(module, row['class']), row['method'], wrapped)


loaded.register_loaded_module(__name__)
