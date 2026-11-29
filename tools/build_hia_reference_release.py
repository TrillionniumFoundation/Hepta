"""Explicit hosted API QA packaging; never an ordinary native release gate.

The 494aa reference branch included Python APIs and matching HIA components.
This adapter preserves that contract using the current component builder. It
requires a real cold build and an isolated installed-Python manifest execution.
The default builder and its archive remain unchanged.
"""
from __future__ import annotations

import base64
import copy
import csv
from hashlib import sha256
import io
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
EXECUTED_SOURCE = Path(__file__).read_bytes()
SCHEMA = 'hepta.hia.explicit-reference-wheel-profile.v1'
PROFILE = 'hosted-api-with-matching-native-components'
MEMBER = 'hia-reference-profile.json'
BUILD_TAG = '1hiareference'
SOURCE_FILES = (
    'tools/build_hia_reference_release.py',
    'tools/hia_wheel_backend.py',
    'tools/build_hia_default_release.py',
    'tools/hia_native_package_imports.py',
    'tools/hia_native_package_custody.py',
)
REQUIRED_PYTHON = (
    'hepta/hia_agent_worker.py',
    'hepta/hia_agent_contract.py',
    'hepta/hia_agent_store.py',
    'hepta/hia_program_runtime.py',
    'hepta/hia_program_tools.py',
)
PROBE = r"""
import contextlib, hashlib, importlib, importlib.util, io, json, pathlib, sys
from unittest.mock import patch
installed = pathlib.Path(sys.argv[1]).resolve(strict=True)
sys.path.insert(0, str(installed))
expected = installed / 'hepta/hia_agent_worker.py'
spec = importlib.util.find_spec('hepta.hia_agent_worker')
if spec is None or pathlib.Path(spec.origin).resolve(strict=True) != expected:
    raise ValueError('reference probe selected a different installed Worker')
raw = expected.read_bytes()
if hashlib.sha256(raw).hexdigest() != sys.argv[2]:
    raise ValueError('reference probe imported different Worker source')
worker = importlib.import_module('hepta.hia_agent_worker')
captured_raw = io.BytesIO()
captured = io.TextIOWrapper(captured_raw, encoding='utf-8')
with patch.object(worker, '_reference_run', wraps=worker._reference_run) as reference:
    with contextlib.redirect_stdout(captured):
        result = worker.main(['--installation-manifest'])
    if result != 0 or reference.call_count != 1:
        raise ValueError('reference probe did not execute the actual hosted Worker entry')
captured.flush()
manifest = json.loads(captured_raw.getvalue())
if type(manifest) is not dict:
    raise ValueError('reference Worker did not return its real installation manifest')
print(json.dumps({'python_module': str(expected),
                  'python_module_sha256': hashlib.sha256(raw).hexdigest(),
                  'manifest': manifest,
                  'reference_entry': 'hepta.hia_agent_worker._reference_run',
                  'reference_entry_calls': 1}, sort_keys=True, separators=(',', ':')))
"""


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('reference custody requires immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode('utf-8')


def _member_name(name):
    if (type(name) is not str or not name or '\\' in name or '\x00' in name
            or PurePosixPath(name).is_absolute() or '..' in PurePosixPath(name).parts
            or str(PurePosixPath(name)) != name):
        raise ValueError('reference wheel member is not a canonical relative path')
    return name


def _read_archive(path):
    raw = Path(path).read_bytes()
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError('reference wheel has duplicate members')
        infos = {}
        files = {}
        for info in archive.infolist():
            name = _member_name(info.filename)
            if info.is_dir():
                raise ValueError('reference wheel contains an unexpected directory member')
            infos[name] = copy.copy(info)
            files[name] = archive.read(info)
    records = [name for name in files if name.endswith('.dist-info/RECORD')]
    if len(records) != 1:
        raise ValueError('reference wheel requires one distribution RECORD')
    distribution = records[0].removesuffix('/RECORD')
    _verify_record(files, distribution)
    return raw, files, infos, distribution


def _record(files, distribution):
    stream = io.StringIO(newline='')
    writer = csv.writer(stream, lineterminator='\n')
    record = distribution + '/RECORD'
    for name in sorted(set(files) | {record}):
        if name == record:
            writer.writerow((name, '', ''))
        else:
            raw = files[name]
            digest = base64.urlsafe_b64encode(sha256(raw).digest()).rstrip(b'=').decode('ascii')
            writer.writerow((name, 'sha256=' + digest, str(len(raw))))
    return stream.getvalue().encode('utf-8')


def _verify_record(files, distribution):
    record = distribution + '/RECORD'
    try:
        rows = list(csv.reader(io.StringIO(files[record].decode('utf-8'), newline='')))
    except (UnicodeError, csv.Error, KeyError) as error:
        raise ValueError('reference wheel RECORD is invalid') from error
    if any(len(row) != 3 for row in rows):
        raise ValueError('reference wheel RECORD row differs')
    names = [row[0] for row in rows]
    if len(names) != len(set(names)) or set(names) != set(files):
        raise ValueError('reference wheel RECORD inventory differs')
    expected = {}
    for name, raw in files.items():
        digest = base64.urlsafe_b64encode(sha256(raw).digest()).rstrip(b'=').decode('ascii')
        expected[name] = ('', '') if name == record else ('sha256=' + digest, str(len(raw)))
    if any(tuple(row[1:]) != expected[row[0]] for row in rows):
        raise ValueError('reference wheel RECORD identity differs')


def _reference_metadata(raw, previous_tag):
    old = ('Build: ' + previous_tag + '\n').encode('ascii')
    if raw.count(old) != 1:
        raise ValueError('component wheel build tag is not unique')
    return raw.replace(old, ('Build: ' + BUILD_TAG + '\n').encode('ascii'), 1)


def _producer_inputs(root=ROOT):
    root = Path(root)
    values = {name: (root / name).read_bytes() for name in SOURCE_FILES}
    if root.resolve() == ROOT.resolve() and values[SOURCE_FILES[0]] != EXECUTED_SOURCE:
        raise ValueError('executed reference adapter differs from its physical source')
    return values


def _clean_environment():
    return {name: value for name, value in os.environ.items()
            if name not in ('PYTHONPATH', 'PYTHONHOME') and not name.startswith('HEPTA_HIA_')}


def _probe_installed(wheel, directory, expected_worker):
    """Use an actual isolated Python execution, without a native Worker substitute."""
    directory = Path(directory)
    directory.mkdir(mode=0o700)
    installed = directory / 'installed'
    environment = _clean_environment()
    install = [sys.executable, '-B', '-m', 'pip', 'install', '--no-deps', '--no-index',
               '--no-compile', '--target', str(installed), str(wheel)]
    first = subprocess.run(install, env=environment, capture_output=True, timeout=90)
    (directory / 'install.stdout').write_bytes(first.stdout)
    (directory / 'install.stderr').write_bytes(first.stderr)
    if first.returncode:
        raise ValueError('explicit reference installation failed; see captured output')
    command = [sys.executable, '-I', '-S', '-c', PROBE, str(installed), expected_worker]
    run = subprocess.run(command, env=environment, capture_output=True, timeout=90)
    (directory / 'worker-manifest.stdout').write_bytes(run.stdout)
    (directory / 'worker-manifest.stderr').write_bytes(run.stderr)
    if run.returncode:
        raise ValueError('isolated installed reference Worker manifest failed')
    try:
        observation = json.loads(run.stdout)
    except (ValueError, UnicodeError) as error:
        raise ValueError('isolated reference probe did not produce a JSON observation') from error
    if (type(observation) is not dict
            or set(observation) != {'python_module', 'python_module_sha256', 'manifest',
                                    'reference_entry', 'reference_entry_calls'}
            or observation['reference_entry'] != 'hepta.hia_agent_worker._reference_run'
            or observation['reference_entry_calls'] != 1
            or observation['python_module_sha256'] != expected_worker
            or observation['python_module'] != str(installed / 'hepta/hia_agent_worker.py')
            or type(observation['manifest']) is not dict):
        raise ValueError('isolated reference observation is not bound to the installed Python module')
    return {
        'install_argv': install, 'install_exit_code': first.returncode,
        'install_stdout': pin(first.stdout), 'install_stderr': pin(first.stderr),
        'probe_argv': command, 'probe_exit_code': run.returncode,
        'probe_stdout': pin(run.stdout), 'probe_stderr': pin(run.stderr),
        'observation': observation,
        'native_components_forbidden': False,
        'native_components_contract': 'matching native components are retained as in the 494aa reference branch',
    }


def _validate_component(wheel, report_raw, compiler_raw, cold_raw, sources):
    from hepta.hia_default_native import SCOPES
    from tools.build_hia_default_release import PACKAGE_DIRECTORY, SCHEMA as BUILD_SCHEMA, source_identity
    report = json.loads(report_raw)
    raw, files, infos, distribution = _read_archive(wheel)
    if (report.get('schema') != BUILD_SCHEMA or report.get('scope') != SCOPES[0]
            or report.get('matching_source_cold_component') is not True
            or report.get('compiler_sha256') != sha256(compiler_raw).hexdigest()
            or report.get('cold_report_sha256') != sha256(cold_raw).hexdigest()
            or report.get('source_manifest') != sources
            or report.get('source_identity_sha256') != source_identity(sources)
            or report.get('wheel_sha256') != sha256(raw).hexdigest()
            or Path(report.get('wheel', '')).resolve() != Path(wheel).resolve()
            or report.get('whole_native_delivery_qualified') is not False
            or report.get('production_activated') is not False):
        raise ValueError('reference input is not the actual matching cold component build')
    provenance = json.loads(files[PACKAGE_DIRECTORY + '/provenance.json'])
    if (provenance.get('source_manifest') != sources
            or provenance.get('source_identity_sha256') != source_identity(sources)
            or provenance.get('compiler_sha256') != report['compiler_sha256']
            or provenance.get('cold_report_sha256') != report['cold_report_sha256']
            or provenance.get('runtime_source_transformations') != {}
            or provenance.get('whole_native_delivery_qualified') is not False
            or provenance.get('production_activated') is not False):
        raise ValueError('reference wheel provenance differs from the real component build')
    package_sources = report.get('package_source_manifest', sources)
    python_sources = {name: digest for name, digest in package_sources.items()
                      if name.startswith('hepta/') and name.endswith('.py')}
    if not set(REQUIRED_PYTHON) <= set(python_sources):
        raise ValueError('component build omitted the hosted Python API source contract')
    if any(name not in files or sha256(files[name]).hexdigest() != digest
           for name, digest in python_sources.items()):
        raise ValueError('reference wheel changed or omitted a hosted Python API input')
    if any(not (ROOT / name).is_file() or sha256((ROOT / name).read_bytes()).hexdigest() != digest
           for name, digest in python_sources.items()):
        raise ValueError('reference package Python inputs differ from this physical source checkout')
    return report, raw, files, infos, distribution, python_sources


def verify_reference_wheel(wheel, sources, *, root=ROOT):
    """Read the separate reference receipt and every archive member in full."""
    from tools.build_hia_default_release import source_identity
    raw, files, infos, distribution = _read_archive(wheel)
    member = distribution + '/' + MEMBER
    if member not in files:
        raise ValueError('ordinary wheel has no explicit reference execution receipt')
    value = json.loads(files[member])
    producer_inputs = _producer_inputs(root)
    if (value.get('schema') != SCHEMA or value.get('profile') != PROFILE
            or value.get('reference_only') is not True
            or value.get('whole_native_delivery_qualified') is not False
            or value.get('production_activated') is not False
            or value.get('source_manifest') != sources
            or value.get('source_identity_sha256') != source_identity(sources)
            or value.get('producer_inputs') != {name: pin(data) for name, data in producer_inputs.items()}):
        raise ValueError('reference execution receipt is not bound to this source profile')
    originals = value.get('component_members')
    metadata_name = distribution + '/WHEEL'
    record = distribution + '/RECORD'
    if (type(originals) is not dict or set(files) != set(originals) | {member}
            or not {metadata_name, record} <= set(originals)):
        raise ValueError('reference archive differs from the complete component inventory')
    original_metadata = value['component_wheel_metadata'].encode('ascii')
    if (pin(original_metadata) != originals[metadata_name]
            or files[metadata_name] != _reference_metadata(original_metadata, value['component_build_tag'])
            or any(pin(files[name]) != expected for name, expected in originals.items()
                   if name not in (metadata_name, record))):
        raise ValueError('reference profile altered a component or hosted API byte')
    modes = value.get('component_member_modes', {})
    if (set(modes) != set(originals)
            or any(modes[name] != {'create_system': infos[name].create_system,
                                   'external_attr': infos[name].external_attr}
                   for name in originals)):
        raise ValueError('reference archive changed a component member mode')
    python_sources = value.get('python_source_manifest', {})
    if (not set(REQUIRED_PYTHON) <= set(python_sources)
            or any(name not in files or sha256(files[name]).hexdigest() != digest
                   for name, digest in python_sources.items())):
        raise ValueError('reference hosted Python source inventory differs')
    physical_python = {}
    for name, digest in python_sources.items():
        path = Path(root) / name
        if not path.is_file():
            raise ValueError('reference Python source is absent from the physical checkout')
        current = path.read_bytes()
        if sha256(current).hexdigest() != digest:
            raise ValueError('reference Python package is not the complete current physical source')
        physical_python[name] = current
    probe = value.get('installed_python_probe', {})
    observation = probe.get('observation', {})
    if (probe.get('install_exit_code') != 0 or probe.get('probe_exit_code') != 0
            or probe.get('native_components_forbidden') is not False
            or observation.get('python_module_sha256') != python_sources['hepta/hia_agent_worker.py']
            or type(observation.get('manifest')) is not dict
            or observation.get('reference_entry') != 'hepta.hia_agent_worker._reference_run'
            or observation.get('reference_entry_calls') != 1):
        raise ValueError('reference profile lacks the actual installed Python execution')
    if (Path(wheel).read_bytes() != raw or _producer_inputs(root) != producer_inputs
            or any((Path(root) / name).read_bytes() != current
                   for name, current in physical_python.items())):
        raise ValueError('reference archive or physical producer inputs changed at terminal readback')
    return value


def build(output, compiler, cold_report):
    """Build only after the caller has explicitly selected the QA profile."""
    from tools.build_hia_default_release import build as build_component, source_identity
    from tools.build_hia_json_preflight import admit_cold_build, current_sources

    output = Path(output).absolute()
    compiler, cold_report = Path(compiler).resolve(strict=True), Path(cold_report).resolve(strict=True)
    compiler_raw, cold_raw = compiler.read_bytes(), cold_report.read_bytes()
    sources = admit_cold_build(compiler_raw, cold_raw)
    if current_sources() != sources:
        raise ValueError('reference build requires the complete current cold source identity')
    captured = _producer_inputs()
    output.mkdir(mode=0o700, exist_ok=False)
    original = build_component(output / 'component', compiler, cold_report)
    report_path = output / 'component/build.json'
    report_raw = report_path.read_bytes()
    report, original_raw, files, infos, distribution, python_sources = _validate_component(
        original, report_raw, compiler_raw, cold_raw, sources)
    parts = original.name.removesuffix('.whl').split('-')
    if len(parts) != 6:
        raise ValueError('reference adapter requires the actual tagged component wheel filename')
    previous_tag = parts[-4]
    probe = _probe_installed(original, output / 'installed-python-control',
                             python_sources['hepta/hia_agent_worker.py'])
    metadata_name = distribution + '/WHEEL'
    receipt = {
        'schema': SCHEMA, 'profile': PROFILE, 'reference_only': True,
        'whole_native_delivery_qualified': False, 'production_activated': False,
        'historical_contract_commit': '494aa02d9b12ba2a813fef9604e809a934520a4c',
        'historical_binary_or_source_identity_restored': False,
        'source_manifest': sources, 'source_identity_sha256': source_identity(sources),
        'compiler': pin(compiler_raw), 'cold_report': pin(cold_raw),
        'producer_inputs': {name: pin(data) for name, data in captured.items()},
        'component_archive': pin(original_raw), 'component_build_report': pin(report_raw),
        'component_members': {name: pin(data) for name, data in files.items()},
        'component_member_modes': {name: {'create_system': info.create_system,
                                          'external_attr': info.external_attr}
                                   for name, info in infos.items()},
        'component_wheel_metadata': files[metadata_name].decode('ascii'),
        'component_build_tag': previous_tag, 'python_source_manifest': python_sources,
        'installed_python_probe': probe,
        'archive_writer': 'Python zipfile for explicit hosted QA; runtime members remain byte-identical',
    }
    member = distribution + '/' + MEMBER
    if member in files:
        raise ValueError('component archive unexpectedly contains a reference execution receipt')
    files[metadata_name] = _reference_metadata(files[metadata_name], previous_tag)
    files[member] = encoded(receipt)
    info = copy.copy(infos[metadata_name])
    info.filename = member
    infos[member] = info
    files[distribution + '/RECORD'] = _record(files, distribution)
    parts[-4] = BUILD_TAG
    wheel = output / ('-'.join(parts) + '.whl')
    with zipfile.ZipFile(wheel, 'x') as archive:
        for name in sorted(files):
            archive.writestr(infos[name], files[name])
    verified = verify_reference_wheel(wheel, sources)
    if verified != receipt:
        raise ValueError('reference execution receipt changed at archive readback')
    if (compiler.read_bytes() != compiler_raw or cold_report.read_bytes() != cold_raw
            or current_sources() != sources or _producer_inputs() != captured
            or original.read_bytes() != original_raw or report_path.read_bytes() != report_raw):
        raise ValueError('reference input or actual component build changed before publication')
    (output / 'reference-build.json').write_bytes(encoded({
        'schema': 'hepta.hia.explicit-reference-wheel-build.v1',
        'profile': PROFILE, 'wheel': str(wheel), 'wheel_identity': pin(wheel.read_bytes()),
        'reference_receipt': pin(files[member]), 'component_archive': pin(original_raw),
        'installed_python_execution_completed': True,
        'whole_native_delivery_qualified': False, 'production_activated': False,
    }))
    return wheel
