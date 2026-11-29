"""Give retained hosted controls a complete, separately validated source fixture.

The ordinary checkout may carry a native contract.  These controls exercise the
hosted seed contract and cold exporter, so their fixture is produced from the
actual current source bytes with the existing hosted contract constructor.
Nothing replaces the checkout contract or represents this fixture as native
qualification.  Both complete source trees are reread when the class finishes.
"""
from contextlib import ExitStack, contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import stat
import sys
import tempfile
from types import ModuleType
from unittest.mock import patch


def _read(root, name):
    if (type(name) is not str or not name or name.startswith('/')
            or any(part in ('', '.', '..') for part in name.split('/'))
            or PurePosixPath(name).as_posix() != name):
        raise ValueError('hosted fixture input is not a relative source name')
    directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    leaf = None
    try:
        parts = name.split('/')
        for part in parts[:-1]:
            following = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                                dir_fd=directory)
            os.close(directory)
            directory = following
        leaf = os.open(parts[-1], os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW,
                       dir_fd=directory)
        before = os.fstat(leaf)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise ValueError('hosted fixture source must be a private regular file: ' + name)
        with os.fdopen(leaf, 'rb') as stream:
            leaf = None
            raw = stream.read(before.st_size + 1)
            after = os.fstat(stream.fileno())
        fields = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_size',
                  'st_mtime_ns', 'st_ctime_ns')
        if (len(raw) != before.st_size
                or any(getattr(before, key) != getattr(after, key) for key in fields)):
            raise ValueError('hosted fixture source changed while reading: ' + name)
        return raw, stat.S_IMODE(before.st_mode)
    finally:
        if leaf is not None:
            os.close(leaf)
        os.close(directory)


def _names(root, hosted):
    names = set(hosted['source_identity']['files'])
    names.update(path.relative_to(root).as_posix()
                 for path in (root / 'tools').glob('build_hia*.py'))
    names.add('tests/test_hia_selfhost_contract.py')
    names.add('tests/hia_hosted_contract_source_fixture.py')
    names.update(name for name in ('tests/__init__.py', 'tools/__init__.py')
                 if (root / name).is_file())
    return names


@contextmanager
def hosted_contract_source(source):
    """Materialize a hosted contract over captured current files, then reread both."""
    from tools.hia_selfhost_contract import CONTRACT_PATH, support_contract
    from tools.hia_release_contract import source_domain, validate_release_contract

    source = Path(source).absolute()
    if source != source.resolve(strict=True):
        raise ValueError('hosted fixture source root is redirected')
    declared_raw, declared_mode = _read(source, CONTRACT_PATH)
    declared = validate_release_contract(source)
    domain = source_domain(declared)
    hosted = support_contract(source)
    if source_domain(hosted) != 'hosted':
        raise ValueError('hosted fixture constructor returned another source domain')
    names = _names(source, hosted)
    captured = {name: _read(source, name) for name in sorted(names)}
    for name, (raw, _) in captured.items():
        expected = hosted['source_identity']['files'].get(name)
        if expected is not None and sha256(raw).hexdigest() != expected:
            raise ValueError('hosted fixture differs from the current source closure: ' + name)
    with tempfile.TemporaryDirectory(prefix='hia-hosted-contract-source-') as temporary:
        destination = Path(temporary) / 'source'
        destination.mkdir(mode=0o700)
        for name, (raw, mode) in captured.items():
            path = destination / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as stream:
                stream.write(raw)
            path.chmod(mode)
        if support_contract(destination) != hosted:
            raise ValueError('hosted fixture omitted or changed a current source')
        hosted_raw = (json.dumps(hosted, indent=2, sort_keys=True) + '\n').encode()
        contract_path = destination / CONTRACT_PATH
        contract_path.parent.mkdir(parents=True, exist_ok=True)
        with contract_path.open('xb') as stream:
            stream.write(hosted_raw)
        contract_path.chmod(declared_mode)
        if validate_release_contract(destination) != hosted:
            raise ValueError('hosted fixture contract did not validate independently')

        def verify():
            if (_read(source, CONTRACT_PATH) != (declared_raw, declared_mode)
                    or _read(destination, CONTRACT_PATH) != (hosted_raw, declared_mode)
                    or validate_release_contract(source) != declared
                    or source_domain(declared) != domain
                    or validate_release_contract(destination) != hosted):
                raise ValueError('hosted fixture or actual release contract changed')
            if (_names(source, hosted) != names or _names(destination, hosted) != names
                    or support_contract(source) != hosted
                    or support_contract(destination) != hosted):
                raise ValueError('hosted fixture complete source inventory changed')
            for name, expected in captured.items():
                if _read(source, name) != expected or _read(destination, name) != expected:
                    raise ValueError('hosted fixture current or copied source changed: ' + name)

        verify()
        try:
            yield destination
        finally:
            verify()


def _project_module(name):
    return name in ('hepta', 'tools', 'tests') or name.startswith(('hepta.', 'tools.', 'tests.'))


@contextmanager
def _project_imports(view):
    """Import real fixture modules for this serial test class, then restore originals."""
    view = Path(view).resolve(strict=True)
    previous = {name: value for name, value in sys.modules.items() if _project_module(name)}
    packages = [(value, dict(vars(value))) for value in previous.values()
                if type(value) is ModuleType and '__path__' in vars(value)]
    original_roots = {Path(location).resolve(strict=True).parent
                      for name, value in previous.items()
                      if name in ('hepta', 'tools', 'tests')
                      for location in getattr(value, '__path__', ())}
    captured_python = {path.relative_to(view).as_posix()
                       for path in view.rglob('*.py')}
    if type(sys.path) is not list or any(type(entry) is not str for entry in sys.path):
        raise ValueError('hosted fixture import path must contain only source strings')
    path_object, previous_path = sys.path, tuple(sys.path)
    expected_path = (str(view), *(entry for entry in previous_path
                                 if Path(entry or os.curdir).resolve() not in original_roots | {view}))
    importers = {key: value for key, value in sys.path_importer_cache.items()
                 if isinstance(key, str) and (key == str(view) or key.startswith(str(view) + os.sep))}
    try:
        for name in previous:
            del sys.modules[name]
        sys.path[:] = expected_path
        yield
    finally:
        try:
            if type(sys.path) is not list or any(type(entry) is not str for entry in sys.path):
                raise ValueError('hosted fixture import path changed during the class')
            # Existing script modules prepend their own real root at import.
            # Only repeated copies of this same private prefix are admissible.
            actual_path = tuple(sys.path)
            prefix = 0
            while prefix < len(actual_path) and actual_path[prefix] == str(view):
                prefix += 1
            if (sys.path is not path_object or not prefix
                    or actual_path[prefix:] != expected_path[1:]):
                raise ValueError('hosted fixture import path changed during the class')
            for package, attributes in packages:
                actual = vars(package)
                if (set(actual) != set(attributes)
                        or any(actual[key] is not value for key, value in attributes.items())):
                    raise ValueError('hosted fixture changed an original package binding')
            for name, value in tuple(sys.modules.items()):
                if not _project_module(name):
                    continue
                if type(value) is not ModuleType:
                    raise ValueError('hosted fixture imported an unbound project module: ' + name)
                if getattr(value, '__file__', None) is None:
                    directory = view.joinpath(*name.split('.'))
                    search = tuple(getattr(value, '__path__', ()))
                    if (not search or any(path != str(directory) for path in search)
                            or directory != directory.resolve(strict=True)
                            or not directory.is_dir()
                            or (directory / '__init__.py').exists()
                            or not any(path.startswith(directory.relative_to(view).as_posix() + '/')
                                       for path in captured_python)):
                        raise ValueError('hosted fixture namespace includes another project root: ' + name)
                    continue
                if type(value.__file__) is not str:
                    raise ValueError('hosted fixture imported an unbound project module: ' + name)
                physical = Path(value.__file__).resolve(strict=True)
                try:
                    relative = physical.relative_to(view).as_posix()
                except ValueError as exc:
                    raise ValueError('hosted fixture imported another project root: ' + name) from exc
                if physical.suffix != '.py' or relative not in captured_python:
                    raise ValueError('hosted fixture project module is not captured Python source: ' + name)
                _read(view, relative)
        finally:
            for name in tuple(sys.modules):
                if _project_module(name):
                    del sys.modules[name]
            sys.modules.update(previous)
            for package, attributes in packages:
                actual = vars(package)
                for key in tuple(actual):
                    if key not in attributes:
                        del actual[key]
                actual.update(attributes)
            sys.path = path_object
            path_object[:] = previous_path
            for key in tuple(sys.path_importer_cache):
                if isinstance(key, str) and (key == str(view) or key.startswith(str(view) + os.sep)):
                    del sys.path_importer_cache[key]
            sys.path_importer_cache.update(importers)


def bind_hosted_contract_case(case_class, module):
    """Bind unchanged original methods to actual modules in their hosted fixture."""
    source = Path(module.ROOT)
    stack = ExitStack()
    case_class.addClassCleanup(stack.close)
    hosted_root = stack.enter_context(hosted_contract_source(source))
    stack.enter_context(_project_imports(hosted_root))
    from tools.hia_release_contract import validate_release_contract
    from tools.replay_hia_selfhost_cold import cold_replay
    stack.enter_context(patch.object(module, 'ROOT', hosted_root))
    stack.enter_context(patch.object(module, 'validate_contract', validate_release_contract))
    stack.enter_context(patch.object(module, 'cold_replay', cold_replay))
