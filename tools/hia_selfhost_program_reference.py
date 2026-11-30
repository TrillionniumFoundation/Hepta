"""An explicit hosted coordinator oracle for the source-only cold exporter.

Only explicit hosted reference oracles, B0 and the retained ordinary source test are exposed. The
complete pre-port coordinator is retained byte-for-byte at its own real path;
its relative imports use the captured current package.  Its sibling hash
inputs are physical copies of those same current files, with only the named
coordinator replaced.  This development oracle is never a runtime fallback,
an installed native owner, or whole-cold qualification.
"""
from contextlib import contextmanager
from contextvars import ContextVar
from hashlib import sha256
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
from types import FunctionType, ModuleType
from uuid import uuid4

from hepta.hia_current_checker_sources import SourceSnapshot, read_source_record
from hepta import hia_loaded_source as loaded

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = 'tests/fixtures/hia_hosted_program_native_reference_v1.py.txt'
REFERENCE_BYTES = 63001
REFERENCE_SHA256 = '67abf0b1d27d99557ef24e6feeb777232cc7b64ff7ca45ac2cbfa64ff7f0af7c'
OPERATIONS = ('emit_program_machine', '_inspect_object', 'compile_program_machine')
PURPOSES = {
    'scalar-exports': ('emit_program_machine', '_inspect_object'),
    'bootstrap-seed': ('emit_program_machine', 'compile_program_machine'),
    'linked-reference': ('emit_program_machine', 'compile_program_machine'),
    'ordinary-source': ('emit_program_machine',),
    'worker-manifest-source': (),
}
ORDINARY_RESOURCES = (
    'pyproject.toml', 'docs/HIA_CORE_LOWERING_ABI.json',
    'docs/HIA_CORE_EMITTER_ABI.json', 'docs/HIA_BYTE_WRAPPER_ABI.json',
    'docs/HIA_MACHINE_OBJECT_ABI.json',
)
ORDINARY_READERS = ('tests/test_hia_verified_source.py',
                    'tests/hia_loaded_source_ordinary_fixture.py')
WORKER_READERS = ('tests/test_hia_reference_distribution.py',
                  'tests/hia_native_distribution_source_fixture.py',
                  'tools/build_hia_reference_release.py')
_SOURCE = Path(__file__).resolve()
_EXECUTED_SOURCE = read_source_record(_SOURCE)
_ACTIVE = ContextVar('hia_selfhost_fixed_hosted_program_reference', default=None)


def _require(condition, message):
    if not condition:
        raise ValueError('E_HIA_HOSTED_PROGRAM_REFERENCE: ' + message)


def _python_names():
    result = []
    for directory, directories, filenames in os.walk(ROOT / 'hepta', followlinks=False):
        base = Path(directory)
        _require(not base.is_symlink()
                 and not any((base / name).is_symlink() for name in directories),
                 'current package directory is redirected')
        for name in filenames:
            if name.endswith('.py'):
                result.append((base / name).relative_to(ROOT).as_posix())
    return tuple(sorted(result))


def _environment():
    # The cold oracle is intentionally independent of externally selected
    # images and installed owners.  Public native selection is never altered.
    selected = {key: value for key, value in os.environ.items()
                if key.startswith('HEPTA_HIA_') and key.endswith('_MANIFEST')}
    _require(not selected, 'native manifests are outside the hosted reference domain')
    from hepta import hia_native_helpers, hia_default_native
    from hepta.hia_core_lowering_selection import active_core_lowering
    from hepta.hia_core_emitter_selection import active_core_emitter
    _require(hia_native_helpers._SCOPE_OWNER is None
             and active_core_lowering() is None and active_core_emitter() is None,
             'an active native owner is outside the hosted reference domain')
    _require(hia_default_native._capture_package() is None,
             'an installed native package is outside the hosted reference domain')


def _value_stamp(value):
    kind = type(value)
    if kind in (type(None), bool, int, float, complex, str, bytes):
        return kind, value
    if kind in (tuple, list):
        return kind, tuple(_value_stamp(item) for item in value)
    if kind is dict:
        return kind, tuple((_value_stamp(key), _value_stamp(item))
                           for key, item in value.items())
    if kind in (set, frozenset):
        return kind, frozenset(_value_stamp(item) for item in value)
    return kind, id(value)


def _function_stamps(module):
    functions = []
    for name, value in vars(module).items():
        if type(value) is FunctionType and value.__module__ == module.__name__:
            functions.append((name, value))
        elif isinstance(value, type) and value.__module__ == module.__name__:
            for member, function in vars(value).items():
                if type(function) in (staticmethod, classmethod):
                    function = function.__func__
                if type(function) is FunctionType:
                    functions.append((name + '.' + member, function))
    return tuple((name, id(function), id(function.__code__), id(function.__globals__),
                  _value_stamp(function.__defaults__), _value_stamp(function.__kwdefaults__),
                  tuple((id(cell), _value_stamp(cell.cell_contents))
                        for cell in function.__closure__ or ()))
                 for name, function in functions)


def _worker_manifest_resources():
    # This is the exact current manifest's declared resource domain.  Only the
    # retained whole coordinator differs in the private development oracle.
    from hepta import hia_agent_contract as contract
    _require(Path(contract.__file__).resolve() == ROOT / 'hepta/hia_agent_contract.py',
             'worker manifest reader belongs to another physical package')
    groups = ('NATIVE_SOURCE_FILES', 'SOURCE_BUILD_FILES', 'COMPILER_BUILD_FILES',
              'PUBLICATION_BUILD_FILES', 'BACKEND_BUILD_FILES', 'EMITTER_BUILD_FILES',
              'BYTE_WRAPPER_BUILD_FILES', 'MACHINE_OBJECT_BUILD_FILES',
              'EXECUTION_OBSERVATION_BUILD_FILES', 'CONTINUATION_BUILD_FILES')
    names = set(ORDINARY_RESOURCES)
    names.update('docs/' + name for name in contract.DISCOVERY_FILES)
    for group in groups:
        values = getattr(contract, group)
        _require(type(values) is tuple and all(type(name) is str for name in values),
                 'worker manifest resource group differs: ' + group)
        names.update(values)
    _require(all(name and not Path(name).is_absolute() and '..' not in Path(name).parts
                 and Path(name).as_posix() == name and '\\' not in name for name in names),
             'worker manifest resource escaped its source root')
    return tuple(sorted(names))


class _Reference:
    def __init__(self, temporary, purpose):
        _require(type(purpose) is str and purpose in PURPOSES, 'unknown hosted reference purpose')
        self.purpose = purpose
        self.allowed = PURPOSES[purpose]
        _require(_SOURCE == Path(__file__).resolve()
                 and read_source_record(_SOURCE) == _EXECUTED_SOURCE,
                 'the executing reference reader changed')
        loaded._module_identity(__name__)
        self.reference = read_source_record(ROOT / REFERENCE)
        raw = self.reference[0]
        _require(len(raw) == REFERENCE_BYTES and sha256(raw).hexdigest() == REFERENCE_SHA256,
                 'the complete fixed coordinator source differs')
        importlib.import_module('hepta.hia_program_native')
        self.names = _python_names()
        self.sources = SourceSnapshot(tuple(name.removeprefix('hepta/') for name in self.names))
        _require(self.sources.root == ROOT, 'the current source reader belongs to another root')
        self.private = Path(temporary)
        copies = []
        for name in self.names:
            content = raw if name == 'hepta/hia_program_native.py' else self.sources.raw[name]
            path = self.private / name
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with path.open('xb') as stream:
                stream.write(content)
            path.chmod(0o400)
            copies.append((name, content, 0o400))
        self.copies = tuple(copies)
        self.extra_current, self.extra_copies = (), ()
        if purpose in ('ordinary-source', 'worker-manifest-source'):
            resources = (ORDINARY_RESOURCES if purpose == 'ordinary-source'
                         else _worker_manifest_resources())
            readers = ORDINARY_READERS if purpose == 'ordinary-source' else WORKER_READERS
            self.extra_current = tuple((name, *read_source_record(ROOT / name))
                                       for name in resources + readers)
            extra_copies = []
            for name, content, _ in self.extra_current:
                if name not in resources:
                    continue
                path = self.private / name
                path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                with path.open('xb') as stream:
                    stream.write(content)
                    os.fchmod(stream.fileno(), 0o400)
                extra_copies.append((name, content, 0o400))
            self.extra_copies = tuple(extra_copies)
        self.path = self.private / 'hepta/hia_program_native.py'
        self.name = 'hepta._hia_hosted_program_reference_' + uuid4().hex
        self.module = None
        self.functions = None
        self.active = True
        self.public = sys.modules.get('hepta.hia_program_native')
        _environment()
        spec = importlib.util.spec_from_file_location(self.name, self.path)
        _require(spec is not None and spec.origin == str(self.path), 'private module has no physical origin')
        module = importlib.util.module_from_spec(spec)
        _require(self.name not in sys.modules, 'private reference module name already exists')
        self.module = module
        sys.modules[self.name] = module
        try:
            # Compile the exact captured whole file, with its real private path.
            # The source's own registration binds this actual execution tree.
            exec(compile(raw, str(self.path), 'exec', dont_inherit=True,
                         optimize=sys.flags.optimize), vars(module))
            self.functions = tuple(getattr(module, name) for name in OPERATIONS)
            self.function_stamps = _function_stamps(module)
            self.sealed = (self.private, self.path, self.name, module, vars(module),
                           self.names, self.sources, self.reference, self.public,
                           self.copies, self.functions, self.function_stamps,
                           self.purpose, self.allowed, self.extra_current, self.extra_copies)
            self.check()
        except BaseException:
            self.close()
            raise

    def check(self):
        _require(self.active and self.functions is not None, 'reference scope is closed or incomplete')
        _require((self.private, self.path, self.name, self.module, vars(self.module),
                  self.names, self.sources, self.reference, self.public,
                  self.copies, self.functions, self.function_stamps,
                  self.purpose, self.allowed, self.extra_current, self.extra_copies) == self.sealed,
                 'reference custody fields changed')
        _require(type(self.module) is ModuleType and sys.modules.get(self.name) is self.module
                 and self.module.__file__ == str(self.path)
                 and self.module.__package__ == 'hepta'
                 and self.module.__spec__.origin == str(self.path)
                 and all(getattr(self.module, name) is function
                         for name, function in zip(OPERATIONS, self.functions)),
                 'the private executing module or entry changed')
        _require(_function_stamps(self.module) == self.function_stamps,
                 'private function code, defaults or closures changed')
        _require(sys.modules.get('hepta.hia_program_native') is self.public,
                 'the public native coordinator was replaced')
        _environment()
        self.sources.check()
        _require(loaded._module_identity(self.name) == REFERENCE_SHA256,
                 'private execution differs from the complete fixed source')
        loaded._module_identity(__name__)
        _require(_SOURCE == Path(__file__).resolve()
                 and read_source_record(_SOURCE) == _EXECUTED_SOURCE,
                 'the executing reference reader changed')
        _require(read_source_record(ROOT / REFERENCE) == self.reference,
                 'the retained reference source or mode changed')
        _require(_python_names() == self.names, 'current package source inventory changed')
        private_names = tuple(sorted(path.relative_to(self.private).as_posix()
                                    for path in self.private.rglob('*.py')))
        expected_private_names = tuple(sorted(set(self.names) | {
            name for name, _, _ in self.extra_copies if name.endswith('.py')}))
        _require(private_names == expected_private_names, 'private source inventory changed')
        for name, raw, mode in self.copies:
            _require(read_source_record(self.private / name) == (raw, mode),
                     'private hash input changed: ' + name)
        # All module/owner callbacks above have finished.  Finish with ordinary
        # physical reads of every current input, including each captured mode.
        for path, name in self.sources.physical.items():
            _require(read_source_record(Path(path)) == (self.sources.raw[name], self.sources.modes[name]),
                     'current reference dependency changed: ' + name)
        for name, raw, mode in self.extra_current:
            _require(read_source_record(ROOT / name) == (raw, mode),
                     'current ordinary fixture input changed: ' + name)
        for name, raw, mode in self.extra_copies:
            _require(read_source_record(self.private / name) == (raw, mode),
                     'private ordinary fixture resource changed: ' + name)
        _require((self.private, self.path, self.name, self.module, vars(self.module),
                  self.names, self.sources, self.reference, self.public,
                  self.copies, self.functions, self.function_stamps,
                  self.purpose, self.allowed, self.extra_current, self.extra_copies) == self.sealed,
                 'reference custody changed during terminal observation')

    def invoke(self, name, *args, **kwargs):
        _require(type(name) is str and name in self.allowed, 'unknown hosted reference operation')
        self.check()
        try:
            return self.functions[OPERATIONS.index(name)](*args, **kwargs)
        finally:
            self.check()

    def seed_source_evidence(self):
        """Describe the actual private B0 compiler without relabeling its source."""
        _require(self.purpose == 'bootstrap-seed', 'seed evidence requires the B0 reference scope')
        return self._source_evidence('EXPLICIT_HOSTED_B0_COORDINATOR_REFERENCE')

    def linked_source_evidence(self):
        _require(self.purpose == 'linked-reference', 'linked evidence requires its reference scope')
        return self._source_evidence('EXPLICIT_HOSTED_LINKED_COORDINATOR_REFERENCE')

    def ordinary_source_evidence(self):
        _require(self.purpose == 'ordinary-source', 'ordinary evidence requires its reference scope')
        return self._source_evidence('EXPLICIT_HOSTED_ORDINARY_SOURCE_TEST')

    def worker_source_evidence(self):
        _require(self.purpose == 'worker-manifest-source', 'worker evidence requires its reference scope')
        return self._source_evidence('EXPLICIT_HOSTED_WORKER_MANIFEST_SOURCE_TEST')

    def _source_evidence(self, scope):
        self.check()
        answer = {
            'scope': scope,
            'permitted_operations': list(self.allowed),
            'source_fixture': {'path': REFERENCE, 'bytes': REFERENCE_BYTES,
                               'sha256': REFERENCE_SHA256, 'mode': self.reference[1]},
            'executing_module': {'name': self.name, 'path': str(self.path),
                                  'bytes': REFERENCE_BYTES, 'sha256': REFERENCE_SHA256,
                                  'mode': 0o400},
            'current_dependency_root': str(ROOT),
            'private_hash_inputs': {
                name: {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(), 'mode': mode}
                for name, raw, mode in self.copies},
            'current_sources': {
                name: {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
                       'mode': self.sources.modes[name]}
                for name, raw in sorted(self.sources.raw.items())},
            'extra_current_inputs': {
                name: {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(), 'mode': mode}
                for name, raw, mode in self.extra_current},
            'extra_private_resources': {
                name: {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(), 'mode': mode}
                for name, raw, mode in self.extra_copies},
            'current_public_native_route_replaced': False,
            'whole_native_stack_qualified': False,
        }
        self.check()
        return answer

    def close(self):
        self.active = False
        if self.module is not None:
            sys.modules.pop(self.name, None)


@contextmanager
def hosted_reference_scope(purpose='scalar-exports'):
    """Bind only explicit cold reference calls; always reset the actual token."""
    _require(type(purpose) is str and purpose in PURPOSES, 'unknown hosted reference purpose')
    previous = _ACTIVE.get()
    if previous is not None:
        previous.check()
        _require(previous.purpose == purpose, 'mixed hosted reference purposes')
        try:
            yield previous
        finally:
            previous.check()
        return
    with tempfile.TemporaryDirectory(prefix='hia-fixed-hosted-program-') as temporary:
        owner = _Reference(temporary, purpose)
        token = _ACTIVE.set(owner)
        try:
            yield owner
        finally:
            try:
                owner.check()
            finally:
                _ACTIVE.reset(token)
                owner.close()


def emit_program_machine(*args, **kwargs):
    owner = _ACTIVE.get()
    _require(owner is not None, 'an explicit cold reference scope is required')
    return owner.invoke('emit_program_machine', *args, **kwargs)


def _inspect_object(*args, **kwargs):
    owner = _ACTIVE.get()
    _require(owner is not None, 'an explicit cold reference scope is required')
    return owner.invoke('_inspect_object', *args, **kwargs)


def current_seed_reference():
    owner = _ACTIVE.get()
    _require(owner is not None and owner.purpose == 'bootstrap-seed',
             'an explicit B0 reference scope is required')
    owner.check()
    return owner


def current_linked_reference():
    owner = _ACTIVE.get()
    _require(owner is not None and owner.purpose == 'linked-reference',
             'an explicit linked reference scope is required')
    owner.check()
    return owner


def compile_program_machine(*args, **kwargs):
    owner = _ACTIVE.get()
    _require(owner is not None, 'an explicit cold reference scope is required')
    return owner.invoke('compile_program_machine', *args, **kwargs)


loaded.register_loaded_module(__name__)
