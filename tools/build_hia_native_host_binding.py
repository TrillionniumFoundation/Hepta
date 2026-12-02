"""Build the explicit hia-core native record host-binding wheel profile.

Strict construction consumes the existing source-matching cold admission. The
explicit development constructor supports component qualification while that
separate full cold generation is pending; the public PEP 517 hook never selects
development construction. Neither path changes the default command wheel or
the unchanged reference distribution.
"""
from __future__ import annotations

import argparse
import ast
import base64
import csv
import dataclasses
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import stat
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = 'hepta.native-record-host-binding-profile.v1'
MODULE = 'hepta/hia_program.py'
CLASS_SHA = 'f856aa2f9509c1cc8f2e8286d79c00a98a7625af578b6d316714148dc156efef'
SOURCE = 'examples/hia_bootstrap/verified_record.hepta'
DATA = 'hepta/_data/native/record-host-binding/'
PROFILE_MEMBER = DATA + 'profile.json'
SOURCE_INPUTS = (
    'pyproject.toml', 'tools/hia_wheel_backend.py',
    'tools/build_hia_native_host_binding.py', 'tools/qualify_hia_verified_record_build.py',
    'tools/qualify_hia_selfhost.py', 'tools/hia_selfhost_child.py',
    'tools/generate_hia_verified_record.py', 'tools/generate_hia_verified_record_payload.py',
    'tools/hia_verified_record_state_source.py', 'tools/hia_verified_record_report_source.py',
    'tools/hia_verified_record_replace_source.py', 'tools/hia_verified_record_generator_source.py',
    'hepta/native/verified_record_mechanical.c', SOURCE,
)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False) + '\n').encode()


def unique_profile_items(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError('duplicate host-binding profile key')
        result[key] = value
    return result


def selected(config_settings=None):
    settings = {} if config_settings is None else config_settings
    if not isinstance(settings, dict):
        raise ValueError('build settings must be a mapping')
    def boolean(name):
        if name not in settings:
            return False
        value = settings[name]
        if isinstance(value, list) and len(value) == 1:
            value = value[0]
        if type(value) is not str or value not in ('true', 'false'):
            raise ValueError(name + ' must be exactly true or false')
        return value == 'true'
    host = boolean('hia.host-binding')
    if host and boolean('hia.reference-wheel'):
        raise ValueError('host-binding and reference wheel profiles are mutually exclusive')
    return host


def metadata():
    project = tomllib.loads((ROOT / 'pyproject.toml').read_text())['project']
    if project['name'] != 'hia-core' or not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', project['version']):
        raise ValueError('unexpected product metadata')
    if (sys.implementation.name != 'cpython' or sys.version_info[:2] not in ((3, 11), (3, 12), (3, 13), (3, 14))
            or platform.system() != 'Linux' or platform.machine().lower() not in ('x86_64', 'amd64')
            or sysconfig.get_config_var('Py_GIL_DISABLED')):
        raise ValueError('host-binding profile requires GIL CPython 3.11 through 3.14 on Linux x86-64')
    soabi = sysconfig.get_config_var('SOABI')
    abi = re.fullmatch(r'cpython-([0-9]+[a-z]*)-x86_64-linux-gnu', soabi or '')
    if abi is None:
        raise ValueError('unsupported full CPython ABI tag')
    tag = f'cp{sys.version_info.major}{sys.version_info.minor}-cp{abi.group(1)}-linux_x86_64'
    distribution = f'hia_core-{project["version"]}.dist-info'
    dependencies = []
    for dependency in project.get('dependencies', []):
        if type(dependency) is not str or any(character in dependency for character in '\r\n\0'):
            raise ValueError('invalid project dependency metadata')
        dependencies.append('Requires-Dist: ' + dependency + '\n')
    for extra, requirements in sorted(project.get('optional-dependencies', {}).items()):
        if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', extra):
            raise ValueError('optional dependency names must be normalized')
        dependencies.append('Provides-Extra: ' + extra + '\n')
        for dependency in requirements:
            if type(dependency) is not str or any(character in dependency for character in '\r\n\0'):
                raise ValueError('invalid optional dependency metadata')
            requirement, separator, marker = dependency.partition(';')
            condition = ('(' + marker.strip() + ') and ') if separator else ''
            dependencies.append('Requires-Dist: ' + requirement.strip() + '; ' + condition
                                + 'extra == "' + extra + '"\n')
    files = {
        distribution + '/METADATA': (
            'Metadata-Version: 2.3\nName: hia-core\nVersion: ' + project['version'] + '\n'
            'Summary: Explicit native HIA record host binding with retained providers\n'
            'Requires-Python: ' + project['requires-python'] + '\n'
            + ''.join(dependencies) + 'X-HIA-Profile: native-record-host-binding-v1\n\n'
        ).encode(),
        distribution + '/WHEEL': ('Wheel-Version: 1.0\nGenerator: hia-native-host-binding-v1\n'
                                 'Root-Is-Purelib: false\nTag: ' + tag + '\n').encode(),
    }
    return project['version'], distribution, tag, files


def prepare_metadata(directory):
    _, distribution, _, files = metadata()
    destination = Path(directory).resolve() / distribution
    destination.mkdir(mode=0o700, exist_ok=False)
    for name, raw in files.items():
        (destination / PurePosixPath(name).name).write_bytes(raw)
    return distribution


def validate_metadata(directory):
    if directory is None:
        return
    _, distribution, _, files = metadata()
    supplied = Path(directory).resolve(strict=True)
    if supplied.name != distribution:
        supplied = supplied / distribution
    entries = list(supplied.iterdir())
    if any(not path.is_file() or path.is_symlink() for path in entries):
        raise ValueError('prepared host-binding metadata contains a non-file member')
    actual = {path.name: path.read_bytes() for path in entries}
    if actual != {PurePosixPath(name).name: raw for name, raw in files.items()}:
        raise ValueError('prepared host-binding metadata differs')


def source_inputs():
    names = set(SOURCE_INPUTS)
    names.update(path.relative_to(ROOT).as_posix() for path in (ROOT / 'hepta').rglob('*.py'))
    result = {}
    for name in sorted(names):
        path = ROOT / name
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(ROOT):
            raise ValueError('host-binding source must be a physical in-tree file: ' + name)
        result[name] = path.read_bytes()
    return result


def transform_record_source(raw):
    tree = ast.parse(raw)
    matches = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'VerifiedProgram']
    if len(matches) != 1:
        raise ValueError('host binding requires exactly one original record class')
    record = matches[0]
    first = min(record.lineno, *(node.lineno for node in record.decorator_list)) - 1
    lines = raw.splitlines(keepends=True)
    original = b''.join(lines[first:record.end_lineno])
    if pin(original)['sha256'] != CLASS_SHA:
        raise ValueError('original record class differs from the qualified implementation')
    replacement = (b'from .hia_record_host_binding import bind_record as _bind_record_host\n'
                   b'_record_native = _bind_record_host(globals(), _decode.__builtins__)\n'
                   b'VerifiedProgram = _record_native.VerifiedProgram\n')
    changed = b''.join(lines[:first]) + replacement + b''.join(lines[record.end_lineno:])
    if any(isinstance(node, ast.ClassDef) and node.name == 'VerifiedProgram' for node in ast.walk(ast.parse(changed))):
        raise ValueError('old record class survived host binding')
    return changed, {'kind': 'qualified-record-class-to-native-binding.v1', 'class_source': pin(original),
                     'original_module': pin(raw), 'installed_module': pin(changed),
                     'original_line_start': first + 1, 'original_line_end': record.end_lineno}


def committed_inputs(captured):
    head = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip()
    for name, raw in captured.items():
        expected = subprocess.check_output(['git', '-C', str(ROOT), 'show', head + ':' + name])
        if raw != expected:
            raise ValueError('strict host-binding source differs from its committed generation: ' + name)
    return head


def record_bytes(files, distribution):
    stream = io.StringIO(newline='')
    writer = csv.writer(stream, lineterminator='\n')
    for name in sorted(files):
        raw = files[name]
        digest = base64.urlsafe_b64encode(hashlib.sha256(raw).digest()).rstrip(b'=').decode()
        writer.writerow((name, 'sha256=' + digest, str(len(raw))))
    writer.writerow((distribution + '/RECORD', '', ''))
    return stream.getvalue().encode()


def write_wheel(destination, files, distribution, extension_name):
    members = {**files, distribution + '/RECORD': record_bytes(files, distribution)}
    with zipfile.ZipFile(destination, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(members):
            entry = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = (stat.S_IFREG | (0o755 if name == extension_name else 0o644)) << 16
            archive.writestr(entry, members[name])


def verify_wheel(path, *, captured=None, expected_profile=None):
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError('duplicate host-binding wheel member')
        members = {}
        modes = {}
        for entry in archive.infolist():
            name = entry.filename
            member = PurePosixPath(name)
            if (member.is_absolute() or '..' in member.parts or '\\' in name or member.as_posix() != name
                    or entry.is_dir() or entry.flag_bits & 1 or entry.file_size > 16 << 20):
                raise ValueError('invalid host-binding archive member')
            mode = entry.external_attr >> 16
            if not stat.S_ISREG(mode):
                raise ValueError('host-binding member is not an ordinary file')
            members[name] = archive.read(entry)
            modes[name] = stat.S_IMODE(mode)
    version, distribution, tag, metadata_files = metadata()
    profile = json.loads(members[PROFILE_MEMBER], object_pairs_hook=unique_profile_items)
    if expected_profile is not None and profile != expected_profile:
        raise ValueError('host-binding profile differs from build receipt')
    if (profile.get('schema') != SCHEMA or profile.get('scope') != 'NATIVE_RECORD_WITH_RETAINED_HOST_PROVIDERS'
            or profile.get('whole_native_delivery_qualified') is not False
            or profile.get('default_command_distribution_modified') is not False
            or profile.get('original_reference_distribution_modified') is not False):
        raise ValueError('host-binding wheel scope differs')
    expected_names = set(profile['installed_providers']) | {value['name'] for value in profile['artifacts'].values()}
    expected_names |= set(metadata_files) | {PROFILE_MEMBER, distribution + '/RECORD'}
    if set(members) != expected_names:
        raise ValueError('host-binding wheel inventory differs')
    binary = profile['artifacts']['extension']['name']
    for name, mode in modes.items():
        if mode != (0o755 if name == binary else 0o644):
            raise ValueError('host-binding wheel member mode differs')
    for name, expected in profile['installed_providers'].items():
        if pin(members[name]) != expected:
            raise ValueError('host provider differs from profile: ' + name)
    for artifact in profile['artifacts'].values():
        if pin(members[artifact['name']]) != artifact['pin']:
            raise ValueError('native host-binding artifact differs')
    for name, raw in metadata_files.items():
        if members[name] != raw:
            raise ValueError('host-binding metadata differs')
    expected_record = record_bytes({name: raw for name, raw in members.items() if name != distribution + '/RECORD'}, distribution)
    if members[distribution + '/RECORD'] != expected_record:
        raise ValueError('host-binding wheel RECORD differs')
    build_tag = '1hiahostbindingdev' if profile['development_candidate'] else '1hiahostbinding'
    if Path(path).name != f'hia_core-{version}-{build_tag}-{tag}.whl':
        raise ValueError('host-binding filename or full ABI tag differs')
    if captured is not None:
        transformed, transformation = transform_record_source(captured[MODULE])
        for name, raw in captured.items():
            if name.startswith('hepta/') and name.endswith('.py'):
                if members.get(name) != (transformed if name == MODULE else raw):
                    raise ValueError('source provider changed outside the qualified record transform')
        if profile['runtime_source_transformations'] != {MODULE: transformation}:
            raise ValueError('host-binding transformation provenance differs')
    return {'passed': True, 'member_count': len(members), 'members': {name: pin(raw) for name, raw in sorted(members.items())},
            'modes': modes, 'record_rows': len(members), 'profile': profile, 'wheel': pin(Path(path).read_bytes())}


def build(output, compiler, cold_report=None, *, development=False, cc=None):
    if type(development) is not bool or development == (cold_report is not None):
        raise ValueError('choose a matching cold report or explicit development construction')
    output, compiler = Path(output).absolute(), Path(compiler).resolve(strict=True)
    if output == ROOT or output.is_relative_to(ROOT):
        raise ValueError('host-binding output must be outside the source tree')
    captured = source_inputs()
    compiler_bytes = compiler.read_bytes()
    cold_bytes = None if development else Path(cold_report).resolve(strict=True).read_bytes()
    source_generation = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip()
    shared_name, shared_directory = (sysconfig.get_config_var(name) for name in ('LDLIBRARY', 'LIBDIR'))
    if not shared_name or not shared_directory:
        raise ValueError('host runtime shared-library configuration is absent')
    shared_runtime = (Path(shared_directory) / shared_name).resolve(strict=True)
    shared_runtime_bytes = shared_runtime.read_bytes()
    cold_sources = None
    if not development:
        from tools.build_hia_json_preflight import admit_cold_build
        cold_sources = admit_cold_build(compiler_bytes, cold_bytes)
        if cold_sources.get(SOURCE) != pin(captured[SOURCE])['sha256']:
            raise ValueError('native record HIA source is absent from the matching cold source authority')
        source_generation = committed_inputs(captured)
    transformed, transformation = transform_record_source(captured[MODULE])
    version, distribution, tag, files = metadata()
    output.mkdir(mode=0o700, exist_ok=False)
    from tools.qualify_hia_verified_record_build import build as build_record
    extension = build_record(ROOT, compiler, pin(compiler_bytes)['sha256'], output / 'record-build', cc)
    receipt = json.loads((output / 'record-build/build.json').read_text())
    image = output / 'record-build/verified_record.image.bin'
    providers = {name: raw for name, raw in captured.items() if name.startswith('hepta/') and name.endswith('.py')}
    providers[MODULE] = transformed
    extension_name = 'hepta/' + extension.name
    artifacts = {
        'extension': {'name': extension_name, 'pin': pin(extension.read_bytes())},
        'image': {'name': DATA + 'verified_record.image.bin', 'pin': pin(image.read_bytes())},
        'source': {'name': DATA + 'verified_record.hepta', 'pin': pin(captured[SOURCE])},
    }
    profile = {
        'schema': SCHEMA, 'scope': 'NATIVE_RECORD_WITH_RETAINED_HOST_PROVIDERS',
        'development_candidate': development, 'source_generation': source_generation,
        'source_inputs': {name: pin(raw) for name, raw in captured.items()},
        'installed_providers': {name: pin(raw) for name, raw in sorted(providers.items())},
        'runtime_source_transformations': {MODULE: transformation}, 'artifacts': artifacts,
        'cold_report': None if cold_bytes is None else pin(cold_bytes),
        'cold_sources': cold_sources, 'compiler': pin(compiler_bytes),
        'runtime': {'version': sys.version, 'soabi': sysconfig.get_config_var('SOABI'),
                    'executable': pin(Path(sys.executable).resolve().read_bytes()),
                    'shared_library': pin(shared_runtime_bytes),
                    'shared_library_path': str(shared_runtime),
                    'dataclasses': pin(Path(dataclasses.__file__).resolve().read_bytes()),
                    'compiled_profile': receipt['compiled_host_profile']},
        'mechanical_build': receipt,
        'whole_native_delivery_qualified': False, 'default_command_distribution_modified': False,
        'original_reference_distribution_modified': False,
    }
    files.update(providers)
    files.update({extension_name: extension.read_bytes(), DATA + 'verified_record.image.bin': image.read_bytes(),
                  DATA + 'verified_record.hepta': captured[SOURCE], PROFILE_MEMBER: encoded(profile)})
    build_tag = '1hiahostbindingdev' if development else '1hiahostbinding'
    wheel = output / f'hia_core-{version}-{build_tag}-{tag}.whl'
    write_wheel(wheel, files, distribution, extension_name)
    readback = verify_wheel(wheel, captured=captured, expected_profile=profile)
    if source_inputs() != captured or compiler.read_bytes() != compiler_bytes:
        raise ValueError('host-binding source or compiler changed during construction')
    if cold_bytes is not None:
        if Path(cold_report).read_bytes() != cold_bytes or admit_cold_build(compiler_bytes, cold_bytes) != cold_sources:
            raise ValueError('matching cold admission changed during construction')
        if committed_inputs(captured) != source_generation:
            raise ValueError('strict source generation changed during construction')
    include = Path(receipt['include_root'])
    headers = {str(path.relative_to(include)): pin(path.read_bytes()) for path in sorted(include.rglob('*.h')) if path.is_file()}
    cc_path = Path(shutil.which(receipt['command'][0])).resolve(strict=True)
    if headers != receipt['python_headers'] or pin(cc_path.read_bytes()) != receipt['cc_binary']:
        raise ValueError('compiler or complete Python header inventory changed')
    if (pin(Path(sys.executable).resolve().read_bytes()) != receipt['python_binary']
            or shared_runtime.resolve(strict=True).read_bytes() != shared_runtime_bytes
            or pin(Path(dataclasses.__file__).resolve().read_bytes()) != profile['runtime']['dataclasses']):
        raise ValueError('actual host runtime changed during construction')
    report = {'schema': 'hepta.native-record-host-binding-build.v1', 'passed': True,
              'wheel': {'name': wheel.name, **pin(wheel.read_bytes())}, 'profile': profile, 'archive_readback': readback,
              'source_and_toolchain_unchanged': True, 'installed_public_api_qualified': False,
              'whole_native_delivery_qualified': False}
    (output / 'report.json').write_bytes(encoded(report))
    return wheel


def build_wheel(wheel_directory, config_settings=None, metadata_directory=None):
    if not selected(config_settings):
        raise ValueError('explicit hia.host-binding=true is required')
    validate_metadata(metadata_directory)
    destination = Path(wheel_directory).resolve(strict=True)
    from tools import hia_wheel_backend
    cold_inputs = getattr(hia_wheel_backend, '_select_cold_inputs', None)
    if cold_inputs is None:
        cold_inputs = hia_wheel_backend._cold_inputs
    with TemporaryDirectory(prefix='hia-host-binding-') as temporary:
        work = Path(temporary).resolve()
        compiler, cold_report = cold_inputs(work)
        wheel = build(work / 'release', compiler, cold_report)
        target = destination / wheel.name
        with target.open('xb') as stream:
            stream.write(wheel.read_bytes())
        if target.read_bytes() != wheel.read_bytes():
            raise ValueError('published host-binding wheel differs')
        return wheel.name


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument('--cold-report', type=Path)
    choice.add_argument('--development', action='store_true')
    parser.add_argument('--cc')
    args = parser.parse_args()
    print(build(args.output, args.compiler, args.cold_report, development=args.development, cc=args.cc))
