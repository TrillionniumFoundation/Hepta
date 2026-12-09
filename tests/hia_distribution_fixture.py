"""Authenticated ordinary distribution inputs for packaging and installed-API tests."""
from __future__ import annotations

import atexit
from hashlib import sha256
import json
import os
import stat
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Lock
import zipfile

ROOT = Path(__file__).resolve().parents[1]
_cache = {}
_lock = Lock()


def _sources():
    from tools.build_hia_json_preflight import current_sources

    return current_sources()


class _FixtureStagingTree:
    """Keep every path component and file operation bound to open descriptors."""
    def __init__(self, root, stack):
        from tools.export_hia_native_cold_bootstrap import physical, need

        self.root = physical(Path(root).absolute(), directory=True)
        self.stack, self.directories, self.ancestors = stack, {}, []
        flags = os.O_RDONLY | os.O_CLOEXEC | os.O_DIRECTORY | os.O_NOFOLLOW
        fd = os.open('/', flags)
        stack.callback(os.close, fd)
        for name in self.root.parts[1:]:
            before = os.stat(name, dir_fd=fd, follow_symlinks=False)
            need(stat.S_ISDIR(before.st_mode), 'fixture root ancestor is redirected')
            child = os.open(name, flags, dir_fd=fd)
            stack.callback(os.close, child)
            expected = self._directory_identity(before)
            need(expected == self._directory_identity(os.fstat(child)),
                 'fixture source root changed while opening')
            self.ancestors.append((fd, name, child, expected))
            fd = child
        self.directories[()] = (fd, self._directory_identity(os.fstat(fd)))

    @staticmethod
    def _directory_identity(info):
        return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid)

    def directory(self, parts, create=False):
        from tools.export_hia_native_cold_bootstrap import need

        if parts in self.directories:
            return self.directories[parts][0]
        parent = self.directory(parts[:-1], create)
        try:
            before = os.stat(parts[-1], dir_fd=parent, follow_symlinks=False)
        except FileNotFoundError:
            if not create:
                raise
            os.mkdir(parts[-1], 0o700, dir_fd=parent)
            before = os.stat(parts[-1], dir_fd=parent, follow_symlinks=False)
        need(stat.S_ISDIR(before.st_mode), 'fixture directory is redirected')
        fd = os.open(parts[-1], os.O_RDONLY | os.O_CLOEXEC | os.O_DIRECTORY
                     | os.O_NOFOLLOW, dir_fd=parent)
        self.stack.callback(os.close, fd)
        expected = self._directory_identity(before)
        need(self._directory_identity(os.fstat(fd)) == expected,
             'fixture directory changed while opening')
        self.directories[parts] = (fd, expected)
        return fd

    def files(self, parts=()):
        from tools.export_hia_native_cold_bootstrap import need

        fd, result = self.directory(parts), set()
        for name in sorted(os.listdir(fd)):
            info = os.stat(name, dir_fd=fd, follow_symlinks=False)
            child = (*parts, name)
            if stat.S_ISDIR(info.st_mode):
                result.update(self.files(child))
            else:
                need(stat.S_ISREG(info.st_mode), 'fixture input is redirected or not a file')
                result.add('/'.join(child))
        return result

    def open(self, name, create=False):
        from tools.hia_native_sdist import _safe

        parts = _safe(name).parts
        parent = self.directory(parts[:-1], create)
        flags = os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK
        flags |= os.O_RDWR | os.O_CREAT | os.O_EXCL if create else os.O_RDONLY
        return os.open(parts[-1], flags, 0o600, dir_fd=parent), parent, parts[-1]

    @staticmethod
    def read_opened(fd, parent, name):
        from tools.export_hia_native_cold_bootstrap import identity, need

        before = os.fstat(fd)
        need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
             and before.st_uid == os.getuid(), 'fixture input is not an owned single file')
        stamp = identity(before)
        need(identity(os.stat(name, dir_fd=parent, follow_symlinks=False)) == stamp,
             'fixture input was replaced before readback')
        os.lseek(fd, 0, os.SEEK_SET)
        remaining, chunks = before.st_size, []
        while remaining:
            raw = os.read(fd, min(1048576, remaining))
            need(bool(raw), 'fixture input was truncated')
            chunks.append(raw)
            remaining -= len(raw)
        need(os.read(fd, 1) == b'' and identity(os.fstat(fd)) == stamp
             and identity(os.stat(name, dir_fd=parent, follow_symlinks=False)) == stamp,
             'fixture input changed during readback')
        return b''.join(chunks), stamp

    def read(self, name):
        fd, parent, leaf = self.open(name)
        try:
            return self.read_opened(fd, parent, leaf)
        finally:
            os.close(fd)

    def verify(self):
        from tools.export_hia_native_cold_bootstrap import physical, need

        physical(self.root, directory=True)
        for parent, name, fd, expected in self.ancestors:
            need(self._directory_identity(os.stat(name, dir_fd=parent,
                 follow_symlinks=False)) == expected
                 == self._directory_identity(os.fstat(fd)),
                 'fixture root ancestor changed at staging readback')
        for parts, (fd, expected) in self.directories.items():
            actual = (os.stat(parts[-1], dir_fd=self.directories[parts[:-1]][0],
                              follow_symlinks=False) if parts
                      else self.root.stat(follow_symlinks=False))
            need(self._directory_identity(actual) == expected
                 == self._directory_identity(os.fstat(fd)),
                 'fixture directory changed at staging readback')


def stage_cold_sources(directory):
    """Preserve exact source bytes and modes across the complete staged domain."""
    from contextlib import ExitStack
    from tools.export_hia_native_cold_bootstrap import identity, need
    from tools.hia_native_sdist import REQUIRED, _safe

    with ExitStack() as stack:
        source = _FixtureStagingTree(ROOT, stack)
        target = _FixtureStagingTree(directory, stack)
        existing, cold = target.files(), _sources()
        selected = set(REQUIRED) | set(cold) | existing
        declared = set(REQUIRED) | set(cold) | {'setup.py', 'MANIFEST.in'}
        manifest, manifest_stamp = source.read('MANIFEST.in')
        for line in manifest.decode('utf-8').splitlines():
            fields = line.strip().split()
            if not fields or fields[0].startswith('#'):
                continue
            need(len(fields) == 2 and fields[0] == 'include'
                 and not any(char in fields[1] for char in '*?['),
                 'fixture source manifest requires exact include paths')
            _safe(fields[1])
            declared.add(fields[1])
        # setup.py declares the complete hepta package; copytree stages its
        # Python modules before this helper, independently of MANIFEST.in.
        need(all(name in declared or (name.startswith('hepta/') and name.endswith('.py'))
                 for name in existing), 'fixture contains an undeclared staged input')
        originals, previous, staged = {}, {}, {}
        for name in sorted(selected):
            _safe(name)
            raw, stamp = source.read(name)
            mode = stat.S_IMODE(stamp[2])
            need(mode in (0o400, 0o500, 0o600, 0o644, 0o700, 0o744, 0o755),
                 'fixture source mode is not admissible: ' + name)
            need(name not in cold or sha256(raw).hexdigest() == cold[name],
                 'cold input changed during fixture staging: ' + name)
            originals[name] = (sha256(raw).hexdigest(), stamp)
            if name in existing:
                copied, previous[name] = target.read(name)
                need(copied == raw, 'packaging fixture changed a source input: ' + name)
        # Validate every pre-existing byte before repairing any copied mode.
        for name in sorted(selected):
            raw, stamp = source.read(name)
            need((sha256(raw).hexdigest(), stamp) == originals[name],
                 'source input changed before fixture staging: ' + name)
            fd, parent, leaf = target.open(name, create=name not in existing)
            try:
                if name not in existing:
                    view = memoryview(raw)
                    while view:
                        count = os.write(fd, view)
                        need(count > 0, 'fixture write made no progress')
                        view = view[count:]
                copied, before = target.read_opened(fd, parent, leaf)
                need(copied == raw and (name not in previous or before == previous[name]),
                     'fixture input changed before mode restoration: ' + name)
                mode = stat.S_IMODE(stamp[2])
                if stat.S_IMODE(before[2]) != mode:
                    os.fchmod(fd, mode)
                after = identity(os.fstat(fd))
                need(after[:2] == before[:2] and after[3:8] == before[3:8]
                     and stat.S_IMODE(after[2]) == mode,
                     'fixture inode changed during mode restoration: ' + name)
                copied, observed = target.read_opened(fd, parent, leaf)
                need(copied == raw and observed == after,
                     'fixture mode restoration changed its input: ' + name)
                staged[name] = (sha256(copied).hexdigest(), observed)
            finally:
                os.close(fd)
        need(source.read('MANIFEST.in') == (manifest, manifest_stamp),
             'fixture source manifest changed at staging readback')
        for name, expected in originals.items():
            raw, stamp = source.read(name)
            need((sha256(raw).hexdigest(), stamp) == expected,
                 'fixture source changed at staging readback: ' + name)
            raw, stamp = target.read(name)
            need((sha256(raw).hexdigest(), stamp) == staged[name],
                 'fixture staged input changed at terminal readback: ' + name)
        directories = set(target.directories)
        need(target.files() == selected and set(target.directories) == directories,
             'fixture staged file domain changed')
        source.verify()
        target.verify()


def installed_wheel_path(directory, member):
    """Resolve an archive member after pip --target installs a platform wheel."""
    parts = Path(member).parts
    if len(parts) == 3 and parts[0].endswith('.data') and parts[1] == 'scripts':
        return Path(directory) / 'bin' / parts[2]
    return Path(directory) / member


def derived_python_pin(archive):
    """Reconstruct the one generated Python module from the actual wheel inputs."""
    from hepta.hia_default_native import (
        BINDER_RESOURCE, BUNDLE_RESOURCE, CLI_BUNDLE_RESOURCE, PIN_SCHEMA,
        PROOF_BUNDLE_RESOURCE, SCOPES, TARGET, render_pin,
    )
    from tools.build_hia_default_release import PACKAGE_DIRECTORY, PIN_FILE, source_identity

    provenance = json.loads(archive.read(PACKAGE_DIRECTORY + '/provenance.json'))
    def digest(name):
        return sha256(archive.read(name)).hexdigest()
    values = (
        PIN_SCHEMA, TARGET, BUNDLE_RESOURCE, digest('hepta/' + BUNDLE_RESOURCE), SCOPES[0],
        digest(PACKAGE_DIRECTORY + '/cold-report.json'), source_identity(provenance['source_manifest']),
        digest('hepta/' + PROOF_BUNDLE_RESOURCE), digest('hepta/' + CLI_BUNDLE_RESOURCE),
        digest('hepta/' + BINDER_RESOURCE),
    )
    from hepta.hia_default_native import INTEGER_BUNDLE_RESOURCE, LEDGER_BUNDLE_RESOURCE, GRAPH_BUNDLE_RESOURCE, OWNED_VM_RESOURCE
    integer_bundle = 'hepta/' + INTEGER_BUNDLE_RESOURCE
    if integer_bundle in archive.namelist():
        values += (digest(integer_bundle),)
    ledger_bundle = 'hepta/' + LEDGER_BUNDLE_RESOURCE
    if ledger_bundle in archive.namelist():
        if integer_bundle not in archive.namelist():
            raise ValueError('the installed ledger bundle has no scalar predecessor')
        values += (digest(ledger_bundle),)
    graph_bundle, owned = 'hepta/' + GRAPH_BUNDLE_RESOURCE, 'hepta/' + OWNED_VM_RESOURCE
    if graph_bundle in archive.namelist() or owned in archive.namelist():
        if ledger_bundle not in archive.namelist():
            raise ValueError('the installed graph owners have no execution-ledger predecessor')
        values += (digest(graph_bundle), digest(owned))
    from hepta.hia_default_native import ADMISSION_BUNDLE_RESOURCE
    admission = 'hepta/' + ADMISSION_BUNDLE_RESOURCE
    if admission in archive.namelist():
        if graph_bundle not in archive.namelist() or owned not in archive.namelist():
            raise ValueError('the installed Core admission bundle has no graph predecessors')
        values += (digest(admission),)
    from hepta.hia_default_native import (
        ASSEMBLY_RENDER_RESOURCE, ASSEMBLY_SYNTAX_RESOURCE, ASSEMBLY_DIAGNOSTIC_RESOURCE,
    )
    render = 'hepta/' + ASSEMBLY_RENDER_RESOURCE
    syntax = 'hepta/' + ASSEMBLY_SYNTAX_RESOURCE
    diagnostic = 'hepta/' + ASSEMBLY_DIAGNOSTIC_RESOURCE
    if render in archive.namelist():
        if admission not in archive.namelist():
            raise ValueError('the installed assembly renderer has no Core admission predecessor')
        values += (digest(render),)
    if syntax in archive.namelist() or diagnostic in archive.namelist():
        if render not in archive.namelist() or not all(
                resource in archive.namelist() for resource in (syntax, diagnostic)):
            raise ValueError('the installed assembly ingress requires its renderer and both owners')
        values += (digest(syntax), digest(diagnostic))
    # These images extend the existing package pin after assembly ingress.
    # Reconstruct their full identities; the existing exact pin comparison
    # below continues to reject omitted, reordered or changed values.
    from hepta.hia_default_native import ASSEMBLY_CANONICAL_RESOURCE, ASSEMBLY_CORE_JSON_RESOURCE
    canonical = 'hepta/' + ASSEMBLY_CANONICAL_RESOURCE
    core_json = 'hepta/' + ASSEMBLY_CORE_JSON_RESOURCE
    if canonical in archive.namelist():
        if not all(resource in archive.namelist() for resource in (syntax, diagnostic)):
            raise ValueError('the installed assembly canonicalizer requires both ingress owners')
        values += (digest(canonical),)
    if core_json in archive.namelist():
        if canonical not in archive.namelist():
            raise ValueError('the installed assembly Core JSON owner has no canonical predecessor')
        values += (digest(core_json),)
    if provenance.get('derived_pin_resource') is not None:
        resource = PACKAGE_DIRECTORY + '/pin.json'
        data = (json.dumps(values, ensure_ascii=True, separators=(',', ':')) + '\n').encode('ascii')
        if (provenance['derived_pin_resource'] != resource or provenance['runtime_source_transformations'] != {}
                or archive.read(resource) != data or sha256(data).hexdigest() != provenance['derived_pin_sha256']):
            raise ValueError('installed pin data differs from its actual cold wheel inputs')
        expected = render_pin(None)
    else:
        expected = render_pin(values)
        if sha256(expected).hexdigest() != provenance['derived_pin_sha256']:
            raise ValueError('installed derived Python pin differs from its actual cold wheel inputs')
    if (sha256((ROOT / PIN_FILE).read_bytes()).hexdigest() != provenance['pin_template_sha256']
            or archive.read(PIN_FILE) != expected):
        raise ValueError('installed Python pin differs from its declared distribution profile')
    return sha256(expected).hexdigest()


def _check_wheel(path, sources, *, reference=False):
    from hepta.hia_default_native import SCOPES
    from tools.build_hia_default_release import PACKAGE_DIRECTORY, source_identity

    with zipfile.ZipFile(path) as wheel:
        reference_members = [name for name in wheel.namelist()
                             if name.endswith('.dist-info/hia-reference-profile.json')]
        if bool(reference_members) != reference or len(reference_members) > 1:
            raise ValueError('ordinary and explicit reference distribution profiles differ')
        provenance = json.loads(wheel.read(PACKAGE_DIRECTORY + '/provenance.json'))
        derived_python_pin(wheel)
        scripts = [name for name in wheel.namelist() if name.endswith('.data/scripts/hia')]
        if (provenance['scope'] != SCOPES[0] or not provenance['cold_report_sha256']
                or provenance['source_manifest'] != sources
                or provenance['source_identity_sha256'] != source_identity(sources)
                or len(scripts) != 1 or not wheel.read(scripts[0]).startswith(b'\x7fELF')):
            raise ValueError('installed fixture wheel differs from the current cold distribution')
    return path


def ordinary_wheel(source, python=None):
    """Use one real offline pip build per source identity and packaging interpreter."""
    source = Path(source)
    python = python or os.environ.get('HEPTA_HIA_TEST_PACKAGING_PYTHON', sys.executable)
    sources = _sources()
    # Partial fixture trees deliberately contain the resources exercised by each
    # caller. A conflicting staged input must fail even if the wheel already exists.
    if source != ROOT:
        for name, digest in sources.items():
            path = source / name
            if path.exists() and (not path.is_file() or path.is_symlink() or sha256(path.read_bytes()).hexdigest() != digest):
                raise ValueError('installed fixture staged different cold source: ' + name)
    from tools.build_hia_default_release import source_identity

    supplied = os.environ.get('HEPTA_HIA_TEST_DISTRIBUTION_WHEEL')
    pin = os.environ.get('HEPTA_HIA_TEST_DISTRIBUTION_SHA256')
    if (supplied is None) != (pin is None):
        raise ValueError('an external test wheel requires its path and SHA-256 together')
    key = (str(python), source_identity(sources), supplied, pin)
    with _lock:
        if key in _cache:
            path, digest = _cache[key]
            if sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError('the verified fixture wheel changed')
            return path
        directory = TemporaryDirectory(prefix='hia-installed-distribution-')
        atexit.register(directory.cleanup)
        work = Path(directory.name)
        if supplied is not None:
            original = Path(supplied).resolve(strict=True)
            raw = original.read_bytes()
            if sha256(raw).hexdigest() != pin:
                raise ValueError('the supplied distribution wheel has the wrong SHA-256')
            path = work / original.name
            path.write_bytes(raw)
            path.chmod(0o400)
        else:
            stage = work / 'source'
            stage.mkdir()
            stage_cold_sources(stage)
            wheels = work / 'wheels'
            wheels.mkdir()
            command = [str(python), '-B', '-m', 'pip', 'wheel', '--no-index', '--no-deps',
                       '--no-build-isolation', '--wheel-dir', str(wheels), str(stage)]
            result = subprocess.run(command, cwd=work, capture_output=True)
            if result.returncode:
                raise RuntimeError('ordinary offline wheel build failed:\n'
                                   + (result.stdout + result.stderr).decode(errors='replace'))
            path, = wheels.glob('*.whl')
        _check_wheel(path, sources)
        _cache[key] = (path, sha256(path.read_bytes()).hexdigest())
        return path


# Inject into isolated installed-Python probes, which deliberately have no tests on sys.path.
VM_EXECUTION_ROUTES = """
def compare_vm_routes(collect):
    import os
    from unittest.mock import patch
    from hepta import hia_default_native as default, hia_program_runtime as vm

    factory = getattr(default, 'default_reference_graph', None)
    projector = factory() if factory is not None else None
    if projector is None:
        return collect(True)
    # Observe the unrestricted public call and its existing operation-level route.
    with patch.object(vm._Machine, 'invoke', side_effect=AssertionError('installed graph used host dispatch')):
        graph_reports = collect(False)
    selector, _ = default.GRAPH_OWNER
    manifest = projector._default_package_binding.selections[selector]
    with patch.dict(os.environ, {selector: str(manifest)}):
        operation_reports = collect(True)
    assert operation_reports == graph_reports
    return graph_reports
"""


def reference_build_settings():
    """Select the hosted API QA profile only for an explicitly requested build."""
    return ('--config-settings', 'hia.reference-wheel=true')


def reference_fixture_environment(environment=None):
    """Carry exactly the three verified packaging inputs into a reference child."""
    environment = os.environ if environment is None else environment
    path = environment.get('HEPTA_HIA_TEST_DISTRIBUTION_WHEEL')
    digest = environment.get('HEPTA_HIA_TEST_DISTRIBUTION_SHA256')
    if (path is None) != (digest is None):
        raise ValueError('a reference fixture requires its path and SHA-256 together')
    if digest is not None and (len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest)):
        raise ValueError('a reference fixture requires a lowercase full SHA-256')
    names = ('HEPTA_HIA_TEST_PACKAGING_PYTHON',
             'HEPTA_HIA_TEST_DISTRIBUTION_WHEEL',
             'HEPTA_HIA_TEST_DISTRIBUTION_SHA256')
    return {name: environment[name] for name in names if name in environment}


def clean_reference_environment(environment=None):
    """Preserve packaging inputs without forwarding native provider selectors."""
    environment = os.environ if environment is None else environment
    return {**{name: value for name, value in environment.items()
               if name not in ('PYTHONPATH', 'PYTHONHOME') and not name.startswith('HEPTA_HIA_')},
            **reference_fixture_environment(environment)}


_reference_cache = {}


def reference_wheel(source, python=None):
    """Build or admit a source-bound reference wheel in a distinct cache domain."""
    from tools.build_hia_reference_release import verify_reference_wheel
    from tools.build_hia_default_release import source_identity

    source = Path(source)
    selected = reference_fixture_environment()
    python = python or selected.get('HEPTA_HIA_TEST_PACKAGING_PYTHON', sys.executable)
    sources = _sources()
    if source != ROOT:
        for name, digest in sources.items():
            path = source / name
            if path.exists() and (not path.is_file() or path.is_symlink()
                                  or sha256(path.read_bytes()).hexdigest() != digest):
                raise ValueError('reference fixture staged different cold source: ' + name)
    supplied = selected.get('HEPTA_HIA_TEST_DISTRIBUTION_WHEEL')
    digest = selected.get('HEPTA_HIA_TEST_DISTRIBUTION_SHA256')
    key = (str(python), source_identity(sources), supplied, digest)
    with _lock:
        if key in _reference_cache:
            path, prior = _reference_cache[key]
            if sha256(path.read_bytes()).hexdigest() != prior:
                raise ValueError('the verified reference wheel changed')
            verify_reference_wheel(path, sources)
            return path
        temporary = TemporaryDirectory(prefix='hia-reference-distribution-')
        atexit.register(temporary.cleanup)
        work = Path(temporary.name)
        if supplied is not None:
            original = Path(supplied).resolve(strict=True)
            raw = original.read_bytes()
            if sha256(raw).hexdigest() != digest:
                raise ValueError('the supplied reference wheel has the wrong SHA-256')
            path = work / original.name
            path.write_bytes(raw)
            path.chmod(0o400)
        else:
            stage = work / 'source'
            stage.mkdir()
            from tools.hia_native_sdist import stage_source_snapshot
            stage_source_snapshot(stage, ROOT)
            wheels = work / 'wheels'
            wheels.mkdir()
            command = [str(python), '-B', '-m', 'pip', 'wheel', '--no-index', '--no-deps',
                       '--no-build-isolation', *reference_build_settings(),
                       '--wheel-dir', str(wheels), str(stage)]
            result = subprocess.run(command, cwd=work, env=clean_reference_environment(),
                                    capture_output=True)
            if result.returncode:
                raise RuntimeError('explicit reference wheel build failed:\n'
                                   + (result.stdout + result.stderr).decode(errors='replace'))
            path, = wheels.glob('*.whl')
        verify_reference_wheel(path, sources)
        _check_wheel(path, sources, reference=True)
        _reference_cache[key] = (path, sha256(path.read_bytes()).hexdigest())
        return path


# Keep the callable name used by byte-frozen historical test bodies. It names
# the explicit reference distribution here, never the default pip product.
ordinary_wheel = reference_wheel
