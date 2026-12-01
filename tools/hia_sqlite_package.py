"""Construct default SQLite wheel members before the original RECORD/ZIP owner.

Native programs must belong to the actual native cold map. Python orchestration,
the fixed assembly transport, catalog and package inputs retain their explicit
source classifications; no prior development component is relabelled.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from hepta.hia_sqlite_default import (
    PACKAGE_SCHEMA, BUILD_SCHEMA, BUILD_STATUS, TARGET, DIRECTORY,
    BUNDLE_RESOURCE, CONNECTION_RESOURCE, COMPILER_RESOURCE, COLD_RESOURCE,
    IMAGE_LABELS, ROLE_SOURCES, ROLE_SCHEMAS, resource_names, source_names,
)
from tools.hia_native_package_custody import (
    NativePackageSourceCustody, verify_package_build_inputs,
)
from tools.build_hia_sqlite_connection import build as build_connection
from tools.build_hia_source_build import _check_pack_output
from tools.qualify_hia_selfhost import compile_stage

ROOT = Path(__file__).resolve().parents[1]
SELF = Path(__file__).absolute()
SELF_BYTES = SELF.read_bytes()


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'),
                       ensure_ascii=False, allow_nan=False) + '\n').encode()


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _require(value, message):
    if not value:
        raise ValueError(message)


def system_sqlite_library():
    """Select the concrete x86-64 system dependency, then let the builder pin it."""
    command = ['/usr/sbin/ldconfig', '-p']
    done = subprocess.run(command, capture_output=True, timeout=30)
    _require(done.returncode == 0, 'cannot read the system SQLite dependency inventory')
    import re
    paths = []
    for line in done.stdout.decode('utf-8').splitlines():
        match = re.fullmatch(r'\s*libsqlite3\.so\.0\s+\(([^)]*)\)\s*=>\s*(\S+)\s*', line)
        if match and 'x86-64' in match[1]:
            paths.append(Path(match[2]).resolve(strict=True))
    paths = sorted(set(paths))
    _require(len(paths) == 1, 'one exact x86-64 system SQLite dependency is required')
    return paths[0], {'argv': command, 'stdout': done.stdout, 'stderr': done.stderr}


@dataclass
class SqlitePackageMembers:
    members: dict
    inputs: dict
    custody: NativePackageSourceCustody
    captured: dict
    compiler: Path
    compiler_bytes: bytes
    cold_report: Path
    cold_bytes: bytes
    native_sources: dict
    report: dict

    def verify_unchanged(self):
        verify_package_build_inputs(self.custody, root=ROOT,
            compiler_bytes=self.compiler_bytes, cold_bytes=self.cold_bytes,
            sources=self.native_sources, captured=self.captured)
        _require(self.compiler.read_bytes() == self.compiler_bytes
                 and self.cold_report.read_bytes() == self.cold_bytes,
                 'SQLite package compiler or cold source changed')
        _require(all(path.read_bytes() == raw for path, raw in self.inputs.items()),
                 'SQLite package construction output changed')
        _require(SELF.read_bytes() == SELF_BYTES, 'executed SQLite package author changed')


def stage_native_members(output, compiler, cold_report, sources, files, *,
                         package_custody, sqlite_library=None):
    _require(type(package_custody) is NativePackageSourceCustody,
             'SQLite default requires actual native and Git package custody')
    output, compiler, cold_report = map(Path, (output, compiler, cold_report))
    compiler_raw, cold_raw = compiler.read_bytes(), cold_report.read_bytes()
    package_custody.verify_context(ROOT, compiler_raw, cold_raw, sources)
    names = source_names()
    captured = {name: (ROOT / name).read_bytes() for name in names}
    _require(captured['tools/hia_sqlite_package.py'] == SELF_BYTES,
             'SQLite package author differs from its executed bytes')
    verify_package_build_inputs(package_custody, root=ROOT,
        compiler_bytes=compiler_raw, cold_bytes=cold_raw, sources=sources, captured=captured)
    output.mkdir(mode=0o700)
    selection = None
    if sqlite_library is None:
        sqlite_library, selection = system_sqlite_library()
        for name in ('stdout', 'stderr'):
            (output / ('sqlite-dependency.' + name)).write_bytes(selection[name])
    manifest_path = build_connection(output / 'connection', compiler, cold_report,
        sqlite_library=sqlite_library, package_custody=package_custody)
    manifest_raw = manifest_path.read_bytes()
    metadata = json.loads(manifest_raw)
    _require(metadata.get('schema') == BUILD_SCHEMA and metadata.get('status') == BUILD_STATUS,
             'SQLite default construction returned another source domain')
    members = {
        'hepta/' + CONNECTION_RESOURCE: manifest_raw,
        'hepta/' + COMPILER_RESOURCE: compiler_raw,
        'hepta/' + COLD_RESOURCE: cold_raw,
    }
    inputs = {manifest_path: manifest_raw}
    binary = manifest_path.parent / metadata['executable_path']
    body = binary.read_bytes()
    _require(pin(body) == {'bytes': metadata['executable_bytes'],
                          'sha256': metadata['executable_sha256']},
             'SQLite package executable changed')
    inputs[binary] = body
    members['hepta/' + DIRECTORY + '/connection/hia-sqlite-connection'] = body
    _require(set(metadata['images']) == set(IMAGE_LABELS),
             'SQLite package has another native component inventory')
    for label in IMAGE_LABELS:
        image_path = manifest_path.parent / (label + '.image')
        body = image_path.read_bytes()
        _require(metadata['images'][label] == {'path': image_path.name, **pin(body)},
                 'SQLite package compiled image differs: ' + label)
        inputs[image_path] = body
        members['hepta/' + DIRECTORY + '/connection/' + image_path.name] = body
    role_receipts = {}
    for role, name in ROLE_SOURCES.items():
        _require(sources.get(name) == sha256(captured[name]).hexdigest(),
                 'SQLite control source is outside the actual native cold')
        directory = output / role
        directory.mkdir(mode=0o700)
        image, receipt = compile_stage(directory, role, compiler, captured[name])
        raw = image.read_bytes()
        full = (directory / (role + '.output.bin')).read_bytes()
        packed = _check_pack_output(receipt, full, artifact=compiler_raw, source=captured[name])
        _require(packed == raw, 'SQLite control image does not match its native compiler receipt')
        manifest = {
            'schema': ROLE_SCHEMAS[role], 'source_sha256': sha256(captured[name]).hexdigest(),
            'image_path': 'image.bin', 'image_sha256': sha256(raw).hexdigest(),
            'compiler_sha256': sha256(compiler_raw).hexdigest(),
        }
        manifest_name = directory / 'manifest.json'
        manifest_name.write_bytes(encoded(manifest))
        inputs.update({image: raw, manifest_name: encoded(manifest)})
        members['hepta/' + DIRECTORY + '/' + role + '/manifest.json'] = encoded(manifest)
        members['hepta/' + DIRECTORY + '/' + role + '/image.bin'] = raw
        role_receipts[role] = receipt
    _require({name.removeprefix('hepta/') for name in members} == set(resource_names()),
             'SQLite package product inventory differs')
    for name, raw in captured.items():
        destination = 'hepta/_data/' + name
        if destination in files:
            _require(files[destination] == raw, 'SQLite source resource has another package copy')
        members[destination] = raw
        if name.startswith('hepta/') and name.endswith('.py'):
            _require(files.get(name) == raw, 'SQLite ordinary module differs from captured source')
    custody = package_custody.receipt
    bundle = {
        'schema': PACKAGE_SCHEMA, 'target': TARGET, 'scope': 'NATIVE_COLD_AND_GIT_PACKAGE',
        **{name: custody[name] for name in (
            'compiler_sha256', 'cold_report_sha256', 'cold_source_head',
            'host_source_head', 'host_source_tree')},
        'resources': {name: pin(members['hepta/' + name]) for name in resource_names()},
        'sources': {name: pin(raw) for name, raw in sorted(captured.items())},
        'host_package_is_native_qualified': False, 'whole_native_delivery_qualified': False,
    }
    members['hepta/' + BUNDLE_RESOURCE] = encoded(bundle)
    report = {
        'schema': 'hepta.hia.sqlite-default-package-build.v1',
        'bundle_sha256': sha256(encoded(bundle)).hexdigest(),
        'members': {name: pin(raw) for name, raw in sorted(members.items())},
        'native_control_receipts': role_receipts,
        'native_component_sources': {name: sources[name] for name in
            (*ROLE_SOURCES.values(), *metadata['runtime_source_sha256'])},
        'system_sqlite_external_dependency': True,
        'host_package_is_native_qualified': False,
        'installed_default_qualification_completed': False,
        'whole_native_delivery_qualified': False,
    }
    (output / 'package-build.json').write_bytes(encoded(report))
    inputs[output / 'package-build.json'] = encoded(report)
    result = SqlitePackageMembers(members, inputs, package_custody, captured,
        compiler, compiler_raw, cold_report, cold_raw, sources, report)
    result.verify_unchanged()
    return result
