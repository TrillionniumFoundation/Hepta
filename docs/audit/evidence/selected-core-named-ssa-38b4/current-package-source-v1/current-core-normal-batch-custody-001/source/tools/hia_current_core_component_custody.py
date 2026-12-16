"""Retain exact inputs and outputs of the ordinary current-Core component batch.

This explicit custody entry wraps the existing sealed source builder. It does
not relax completed matching cold admission, create a new compiler ABI, or
assert a machine-code proof. Existing generic batch callers are unchanged.
The normal outer owner remains responsible for process-tree lifecycle.
"""
from __future__ import annotations

from hashlib import sha256, sha1
import json
import os
from pathlib import Path
import subprocess
import stat

from hepta.hia_native_helpers import _decode, _path, _read
from tools import build_hia_json_preflight as normal
from tools.build_hia_source_build import (
    _build_captured, _compiled_sources, _named_source_request, _run_captured,
)

CANDIDATES = (
    'current-budgeted-core-frontend',
    'current-budgeted-core-object',
    'current-budgeted-core-linker',
)
IMAGE_LIMIT = SOURCE_LIMIT = 1 << 20
TRANSPORT_LIMIT = 64 << 20
REPORT_LIMIT = 4 << 20
BATCH_TIMEOUT_SECONDS = 120
RECORD_NAME = 'BATCH_RECORD.json'


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'),
                       ensure_ascii=False, allow_nan=False) + '\n').encode()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def failure(error):
    return {'type': type(error).__name__, 'message': str(error)[:2048]}


def create(path, raw, maximum):
    """Create one fresh owned regular file; verify its retained descriptor."""
    require(type(raw) is bytes and len(raw) <= maximum, 'retained file exceeds its original domain')
    fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    try:
        offset = 0
        while offset < len(raw):
            count = os.write(fd, raw[offset:])
            if count <= 0:
                raise OSError('short retained batch write')
            offset += count
        os.fsync(fd)
        current = os.fstat(fd)
        named = os.stat(path, follow_symlinks=False)
        require(stat.S_ISREG(current.st_mode)
                and current.st_uid == os.geteuid() and current.st_nlink == 1
                and (current.st_mode & 0o7777) == 0o600
                and (current.st_dev, current.st_ino) == (named.st_dev, named.st_ino)
                and current.st_size == len(raw)
                and os.pread(fd, len(raw) + 1, 0) == raw,
                'retained batch file identity or complete bytes changed')
    finally:
        os.close(fd)
    return pin(raw)


def _bootstrap_binding(bootstrap, executable, compiler_raw, cold_raw, originals, snapshots):
    """Bind the actual returned builder to its already-published normal records."""
    for label, name, maximum in (
            ('bootstrap-report.json', 'build.json', TRANSPORT_LIMIT),
            ('bootstrap-executable.bin', 'hia-source-build', IMAGE_LIMIT),
            ('bootstrap-sourcekit.bin', 'sourcekit.bin', TRANSPORT_LIMIT),
            ('bootstrap-compiler.bin', 'captured-compiler.image.bin', IMAGE_LIMIT)):
        observed = _read(_path(str(bootstrap / name)), maximum)
        originals[label] = observed.raw
        snapshots[label] = (observed, maximum)
    report = _decode(originals['bootstrap-report.json'])
    require(type(report) is dict
            and report.get('schema') == 'hepta.hia.source-build-bootstrap.v1'
            and report.get('status') == 'NATIVE_SOURCE_BUILDER_BUILT'
            and report.get('compiler_sha256') == sha256(compiler_raw).hexdigest()
            and report.get('cold_report_sha256') == sha256(cold_raw).hexdigest()
            and report.get('executable_sha256') == sha256(executable).hexdigest()
            and report.get('sourcekit_sha256') == sha256(originals['bootstrap-sourcekit.bin']).hexdigest()
            and report.get('published_native_generation') == 2
            and report.get('native_self_repack_equal') is True
            and report.get('native_compiler_self_rebuild_equal') is True
            and originals['bootstrap-executable.bin'] == executable
            and originals['bootstrap-compiler.bin'] == compiler_raw,
            'actual normal builder, captured compiler or complete cold source differs')
    return {key: pin(originals[key]) for key in (
        'bootstrap-report.json', 'bootstrap-executable.bin',
        'bootstrap-sourcekit.bin', 'bootstrap-compiler.bin')}


def compile_recorded_batch(bootstrap, compiler, cold_report, sources,
                           *, expected_compiler, expected_cold):
    """Run the unchanged normal sources operation and retain its complete frame."""
    require(type(sources) is dict and 1 <= len(sources) <= 128
            and all(type(name) is str and type(raw) is bytes
                    and 0 < len(raw) <= SOURCE_LIMIT for name, raw in sources.items())
            and type(expected_compiler) is bytes and 0 < len(expected_compiler) <= IMAGE_LIMIT
            and type(expected_cold) is bytes and 0 < len(expected_cold) <= TRANSPORT_LIMIT,
            'normal batch source inventory differs')
    # Values are immutable bytes; preserve the caller's insertion order.
    selected = dict(sources)
    request = _named_source_request(selected)
    require(len(request) <= TRANSPORT_LIMIT, 'normal batch request exceeds the retained 64 MiB bound')
    bootstrap = Path(bootstrap).absolute()
    retained = bootstrap.parent / (bootstrap.name + '-batch-originals')
    retained.mkdir(mode=0o700)
    originals = {'request.bin': request,
                 'compiler.input.bin': expected_compiler,
                 'cold-report.input.json': expected_cold}
    snapshots = {}
    report = {
        'schema': 'hepta.hia.current-core-component-batch-originals.v1',
        'success': False, 'operation_invocation_attempted': False,
        'native_operation_returned': False, 'operation': 'sources',
        'operation_timeout_seconds': BATCH_TIMEOUT_SECONDS,
        'returncode': None, 'timed_out': False,
        'complete_stdout_observed': False, 'complete_stderr_observed': False,
        'request': pin(request), 'sources': {name: pin(raw) for name, raw in selected.items()},
        'compiler': pin(expected_compiler), 'cold_report': pin(expected_cold),
        'normal_builder': None, 'images': None,
        'requires_existing_outer_process_owner': True,
        'descendant_cleanup_confirmed_by_this_record': False,
        'executed_python_code_attested': False,
        'all_input_equivalence_proved': False,
        'whole_native_delivery_qualified': False,
    }
    images = None
    first_error = None
    try:
        for label, path, raw, maximum in (
                ('compiler', compiler, expected_compiler, IMAGE_LIMIT),
                ('cold_report', cold_report, expected_cold, TRANSPORT_LIMIT)):
            observed = _read(_path(str(path)), maximum)
            require(observed.raw == raw, 'normal batch input changed before builder selection: ' + label)
            snapshots[label] = (observed, maximum)
        _, executable = _build_captured(bootstrap, Path(compiler), Path(cold_report))
        report['normal_builder'] = _bootstrap_binding(
            bootstrap, executable, expected_compiler, expected_cold, originals, snapshots)
        report['operation_invocation_attempted'] = True
        run = _run_captured(executable, 'sources', request, bootstrap,
                            timeout=BATCH_TIMEOUT_SECONDS)
        report.update(native_operation_returned=True, returncode=run.returncode)
        require(type(run.stdout) is bytes and type(run.stderr) is bytes,
                'ordinary sources operation did not return byte streams')
        originals['stdout.bin'], originals['stderr.bin'] = run.stdout, run.stderr
        report.update(complete_stdout_observed=True, complete_stderr_observed=True)
        require(run.returncode == 0 and run.stderr == b'',
                'HIA refused the complete native batch: ' + str(run.returncode))
        require(len(run.stdout) <= TRANSPORT_LIMIT, 'normal batch reply exceeds its retained 64 MiB bound')
        # Retained production decoder: exact 2N inventory, source equality,
        # 0400 members, bounded lengths, no duplicates, no trailing bytes.
        images = _compiled_sources(run.stdout, selected)
        report['images'] = {name: pin(raw) for name, raw in images.items()}
    except BaseException as error:
        first_error = error
        report['first_error'] = failure(error)
        if isinstance(error, subprocess.TimeoutExpired):
            report['timed_out'] = True
            # These are partial observations only; timeout is never success.
            if type(error.output) is bytes:
                originals['stdout.bin'] = error.output
            if type(error.stderr) is bytes:
                originals['stderr.bin'] = error.stderr
    finally:
        report['input_readback_errors'] = {}
        for label, (before, maximum) in snapshots.items():
            try:
                require(_read(before.path, maximum) == before,
                        'normal batch selected input changed: ' + label)
            except BaseException as error:
                report['input_readback_errors'][label] = failure(error)
        report['retained_files'], report['retention_errors'] = {}, {}
        # Independent attempts preserve later originals after one I/O failure.
        for name, raw in originals.items():
            try:
                report['retained_files'][name] = create(retained / name, raw, TRANSPORT_LIMIT)
            except BaseException as error:
                report['retention_errors'][name] = failure(error)
        report['success'] = (
            first_error is None and images is not None
            and report['native_operation_returned'] is True
            and report['returncode'] == 0 and report['timed_out'] is False
            and report['complete_stdout_observed'] is True
            and report['complete_stderr_observed'] is True
            and not report['input_readback_errors'] and not report['retention_errors']
            and set(report['retained_files']) == {
                'request.bin', 'compiler.input.bin', 'cold-report.input.json',
                'bootstrap-report.json', 'bootstrap-executable.bin',
                'bootstrap-sourcekit.bin', 'bootstrap-compiler.bin',
                'stdout.bin', 'stderr.bin'})
        record_raw = wire(report)
        try:
            create(retained / RECORD_NAME, record_raw, REPORT_LIMIT)
        except BaseException as error:
            if first_error is None:
                first_error = error
            report['record_publication_error'] = failure(error)
            report['success'] = False
    if first_error is not None:
        raise first_error
    require(report['success'], 'normal batch original custody incomplete: ' + str(retained))
    return images, retained / RECORD_NAME, record_raw


def build_current_components(output, compiler, cold_report):
    """Normal completed-cold gate, exact three Core roles, recorded batch bytes."""
    compiler = _path(str(compiler))
    cold_report = _path(str(cold_report))
    compiler_before = _read(compiler, IMAGE_LIMIT)
    cold_before = _read(cold_report, TRANSPORT_LIMIT)
    source_identity = normal.admit_cold_build(compiler_before.raw, cold_before.raw)
    captured = {}
    for candidate in CANDIDATES:
        source_name, protocol = normal.CANDIDATES[candidate]
        require(protocol == candidate, 'current component protocol differs from its role')
        path = normal.ROOT / 'examples/hia_bootstrap' / (source_name + '.hepta')
        source = _read(_path(str(path)), SOURCE_LIMIT)
        require(sha256(source.raw).hexdigest()
                == source_identity.get(path.relative_to(normal.ROOT).as_posix()),
                'native candidate source changed after contract admission')
        captured[candidate] = (path, source, source_name, protocol)
    # Same order as the ordinary builder: complete admission before publication.
    output = Path(output).absolute()
    output.mkdir(mode=0o700)
    manifests = {}
    output_snapshots = {}
    record = {
        'schema': 'hepta.hia.current-core-component-production.v1', 'success': False,
        'compiler': pin(compiler_before.raw), 'cold_report': pin(cold_before.raw),
        'source_identity': source_identity, 'batch_record': None, 'manifests': {},
        'produced_component_images_invoked': False, 'target_compiler_constructed': False,
        'default_provider_activated': False, 'whole_native_delivery_qualified': False,
    }
    first_error = None
    try:
        images, batch_record, actual_batch_record = compile_recorded_batch(
            output / 'bootstrap', compiler, cold_report,
            {path.name: snapshot.raw for path, snapshot, _, _ in captured.values()},
            expected_compiler=compiler_before.raw, expected_cold=cold_before.raw)
        record_raw = _read(_path(str(batch_record)), REPORT_LIMIT)
        require(record_raw.raw == actual_batch_record, 'actual batch receipt changed before publication')
        output_snapshots['batch_record'] = (record_raw, REPORT_LIMIT)
        record['batch_record'] = {'path': batch_record.relative_to(output).as_posix(),
                                  **pin(record_raw.raw)}
        compiler_sha = sha256(compiler_before.raw).hexdigest()
        for candidate, (path, source, source_name, protocol) in captured.items():
            image = images[path.name]
            manifest = normal._image_manifest(candidate, protocol, source.raw, image,
                                               protocol + '.image.bin', compiler_sha)
            directory = output / candidate
            directory.mkdir(mode=0o700)
            image_path = directory / manifest['image_path']
            create(image_path, image, IMAGE_LIMIT)
            observed_image = _read(_path(str(image_path)), IMAGE_LIMIT)
            require(observed_image.raw == image, 'actual published component image changed')
            output_snapshots[candidate + ':image'] = (observed_image, IMAGE_LIMIT)
            manifest_path = directory / 'manifest.json'
            manifest_raw = (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode()
            create(manifest_path, manifest_raw, 16384)
            observed_manifest = _read(_path(str(manifest_path)), 16384)
            require(observed_manifest.raw == manifest_raw, 'actual published component manifest changed')
            output_snapshots[candidate + ':manifest'] = (observed_manifest, 16384)
            manifests[candidate] = manifest_path
            record['manifests'][candidate] = {
                'path': manifest_path.relative_to(output).as_posix(), **pin(manifest_raw),
                'image': {'path': image_path.relative_to(output).as_posix(), **pin(image)},
                'source': {'path': path.relative_to(normal.ROOT).as_posix(), **pin(source.raw)}}
    except BaseException as error:
        first_error = error
        record['first_error'] = failure(error)
    finally:
        record['input_readback_errors'] = {}
        before_rows = [('compiler', compiler_before, IMAGE_LIMIT),
                       ('cold_report', cold_before, TRANSPORT_LIMIT)]
        before_rows.extend((name, value[1], SOURCE_LIMIT) for name, value in captured.items())
        for label, observed, maximum in before_rows:
            try:
                require(_read(observed.path, maximum) == observed, 'normal input changed: ' + label)
            except BaseException as error:
                record['input_readback_errors'][label] = failure(error)
        try:
            require(normal.current_sources() == source_identity, 'complete admitted source map changed')
        except BaseException as error:
            record['input_readback_errors']['complete_source_identity'] = failure(error)
        record['output_readback_errors'] = {}
        for label, (observed, maximum) in output_snapshots.items():
            try:
                require(_read(observed.path, maximum) == observed, 'normal output changed: ' + label)
            except BaseException as error:
                record['output_readback_errors'][label] = failure(error)
        record['success'] = (first_error is None and not record['input_readback_errors']
                             and not record['output_readback_errors']
                             and tuple(manifests) == CANDIDATES)
        try:
            create(output / 'COMPONENT_PRODUCTION.json', wire(record), TRANSPORT_LIMIT)
        except BaseException as error:
            if first_error is None:
                first_error = error
            record['success'] = False
    if first_error is not None:
        raise first_error
    require(record['success'], 'current component production inputs or outputs changed')
    return manifests, output / 'COMPONENT_PRODUCTION.json'
