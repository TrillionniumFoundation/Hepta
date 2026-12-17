"""Rebuild the four fixed development owners from current HIA source bytes.

One new owned process compiles all four sources under wall20/CPU10/cleanup3.
A matching cold B3 may be reused as an input; generated owners and workspace
targets remain development-only. The separate development option accepts only
the known compiler and never admits an incomplete cold report.
"""
from __future__ import annotations

import ctypes
import json
import os
from pathlib import Path
import resource
import sys
import time

from . import compile_workspace as observer
from . import owner_selection as selection
from .owned_native import OwnedRegion, disjoint, write_json
from hepta.hia_json_preflight_native import NativeHiaJsonImage

ROOT = observer.ROOT
LIMIT = 1 << 20
# Full self-host reports retain thousands of observations; the current original
# CI report is 34,275,151 bytes. This bound applies only to that report. Image,
# other-member, process CPU/wall/cleanup and address-space limits stay fixed.
COLD_QUALIFICATION_BYTES = 64 << 20
DEVELOPMENT_COMPILER_SHA256 = '515c38463d19e40c88f136b70386902d5dfc9b6cc7ca8ddd2f18bee7a702aa3a'
DEVELOPMENT_COMPILER_BYTES = 627843
BUILD_SCHEMA = 'hepta.audit.explicit-workspace-owner-source-build.v1'
COPY_SCHEMA = 'hepta.audit.explicit-workspace-source-built-owner-copy.v1'
SEED_SCHEMA = 'hepta.audit.explicit-workspace-compiler-input.v1'
REQUEST_SCHEMA = 'hepta.audit.explicit-workspace-owner-build-request.v1'
MEMBERS = ('build-report.json', 'native-result.json', 'owner.json', 'source-map.json',
           'compiler-selection.json', 'compiler.image.bin', 'cold-report.json', 'cold-qualification.json') + tuple(
    role + suffix for role in selection.ROLES for suffix in ('.source.hepta', '.rebuilt.image.bin'))
require, canonical, digest, save = observer.require, observer.canonical, observer.digest, observer.save


def capture_member(folder, name):
    """Retain the full cold observation with its own bounded file custody."""
    require(name in MEMBERS, 'closed owner evidence member required')
    maximum = COLD_QUALIFICATION_BYTES if name == 'cold-qualification.json' else 8 << 20
    return selection.capture_file(folder / name, maximum)


def validate_compiler_input(files):
    """No mapping or native call occurs during input admission."""
    record = json.loads(files['compiler-selection.json'])
    compiler = files['compiler.image.bin']
    require(set(record) == {'schema', 'scope', 'compiler_sha256', 'compiler_bytes',
                'cold_report_sha256', 'cold_qualification_sha256', 'workspace_cold_qualified'}
            and record['schema'] == SEED_SCHEMA
            and record['compiler_sha256'] == digest(compiler)
            and record['compiler_bytes'] == len(compiler) and 0 < len(compiler) <= LIMIT
            and record['workspace_cold_qualified'] is False, 'closed compiler input selection required')
    if record['scope'] == 'EXPLICIT_DEVELOPMENT_COMPILER_REUSE':
        require(digest(compiler) == DEVELOPMENT_COMPILER_SHA256 and len(compiler) == DEVELOPMENT_COMPILER_BYTES
                and record['cold_report_sha256'] is None and record['cold_qualification_sha256'] is None
                and files['cold-report.json'] == files['cold-qualification.json'] == b'null\n',
                'only the exact separately selected development compiler is admitted')
    else:
        require(record['scope'] == 'MATCHING_SOURCE_COLD_B3_REUSE_DEVELOPMENT_ONLY',
                'compiler input scope differs')
        from tools.build_hia_json_preflight import admit_cold_build
        cold_raw, nested_raw = files['cold-report.json'], files['cold-qualification.json']
        admit_cold_build(compiler, cold_raw)
        cold, nested = json.loads(cold_raw), json.loads(nested_raw)
        require(record['cold_report_sha256'] == digest(cold_raw)
                and record['cold_qualification_sha256'] == digest(nested_raw)
                and cold['nested_report_sha256'] == digest(nested_raw)
                and cold['qualification_wall_limit_seconds'] == 180
                and cold['cleanup_wall_limit_seconds'] == 3
                and type(nested.get('generations')) is list and len(nested['generations']) == 3
                and all(row['produced_sha256'] == digest(compiler) for row in nested['generations'])
                and nested['source_manifest'] == cold['source_manifest']
                and nested.get('schema') == 'hepta.hia.selfhost-qualification.v6'
                and nested.get('status') == 'SELF_HOSTED_FIXED_CORE_PASS'
                and nested.get('profile') == cold['profile']
                and type(nested.get('checks')) is dict and len(nested['checks']) > 0
                and all(value is True for value in nested['checks'].values()),
                'completed cold B3/report/source binding differs')
    return record


def compiler_inputs(compiler, cold_report):
    """Capture either the strict cold input or the explicitly separate dev input."""
    captures = [selection.capture_file(compiler, LIMIT)]
    compiler_raw = captures[0].raw
    if cold_report is None:
        scope, cold_raw, nested_raw = 'EXPLICIT_DEVELOPMENT_COMPILER_REUSE', b'null\n', b'null\n'
    else:
        from tools.build_hia_json_preflight import admit_cold_build
        cold = selection.capture_file(cold_report, 8 << 20)
        admit_cold_build(compiler_raw, cold.raw)
        document = json.loads(cold.raw)
        nested = selection.capture_file(Path(document['nested_report']), COLD_QUALIFICATION_BYTES)
        generations = json.loads(nested.raw)['generations']
        require(type(generations) is list and len(generations) == 3, 'three cold generations required')
        b3 = selection.capture_file(Path(generations[-1]['produced_image']), LIMIT)
        require(b3.raw == compiler_raw, 'selected compiler is not the cold B3 image')
        captures.extend((cold, nested, b3))
        scope, cold_raw, nested_raw = 'MATCHING_SOURCE_COLD_B3_REUSE_DEVELOPMENT_ONLY', cold.raw, nested.raw
    record = {'schema': SEED_SCHEMA, 'scope': scope, 'compiler_sha256': digest(compiler_raw),
              'compiler_bytes': len(compiler_raw), 'workspace_cold_qualified': False,
              'cold_report_sha256': None if cold_report is None else digest(cold_raw),
              'cold_qualification_sha256': None if cold_report is None else digest(nested_raw)}
    files = {'compiler-selection.json': canonical(record), 'compiler.image.bin': compiler_raw,
             'cold-report.json': cold_raw, 'cold-qualification.json': nested_raw}
    validate_compiler_input(files)
    return files, tuple(captures)


def compiler_call(folder, index, role, compiler, loaded, source_raw):
    """One fixed classic compiler source call, using guarded 1-MiB regions."""
    require(0 <= index < 4 and role == list(selection.ROLES)[index]
            and digest(source_raw) == selection.ROLES[role][1], 'fixed current owner source required')
    address = ctypes.cast(loaded._entry, ctypes.c_void_p).value
    require(address and ctypes.string_at(address, len(compiler)) == compiler, 'compiler RX input differs')
    source = ctypes.create_string_buffer(b'\x73' * 16 + source_raw + b'\x37' * 16, len(source_raw) + 32)
    source_before = source.raw
    stem = 'call-' + str(index).zfill(3)
    save(folder / (stem + '.input.bin'), source_raw)
    with OwnedRegion(folder, 'owned-workspace-' + str(index).zfill(3) + '-output.bin', b'\xa5' * LIMIT, LIMIT) as out:
        with OwnedRegion(folder, 'owned-workspace-' + str(index).zfill(3) + '-workspace.bin', bytes(LIMIT), LIMIT) as work:
            disjoint([(ctypes.addressof(source), len(source_before), 'source'),
                      (out.pointer - 16, out.size, 'output'), (work.pointer - 16, work.size, 'workspace'),
                      (address, len(compiler), 'RX_compiler')])
            before = {'schema': 'hepta.audit.explicit-workspace-owner-build-call.v1', 'sequence': index,
                      'role': role, 'ABI': 'classic-six-C-arguments', 'image_sha256': digest(compiler),
                      'source_sha256': digest(source_raw), 'source_bytes': len(source_raw),
                      'output_bytes': LIMIT, 'workspace_bytes': LIMIT,
                      'output_initial_sha256': digest(b'\xa5' * LIMIT), 'workspace_initial_sha256': digest(bytes(LIMIT)),
                      'output_storage': out.path.name, 'workspace_storage': work.path.name,
                      'output_identity': out.identity, 'workspace_identity': work.identity,
                      'actual_backings_disjoint': True}
            write_json(folder / (stem + '.request.json'), before)
            started = time.monotonic_ns()
            status = loaded._entry(ctypes.addressof(source) + 16, len(source_raw), out.pointer, LIMIT, work.pointer, LIMIT)
            finished = time.monotonic_ns()
            output, workspace = out.bytes(), work.bytes()
            require(type(status) is int and 0 < status <= LIMIT, 'compiler did not return a successful full-width u32')
            require(source.raw == source_before and ctypes.string_at(address, len(compiler)) == compiler,
                    'compiler modified source or RX bytes')
            require(output[:16] == workspace[:16] == b'\xa7' * 16
                    and output[-16:] == workspace[-16:] == b'\x7a' * 16, 'compiler crossed guarded storage')
            require(output[16 + status:-16] == b'\xa5' * (LIMIT - status), 'compiler changed unused output tail')
            out.flush()
            work.flush()
            row = {**before, 'core_u32': status, 'full_RAX_zero_extended_u32': True,
                   'source_unchanged': True, 'guards_unchanged': True, 'RX_bytes_unchanged': True,
                   'native_started_ns': started, 'native_finished_ns': finished,
                   'output_sha256': digest(output[16:-16]), 'workspace_sha256': digest(workspace[16:-16])}
            write_json(folder / (stem + '.observation.json'), row)
            return output[16:16 + status], row


def child(request_path, expected):
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    folder = request_path.parent
    observer.bootstrap(folder)
    require(folder == Path.cwd() and request_path.name == 'build-request.json', 'fixed owner-build request location required')
    request = selection.capture_file(request_path, 65536)
    require(digest(request.raw) == expected, 'owner build request digest differs')
    value = json.loads(request.raw)
    require(set(value) == {'schema', 'source_root', 'source_map_sha256', 'compiler_selection_sha256'}
            and value['schema'] == REQUEST_SCHEMA and value['source_root'] == str(ROOT), 'closed owner build request required')
    pin_file = selection.capture_file(folder / 'source-map.json', observer.MAX_PIN_BYTES)
    pins, sources = observer.source_snapshot(selection)
    require(pins == pin_file.raw and digest(pins) == value['source_map_sha256'], 'owner build current source map differs')
    observer.check_import_origins(pins)
    seed_files = {name: capture_member(folder, name) for name in
                  ('compiler-selection.json', 'compiler.image.bin', 'cold-report.json', 'cold-qualification.json')}
    seed = {name: item.raw for name, item in seed_files.items()}
    require(digest(seed['compiler-selection.json']) == value['compiler_selection_sha256'], 'owner build compiler selection differs')
    selected = validate_compiler_input(seed)
    compiler = seed['compiler.image.bin']
    loaded = NativeHiaJsonImage(compiler, selected['compiler_sha256'])
    observations, completed = [], []
    try:
        for index, role in enumerate(selection.ROLES):
            source = selection.capture_file(ROOT / selection.ROLES[role][0], LIMIT)
            save(folder / (role + '.source.hepta'), source.raw)
            image, row = compiler_call(folder, index, role, compiler, loaded, source.raw)
            observations.append(row)
            source.recheck()
            require(len(image) == selection.ROLES[role][3] and digest(image) == selection.ROLES[role][2],
                    'current compiler did not reproduce the fixed owner image: ' + role)
            save(folder / (role + '.rebuilt.image.bin'), image)
            completed.append(role)
    finally:
        for captured in (*sources, *seed_files.values(), request, pin_file):
            captured.recheck()
        validate_compiler_input(seed)
        observer.check_import_origins(pins)
        save(folder / 'native-result.json', canonical({
            'schema': BUILD_SCHEMA, 'status': 'FOUR_OWNER_SOURCE_BUILDS_COMPLETED' if len(completed) == 4 else 'HOLD',
            'request_sha256': expected, 'source_map_sha256': digest(pins),
            'compiler_selection_sha256': digest(seed['compiler-selection.json']),
            'observations': observations, 'completed_native_calls': len(observations), 'completed_owners': completed,
            'owner_images_loaded': False, 'target_image_loaded': False, 'target_image_executed': False,
            'workspace_cold_qualified': False, 'retained_inputs_unchanged': True}))


def original_outputs(folder, observed, compiler_sha):
    """Check build calls against the selected compiler, then exact owner outputs."""
    class CompilerSelection:
        capture_file = staticmethod(selection.capture_file)
        ROLES = {role: (path, source, compiler_sha, size)
                 for role, (path, source, _image, size) in selection.ROLES.items()}
    require(len(observed['observations']) == observed['completed_native_calls'] == 4,
            'four completed owner builds required')
    checked = observer.reconcile_mutable_files(folder, observed, CompilerSelection)
    for index, (role, (_path, source_sha, image_sha, size)) in enumerate(selection.ROLES.items()):
        row = observed['observations'][index]
        output = selection.capture_file(folder / row['output_storage'], LIMIT + 32).raw
        source = selection.capture_file(folder / (role + '.source.hepta'), LIMIT).raw
        image = selection.capture_file(folder / (role + '.rebuilt.image.bin'), LIMIT).raw
        require(row['role'] == role and row['source_sha256'] == digest(source) == source_sha
                and row['core_u32'] == len(image) == size and digest(image) == image_sha
                and output[16:16 + size] == image and output[16 + size:-16] == b'\xa5' * (LIMIT - size),
                'source-built owner differs from actual compiler output')
    return checked


def validate_members(files, repository):
    require(set(files) == set(MEMBERS), 'closed source-built owner evidence inventory required')
    selected = validate_compiler_input(files)
    report, observed, raw_owner = (json.loads(files[name]) for name in ('build-report.json', 'native-result.json', 'owner.json'))
    require(report['schema'] == BUILD_SCHEMA and report['status'] == 'FOUR_OWNERS_REBUILT_FROM_SOURCE_PASS'
            and observer.owner_completed(report['owner'])
            and report['owner']['receipt_sha256'] == digest(files['owner.json'])
            and canonical({k: v for k, v in report['owner'].items() if k not in ('receipt_sha256', 'supervisor_returncode')}) == canonical(raw_owner)
            and report['native_report_sha256'] == digest(files['native-result.json'])
            and report['source_map_sha256'] == digest(files['source-map.json']) == observed['source_map_sha256']
            and report['compiler_selection_sha256'] == digest(files['compiler-selection.json']) == observed['compiler_selection_sha256']
            and report['compiler_sha256'] == selected['compiler_sha256']
            and report['scope'] == selected['scope'] and report['workspace_cold_qualified'] is False
            and observed['schema'] == BUILD_SCHEMA and observed['status'] == 'FOUR_OWNER_SOURCE_BUILDS_COMPLETED'
            and observed['completed_owners'] == list(selection.ROLES)
            and observed['retained_inputs_unchanged'] is True
            and all(observed[key] is False for key in ('owner_images_loaded', 'target_image_loaded', 'target_image_executed', 'workspace_cold_qualified'))
            and len(observed['observations']) == observed['completed_native_calls'] == 4,
            'completed source-build observation or original owner differs')
    captures = []
    for index, (role, (path, source_sha, image_sha, size)) in enumerate(selection.ROLES.items()):
        source, image, row = files[role + '.source.hepta'], files[role + '.rebuilt.image.bin'], observed['observations'][index]
        current = selection.capture_file(repository / path, LIMIT)
        captures.append(current)
        require(source == current.raw and digest(source) == source_sha and len(image) == size and digest(image) == image_sha
                and row['role'] == role and row['sequence'] == index and row['image_sha256'] == selected['compiler_sha256']
                and row['source_sha256'] == source_sha and row['source_bytes'] == len(source)
                and type(row['core_u32']) is int and row['core_u32'] == size
                and all(row[key] is True for key in ('full_RAX_zero_extended_u32', 'source_unchanged',
                    'guards_unchanged', 'RX_bytes_unchanged', 'actual_backings_disjoint')),
                'source-built owner source/image/call binding differs')
    return report, observed, tuple(captures)


def build_owners(compiler, output, *, cold_report=None):
    output = output.resolve()
    require(output != ROOT and ROOT not in output.parents, 'owner build output must be outside repository')
    seed, original_inputs = compiler_inputs(compiler.resolve(strict=True), None if cold_report is None else cold_report.resolve(strict=True))
    output.mkdir(parents=True, mode=0o700, exist_ok=False)
    observer.bootstrap(output)
    pins, sources = observer.source_snapshot(selection)
    observer.check_import_origins(pins)
    for name, data in seed.items():
        save(output / name, data)
    save(output / 'source-map.json', pins)
    request = {'schema': REQUEST_SCHEMA, 'source_root': str(ROOT), 'source_map_sha256': digest(pins),
               'compiler_selection_sha256': digest(seed['compiler-selection.json'])}
    request_raw = canonical(request)
    save(output / 'build-request.json', request_raw)
    from tools.hia_selfhost_process_owner import run_owned
    owner = run_owned([sys.executable, '-I', '-B', str(ROOT / 'experiments/hia_compiler_modules_v5_workspace/run_qualification.py'),
                       '--owner-child', str(output / 'build-request.json'), '--request-sha256', digest(request_raw)],
        cwd=output, env={'PATH': os.defpath, 'PYTHONDONTWRITEBYTECODE': '1',
                         'HIA_COMPILER_MODULE_V4_OUTPUT': str(output), 'HIA_COMPILER_MODULE_V5_OUTPUT': str(output)},
        stdout_path=output / 'child.stdout.raw', stderr_path=output / 'child.stderr.raw', receipt_path=output / 'owner.json',
        qualification_seconds=20, cleanup_seconds=3)
    report = {'schema': BUILD_SCHEMA, 'status': 'HOLD', 'owner': owner,
              'scope': json.loads(seed['compiler-selection.json'])['scope'], 'source_map_sha256': digest(pins),
              'compiler_selection_sha256': digest(seed['compiler-selection.json']), 'compiler_sha256': digest(seed['compiler.image.bin']),
              'workspace_cold_qualified': False, 'owner_images_loaded': False, 'target_image_executed': False}
    try:
        require(observer.owner_completed(owner), 'original owner source-build process did not complete')
        observed_file = selection.capture_file(output / 'native-result.json', 2 << 20)
        observed = json.loads(observed_file.raw)
        require(observed['request_sha256'] == digest(request_raw), 'owner source-build request differs')
        report['owned_mutable_files_reconciled'] = original_outputs(output, observed, digest(seed['compiler.image.bin']))
        for captured in (*original_inputs, *sources):
            captured.recheck()
        require(observer.source_snapshot(selection)[0] == pins, 'owner source inventory changed')
        validate_compiler_input(seed)
        report.update(status='FOUR_OWNERS_REBUILT_FROM_SOURCE_PASS', native_report_sha256=digest(observed_file.raw))
        files = {name: capture_member(output, name).raw for name in MEMBERS if name != 'build-report.json'}
        files['build-report.json'] = canonical(report)
        validate_members(files, ROOT)
    except BaseException as error:
        report['status'] = 'HOLD'
        report['error'] = {'type': type(error).__name__, 'message': str(error)}
        raise
    finally:
        save(output / 'build-report.json', canonical(report))
    return output / 'build-report.json'


def prepare_owner_copy(folder, destination, expected_sha256):
    captures = {name: capture_member(folder, name) for name in MEMBERS}
    files = {name: value.raw for name, value in captures.items()}
    require(digest(files['build-report.json']) == expected_sha256, 'explicit owner-build report digest differs')
    report, observed, sources = validate_members(files, ROOT)
    original_outputs(folder, observed, report['compiler_sha256'])
    for item in (*captures.values(), *sources):
        item.recheck()
    destination.mkdir(parents=True, mode=0o700, exist_ok=False)
    for name, raw in files.items():
        save(destination / name, raw)
    manifest = {'schema': COPY_SCHEMA, 'build_report_sha256': expected_sha256,
                'file_pins': {name: {'bytes': len(raw), 'sha256': digest(raw)} for name, raw in files.items()},
                'original_guarded_outputs_checked': True, 'copied_bytes_restore_original_process_or_inode_custody': False,
                'native_code_executed': False, 'workspace_cold_qualified': False}
    save(destination / 'owner-copy.json', canonical(manifest))
    return digest(canonical(manifest))


def capture_owner_copy(folder, manifest_file, repository):
    manifest = json.loads(manifest_file.raw)
    require(set(manifest) == {'schema', 'build_report_sha256', 'file_pins', 'original_guarded_outputs_checked',
                'copied_bytes_restore_original_process_or_inode_custody', 'native_code_executed', 'workspace_cold_qualified'}
            and manifest['schema'] == COPY_SCHEMA and set(manifest['file_pins']) == set(MEMBERS)
            and manifest['original_guarded_outputs_checked'] is True
            and all(manifest[k] is False for k in ('copied_bytes_restore_original_process_or_inode_custody',
                'native_code_executed', 'workspace_cold_qualified'))
            and {path.name for path in folder.iterdir()} == {*MEMBERS, 'owner-copy.json'},
            'closed source-built owner copy required')
    captures = [manifest_file]
    files = {}
    for name in MEMBERS:
        item = capture_member(folder, name)
        captures.append(item)
        files[name] = item.raw
        require(canonical(manifest['file_pins'][name]) == canonical({'bytes': len(item.raw), 'sha256': digest(item.raw)}),
                'copied source-built owner evidence changed')
    require(digest(files['build-report.json']) == manifest['build_report_sha256'], 'copied source-build report differs')
    _report, _observed, sources = validate_members(files, repository)
    captures.extend(sources)
    return tuple((role, files[role + '.rebuilt.image.bin']) for role in selection.ROLES), tuple(captures)
