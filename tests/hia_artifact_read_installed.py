"""Admit an official current default wheel for the ArtifactRead installed gate.

Construction is a separate prerequisite.  The original installed child keeps
its empty PATH and its 30-second budget, and receives no native-build selector.
This helper never accepts the explicit reference wheel or a development pin.
It does not manufacture native resources or award a whole-release qualification.
"""
from __future__ import annotations

from contextlib import contextmanager
from hashlib import sha256
import io
import json
import os
from pathlib import Path, PurePosixPath
import stat
import zipfile


WHEEL_ENV = 'HEPTA_HIA_TEST_NATIVE_DISTRIBUTION_WHEEL'
SHA_ENV = 'HEPTA_HIA_TEST_NATIVE_DISTRIBUTION_SHA256'


def _physical(path):
    path = Path(path).absolute()
    parent = os.open(path.anchor, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    descriptor = None
    try:
        for part in path.parts[1:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                            dir_fd=parent)
            os.close(parent); parent = child
        descriptor = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                             dir_fd=parent)
        before = os.fstat(descriptor)
        if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                or before.st_mode & (stat.S_ISUID | stat.S_ISGID | stat.S_ISVTX)):
            raise ValueError('native wheel input is not an ordinary single-link file')
        with os.fdopen(descriptor, 'rb') as stream:
            descriptor = None
            raw = stream.read(before.st_size + 1)
            after = os.fstat(stream.fileno())
        def identity(value):
            return (value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
                    value.st_size, value.st_mtime_ns, value.st_ctime_ns)
        if len(raw) != before.st_size or identity(before) != identity(after):
            raise ValueError('native wheel input changed during its physical read')
        return raw, stat.S_IMODE(before.st_mode)
    finally:
        if descriptor is not None:
            os.close(descriptor)
        os.close(parent)


_EXECUTED_PATH = Path(__file__).absolute()
_EXECUTED_RECORD = _physical(_EXECUTED_PATH)


def _executed():
    if (Path(__file__).absolute() != _EXECUTED_PATH
            or _physical(_EXECUTED_PATH) != _EXECUTED_RECORD):
        raise ValueError('executing native-wheel fixture changed')


def _json(raw):
    def pairs(values):
        result = {}
        for key, value in values:
            if key in result:
                raise ValueError('duplicate native-wheel JSON key')
            result[key] = value
        return result
    def invalid(value):
        raise ValueError('invalid native-wheel JSON constant: ' + value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)


def _pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _members(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        entries = archive.infolist()
        names = [entry.filename for entry in entries]
        if not names or len(names) != len(set(names)):
            raise ValueError('native wheel has an empty or repeated member inventory')
        result = {}
        for entry in entries:
            name = entry.filename
            parts = PurePosixPath(name).parts
            mode = entry.external_attr >> 16
            if (not parts or PurePosixPath(name).is_absolute() or '\\' in name
                    or any(part in ('', '.', '..') for part in name.split('/'))
                    or entry.is_dir() or stat.S_IFMT(mode) not in (0, stat.S_IFREG)
                    or mode & (stat.S_ISUID | stat.S_ISGID | stat.S_ISVTX)):
                raise ValueError('native wheel member is not an ordinary relative file')
            result[name] = archive.read(entry)
        return result


def _verify_members(members, build, sources, captured):
    from hepta import hia_default_native as default
    from tools.build_hia_default_release import PACKAGE_DIRECTORY, PIN_FILE, SCHEMA, source_identity

    if any(name.endswith('.dist-info/hia-reference-profile.json') for name in members):
        raise ValueError('an explicit reference wheel cannot supply the default native gate')
    provenance = _json(members[PACKAGE_DIRECTORY + '/provenance.json'])
    pin_raw = members['hepta/' + default.PIN_RESOURCE]
    value = _json(pin_raw)
    if (type(value) is not list or len(value) < 21 or any(type(x) is not str for x in value)
            or value[:3] != [default.PIN_SCHEMA, default.TARGET, default.BUNDLE_RESOURCE]
            or value[4] != default.SCOPES[0] or pin_raw != default.render_pin_data(value)
            or any(len(value[i]) != 64 or any(c not in '0123456789abcdef' for c in value[i])
                   for i in (3, 5, *range(6, len(value))))):
        raise ValueError('the complete current native-build default package pin is required')
    actual_members = {name: sha256(raw).hexdigest() for name, raw in members.items()}
    if (build.get('schema') != SCHEMA or build.get('scope') != default.SCOPES[0]
            or build.get('target') != default.TARGET or build.get('source_manifest') != sources
            or build.get('source_identity_sha256') != source_identity(sources)
            or build.get('members') != actual_members or build.get('pin') != value
            or build.get('matching_source_cold_component') is not True
            or build.get('public_cli_entry') != 'native-elf'):
        raise ValueError('the actual default wheel differs from its current build receipt')
    if (provenance.get('schema') != 'hepta.hia.default-native-package-provenance.v1'
            or provenance.get('scope') != default.SCOPES[0]
            or provenance.get('target') != default.TARGET
            or provenance.get('source_manifest') != sources
            or provenance.get('source_identity_sha256') != source_identity(sources)
            or provenance.get('runtime_source_transformations') != {}
            or provenance.get('derived_pin_resource') != 'hepta/' + default.PIN_RESOURCE
            or provenance.get('derived_pin_sha256') != sha256(pin_raw).hexdigest()
            or provenance.get('pin_template_sha256') != sha256(captured[PIN_FILE]).hexdigest()
            or members[PIN_FILE] != captured[PIN_FILE] or captured[PIN_FILE] != default.render_pin(None)):
        raise ValueError('the current native wheel has another source or package profile')
    cold = members[PACKAGE_DIRECTORY + '/cold-report.json']
    component = members[PACKAGE_DIRECTORY + '/component-build.json']
    for key, expected in (
            ('cold_report_sha256', sha256(cold).hexdigest()),
            ('default_bundle_sha256', value[3]),
            ('compiler_sha256', build['compiler_sha256'])):
        if build.get(key) != expected or provenance.get(key) != expected:
            raise ValueError('the native wheel and original construction inputs differ: ' + key)
    if provenance.get('component_build_sha256') != sha256(component).hexdigest():
        raise ValueError('the native wheel component receipt changed')
    for name, raw in captured.items():
        target = name if name.startswith('hepta/') else 'hepta/_data/' + name
        if target in members and members[target] != raw:
            raise ValueError('installed package source differs from its physical input: ' + name)
    for name, raw in captured.items():
        if name.startswith('hepta/') and name.endswith('.py') and members.get(name) != raw:
            raise ValueError('the default wheel omitted a current Python QA interface: ' + name)
    scripts = [name for name in members if name.endswith('.data/scripts/hia')]
    if len(scripts) != 1 or not members[scripts[0]].startswith(b'\x7fELF'):
        raise ValueError('the default wheel lacks its actual native public executable')
    return tuple(value)


@contextmanager
def native_default_wheel(root, staged_source, directory):
    """Yield a held complete wheel; all inputs are read again after the child."""
    _executed()
    root, staged_source, directory = map(lambda p: Path(p).absolute(),
                                         (root, staged_source, directory))
    if root != _EXECUTED_PATH.parents[1]:
        raise ValueError('the native-wheel reader is outside the declared current source')
    selected, digest = os.environ.get(WHEEL_ENV), os.environ.get(SHA_ENV)
    if (not selected or type(digest) is not str or len(digest) != 64
            or any(c not in '0123456789abcdef' for c in digest)):
        raise ValueError('a separately built current default wheel and its full SHA-256 are required')
    from tests.hia_component_install_fixture import _snapshot, _verify_snapshot
    from tools.build_hia_json_preflight import current_sources
    from hepta import hia_default_native as default

    snapshot = _snapshot(root, ('tests/hia_artifact_read_installed.py',
                                'tests/test_hia_artifact_read_native.py'))
    source_records = {name: _physical(root / name) for name in snapshot['captured']}
    if any(record[0] != snapshot['captured'][name] for name, record in source_records.items()):
        raise ValueError('the current source changed during fixture capture')
    sources = current_sources()
    staged_records = {}
    for name, record in source_records.items():
        path = staged_source / name
        if path.exists() or path.is_symlink():
            staged_records[name] = _physical(path)
            if staged_records[name][0] != record[0]:
                raise ValueError('the original packaging fixture staged another source: ' + name)
    origin = Path(selected).absolute()
    wheel_record = _physical(origin)
    if sha256(wheel_record[0]).hexdigest() != digest:
        raise ValueError('the supplied current default wheel has another SHA-256')
    build_path = origin.parent / 'build.json'
    build_record = _physical(build_path)
    build = _json(build_record[0])
    if build.get('wheel_sha256') != digest:
        raise ValueError('the native wheel differs from its actual build receipt')
    members = _members(wheel_record[0])
    value = _verify_members(members, build, sources, snapshot['captured'])
    directory.mkdir(mode=0o700, exist_ok=False)
    held = directory / origin.name
    held.write_bytes(wheel_record[0]); held.chmod(0o400)
    inspection = directory / 'resources'
    for name, raw in members.items():
        if name.startswith('hepta/_data/'):
            path = inspection / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw); path.chmod(0o400)
    default._verify_data_resources(inspection / 'hepta', value)
    inspection_records = {name: _physical(inspection / name) for name in members
                          if name.startswith('hepta/_data/')}
    proof = {'scope': 'CURRENT_DEFAULT_WHEEL_ARTIFACT_READ_INPUTS',
             'wheel': _pin(wheel_record[0]), 'build_receipt': _pin(build_record[0]),
             'source_head': snapshot['custody']['source_head'],
             'source_tree': snapshot['custody']['source_tree'],
             'pin_fields': len(value), 'native_build_bundle_sha256': value[20],
             'native_build_selector_forwarded_to_child': False,
             'whole_native_distribution_qualified': False,
             'source_bytes_modes_stable': False}

    def verify():
        _executed()
        if (os.environ.get(WHEEL_ENV), os.environ.get(SHA_ENV)) != (selected, digest):
            raise ValueError('the selected native wheel changed during the gate')
        if current_sources() != sources:
            raise ValueError('the native wheel current source contract changed')
        _verify_snapshot(snapshot)
        default._verify_data_resources(inspection / 'hepta', value)
        for name, record in source_records.items():
            if _physical(root / name) != record:
                raise ValueError('a current package source changed at the final read: ' + name)
        for name, record in staged_records.items():
            if _physical(staged_source / name) != record:
                raise ValueError('an original staged source changed: ' + name)
        for name, record in inspection_records.items():
            if _physical(inspection / name) != record:
                raise ValueError('a held native package resource changed: ' + name)
        if (_physical(origin) != wheel_record or _physical(build_path) != build_record
                or _physical(held) != (wheel_record[0], 0o400)):
            raise ValueError('a current native wheel or construction receipt changed')
        _executed()

    verify()
    try:
        yield held, proof
    finally:
        try:
            verify()
        except BaseException:
            proof['source_bytes_modes_stable'] = False
            raise
        else:
            proof['source_bytes_modes_stable'] = True
