"""Build the explicit module-derived classic compiler installation.

The fixed original four-module payload is a trusted retained input. This driver
starts one bounded owned child, where that f0 compiles the three original/new HIA
sources and both HIA packers write the actual adapters and syscall executable.
The parent publishes only after ECHILD and physical owned-buffer reconciliation.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import shutil
import struct
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from hepta import hia_module_compiler_producer as policy
from experiments.hia_compiler_modules_v5_install.generate_bridge import MAGIC, template
from hepta.hia_program_selfhost import _read, _decode, manifest_value, SOURCE_FILES as LEGACY_SOURCES
from tools.generate_hia_core_json_cli import MAGIC as CLI_MAGIC, template as cli_template
from experiments.hia_compiler_modules_v5_worker.module_seed import read_capsule, materialization

LIMIT = 1 << 20
SOURCE_ROLES = {
    'bridge-packer': 'experiments/hia_compiler_modules_v5_install/bridge_packer.hepta',
    'frontend': 'examples/hia_bootstrap/core_json_frontend.hepta',
    'cli-packer': 'examples/hia_bootstrap/core_json_cli_packer.hepta',
}


def digest(raw):
    return sha256(raw).hexdigest()


def write(path, raw):
    with Path(path).open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def json_file(path, value):
    raw = policy.canonical(value)
    write(path, raw)
    return digest(raw)


def dependencies(output):
    # These two legacy experiments require explicit output custody even for
    # importing the supplied-byte binder. They do not select an Agent backend.
    os.environ['HIA_COMPILER_MODULE_V4_OUTPUT'] = str(output / 'v4-custody')
    os.environ['HIA_COMPILER_MODULE_V5_OUTPUT'] = str(output / 'v5-custody')
    sys.path.insert(0, str(ROOT / 'experiments/hia_compiler_modules_v5'))
    from native_transport_v5 import unpack_linked, public_entry_symbol
    from owned_compiler_adapter import OwnedCompiler
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    return unpack_linked, public_entry_symbol, OwnedCompiler, NativeHiaJsonImage


def child(request_path, pin):
    if not sys.flags.isolated or not sys.dont_write_bytecode:
        raise ValueError('isolated installation child required')
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    request_file = _read(request_path, 65536)
    if digest(request_file.raw) != pin:
        raise ValueError('installation child request pin differs')
    request = _decode(request_file.raw)
    if (set(request) != {'schema', 'source_pins', 'input_sha256', 'whole_core_admission'}
            or request['schema'] != 'hepta.audit.module-worker-install-request.v1'
            or request['source_pins'] != policy.source_pins()):
        raise ValueError('installation request contract differs')
    output = request_path.parent
    snapshots = [(request_file, 65536)]
    snapshots.extend((_read(ROOT / name, LIMIT), LIMIT) for name in policy.SOURCE_FILES)
    inputs = {}
    for name, expected in request['input_sha256'].items():
        if Path(name).name != name or name in {'.', '..'}:
            raise ValueError('unexpected installation input filename')
        maximum = LIMIT
        item = _read(output / name, maximum)
        if digest(item.raw) != expected:
            raise ValueError('installation input changed: ' + name)
        snapshots.append((item, maximum))
        inputs[name] = item.raw
    if digest(inputs['f0.native.linked']) != policy.PAYLOAD_SHA:
        raise ValueError('complete retained module payload differs')
    objects = tuple(inputs[f'compiler_part_{i}.native.o'] for i in range(4))
    if tuple(map(digest, objects)) != policy.OBJECT_SHA:
        raise ValueError('complete retained compiler module objects differ')
    unpack_linked, public_entry_symbol, OwnedCompiler, NativeHiaJsonImage = dependencies(output)
    image, descriptor, abi = unpack_linked(inputs['f0.native.linked'], objects, public_entry_symbol('f0'))
    original = _decode(inputs['module-observation.json'])
    if (abi != original['producer_entry'] or abi != original['pipeline']['entry']
            or digest(image) != policy.IMAGE_SHA or abi['callable_offset'] != policy.ENTRY_OFFSET
            or digest(inputs['reference-classic.image.bin']) != policy.REFERENCE_CLASSIC_SHA):
        raise ValueError('retained original module entry binding differs')
    linked = OwnedCompiler(output, NativeHiaJsonImage(image, digest(image)), image,
                           entry_offset=abi['callable_offset'])
    classic_raw = inputs['reference-classic.image.bin']
    classic = OwnedCompiler(output, NativeHiaJsonImage(classic_raw, digest(classic_raw)), classic_raw)
    observations, paired, images = [], {}, {}
    def progress():
        (output / 'progress.json').write_bytes(policy.canonical({
            'status': 'UNFINALIZED_NATIVE_INSTALLATION_OBSERVATIONS', 'observations': observations}))
    def invoke(engine, name, source, capacity=LIMIT, workspace=LIMIT):
        row, out, work = engine.invoke(name, source, b'\xa5' * capacity, bytes(workspace))
        observations.append(row)
        progress()
        return row, out, work
    for role, source_name in SOURCE_ROLES.items():
        raw = (ROOT / source_name).read_bytes()
        left, left_out, left_work = invoke(classic, 'reference-compile-' + role, raw)
        right, right_out, right_work = invoke(linked, 'module-compile-' + role, raw)
        count = right['core_u32']
        if (not 0 < count <= LIMIT or left['core_u32'] != count
                or left_out != right_out or left_work != right_work
                or right_out[count:] != b'\xa5' * (LIMIT - count)):
            raise AssertionError('module/classic compiler differs: ' + role)
        images[role] = right_out[:count]
        write(output / (role + '.image.bin'), images[role])
        paired[role] = {'source_sha256': digest(raw), 'image_sha256': digest(images[role]),
                        'image_bytes': count, 'full_output_equal': True, 'full_workspace_equal': True,
                        'reference_observation': len(observations) - 2,
                        'module_observation': len(observations) - 1}
    packer = OwnedCompiler(output, NativeHiaJsonImage(images['bridge-packer'], digest(images['bridge-packer'])),
                           images['bridge-packer'])
    bridge_frame = struct.pack('<4Q', MAGIC, len(image), abi['callable_offset'], 0) + image
    write(output / 'bridge.frame.bin', bridge_frame)
    packed, packed_out, _ = invoke(packer, 'native-bridge-pack', bridge_frame)
    prefix, holes = template()
    reference = bytearray(prefix)
    struct.pack_into('<i', reference, holes['call_displacement'],
                     len(prefix) + abi['callable_offset'] - holes['call_displacement'] - 4)
    adapted = packed_out[:packed['core_u32']]
    if (packed['core_u32'] != len(prefix) + len(image)
            or adapted != bytes(reference) + image
            or packed_out[len(adapted):] != b'\xa5' * (LIMIT - len(adapted))):
        raise AssertionError('HIA bridge packer output differs from the exact retained layout')
    write(output / 'adapted-compiler.image.bin', adapted)
    bridge = OwnedCompiler(output, NativeHiaJsonImage(adapted, digest(adapted)), adapted)
    sample = (ROOT / 'examples/hia_bootstrap/bytesum.hepta').read_bytes()
    pairs = []
    for name, source, capacity, workspace in (
        ('valid_sample', sample, LIMIT, LIMIT), ('invalid_source', b'not HIA', LIMIT, LIMIT),
        ('short_output', sample, 16, LIMIT), ('short_workspace', sample, LIMIT, LIMIT - 1)):
        left, left_out, left_work = invoke(linked, 'slot-' + name, source, capacity, workspace)
        right, right_out, right_work = invoke(bridge, 'bridge-' + name, source, capacity, workspace)
        if left['core_u32'] != right['core_u32'] or left_out != right_out or left_work != right_work:
            raise AssertionError('classic bridge differs from its true slot entry: ' + name)
        if name == 'short_output' and (right['core_u32'] != 0xfffffffe or right_out != b'\xa5' * capacity):
            raise AssertionError('short capacity writes output or returns a different status')
        pairs.append({'case': name, 'core_u32': right['core_u32'], 'full_output_equal': True,
                      'full_workspace_equal': True, 'output_sha256': digest(right_out)})
    cli_packer = OwnedCompiler(output, NativeHiaJsonImage(images['cli-packer'], digest(images['cli-packer'])),
                              images['cli-packer'])
    cli_frame = struct.pack('<4Q', CLI_MAGIC, len(images['frontend']), len(adapted), 1)
    cli_frame += images['frontend'] + adapted
    if len(cli_frame) > LIMIT:
        raise AssertionError('unchanged native CLI packer frame limit exceeded')
    write(output / 'cli.frame.bin', cli_frame)
    cli_result, cli_out, _ = invoke(cli_packer, 'native-cli-pack', cli_frame)
    cli = cli_out[:cli_result['core_u32']]
    from hepta.hia_program_selfhost import _inspect_executable
    _inspect_executable(cli)
    if cli_out[len(cli):] != b'\xa5' * (LIMIT - len(cli)):
        raise AssertionError('HIA CLI packer wrote beyond its returned extent')
    write(output / 'hia-core-json', cli)
    for snapshot, maximum in snapshots:
        if _read(snapshot.path, maximum) != snapshot:
            raise ValueError('installation input/source changed while child executed')
    report = {
        'schema': 'hepta.audit.module-worker-install-native.v1',
        'status': 'NATIVE_BRIDGE_AND_CORE_JSON_FILTER_BUILT', 'source_pins': request['source_pins'],
        'module_entry': abi, 'module_descriptor_sha256': digest(descriptor),
        'whole_core_admission': request['whole_core_admission'],
        'paired_images': paired, 'bridge_pairs': pairs, 'observations': observations,
        'native_calls': len(observations), 'all_retained_inputs_unchanged': True,
        'compiler_image_sha256': digest(adapted), 'cli_sha256': digest(cli),
        'cli_bytes': len(cli), 'all_input_refinement_proved': False,
        'full_cold_qualification_passed': False, 'production_activated': False,
    }
    json_file(output / 'build-observations.json', report)
    print(json.dumps({'status': report['status'], 'native_calls': len(observations),
                      'cli_bytes': len(cli), 'cli_sha256': digest(cli)}), flush=True)


def reconcile_owned(directory, observations):
    for row in observations:
        for role in ('output', 'workspace'):
            path = directory / row[role + '_storage']
            before = _read(path, LIMIT + 32)
            info = os.stat(path, follow_symlinks=False)
            identity = {'dev': info.st_dev, 'ino': info.st_ino, 'mode': info.st_mode,
                        'uid': info.st_uid, 'gid': info.st_gid, 'nlink': info.st_nlink,
                        'size': info.st_size}
            if identity != row[role + '_identity'] or _read(path, LIMIT + 32) != before:
                raise AssertionError('parent observed different physical owned storage')
            raw = before.raw
            if (raw[:16] != b'\xa7' * 16 or raw[-16:] != b'\x7a' * 16
                    or digest(raw[16:-16]) != row[role + '_sha256']):
                raise AssertionError('parent observed different complete owned bytes')


def build(archive, historical, output, *, seed_capsule=None):
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    native = output / 'native'
    native.mkdir(mode=0o700)
    if seed_capsule is not None:
        if archive is not None or historical is not None:
            raise ValueError('seed capsule and full original archive inputs are mutually exclusive')
        for name, raw in read_capsule(seed_capsule).items():
            write(native / name, raw)
    else:
        archive_bytes = _read(archive, 13235503).raw
        if len(archive_bytes) != 13235503 or digest(archive_bytes) != policy.ARCHIVE_SHA:
            raise ValueError('retained source archive pin differs')
        import io
        with zipfile.ZipFile(io.BytesIO(archive_bytes)) as z:
            for name in ('f0.native.linked', *(f'compiler_part_{i}.native.o' for i in range(4))):
                raw = z.read('passed-r2/native/' + name)
                if len(raw) > LIMIT:
                    raise ValueError('retained image exceeds fixed capacity')
                write(native / name, raw)
            write(native / 'module-observation.json', z.read('passed-r2/native/native-result.json'))
            write(native / 'reference-classic.image.bin',
                  z.read('passed-r2/native/complete_original_compiler.produced.image.bin'))
        for target_name in policy.HISTORICAL_SOURCES.values():
            write(native / target_name, _read(historical / target_name, LIMIT).raw)
    old = _decode((native / 'module-observation.json').read_bytes())
    for source_name, target_name in policy.HISTORICAL_SOURCES.items():
        raw = (native / target_name).read_bytes()
        key = '/workspace/scratch/bb66f07966d4/selfhost/repo/' + source_name
        if digest(raw) != old['source_pins'][key]:
            raise ValueError('historical source copy does not match the original module observation')
    pinned_inputs = {p.name: digest(p.read_bytes()) for p in native.iterdir() if p.is_file()}
    from hepta.hia_agent_assembly import assemble_program
    admitted = {}
    for role, name in {**SOURCE_ROLES, 'complete-original-compiler': 'examples/hia_bootstrap/selfhost.hepta'}.items():
        raw = (ROOT / name).read_bytes()
        checked = assemble_program(raw)
        doc = checked.as_dict()
        admitted[role] = {'source_sha256': digest(raw), 'core_sha256': checked.sha256,
                          'functions': len(doc['functions']),
                          'blocks': sum(len(f['blocks']) for f in doc['functions']),
                          'operations': sum(len(b['ops']) for f in doc['functions'] for b in f['blocks'])}
    if tuple(admitted['complete-original-compiler'][k] for k in ('functions', 'blocks', 'operations')) != (126, 1515, 8141):
        raise ValueError('complete original compiler structure differs')
    request = {'schema': 'hepta.audit.module-worker-install-request.v1',
               'source_pins': policy.source_pins(), 'input_sha256': pinned_inputs,
               'whole_core_admission': admitted}
    request_path = native / 'request.json'
    pin = json_file(request_path, request)
    from tools.hia_selfhost_process_owner import run_owned
    owner = run_owned([sys.executable, '-I', '-B', str(Path(__file__).resolve()),
                       '--child', str(request_path), '--request-sha256', pin],
                      cwd=native, env={'PATH': os.defpath, 'TMPDIR': str(output),
                                      'PYTHONDONTWRITEBYTECODE': '1'},
                      stdout_path=native / 'child.stdout.raw', stderr_path=native / 'child.stderr.raw',
                      receipt_path=native / 'native-owner.json', qualification_seconds=20)
    json_file(output / 'experiment.json', {'owner': owner, 'full_cold_qualification_passed': False})
    if (owner.get('returncode') != 0 or owner['timed_out']
            or not owner['exit_observed_before_deadline'] or not owner['cleanup']['complete']
            or not owner['cleanup']['observed_echild'] or not owner['cleanup']['leader_reaped']):
        raise RuntimeError('native installation child did not complete its original owned budget')
    observed = _decode((native / 'build-observations.json').read_bytes())
    reconcile_owned(native, observed['observations'])
    if policy.source_pins() != request['source_pins']:
        raise ValueError('installation source changed before publication')
    install = output / 'installation'
    install.mkdir(mode=0o700)
    files = {}
    for name in policy.IMAGE_FILES + policy.RECORD_FILES:
        raw = (native / name).read_bytes()
        write(install / name, raw)
        files[name] = {'sha256': digest(raw), 'bytes': len(raw)}
    (install / 'hia-core-json').chmod(0o700)
    old_manifest = manifest_value(install / 'hia-core-json',
        compiler_sha256=files['adapted-compiler.image.bin']['sha256'],
        frontend_sha256=files['frontend.image.bin']['sha256'],
        packer_sha256=files['cli-packer.image.bin']['sha256'], cold_report_sha256=None,
        source_sha256={name: request['source_pins'][name] for name in LEGACY_SOURCES})
    base_pin = json_file(install / 'compiler-manifest.json', old_manifest)
    prefix, holes = template()
    cli_prefix, _ = cli_template()
    image_bytes = len((native / 'f0.native.linked').read_bytes()) - 256
    image = (native / 'f0.native.linked').read_bytes()[:image_bytes]
    provenance = {
        'schema': policy.PROVENANCE_SCHEMA, 'files': files,
        'source_sha256': request['source_pins'], 'scope': policy.installation_scope(),
        'inputs': {'source_archive_sha256': policy.ARCHIVE_SHA,
            'module_observation_sha256': files['module-observation.json']['sha256'],
            'reference_classic_sha256': policy.REFERENCE_CLASSIC_SHA,
            'historical_source_copies': policy.HISTORICAL_SOURCES,
            'archive_copy_preserves_original_physical_custody': False,
            'new_execution_uses_fresh_owned_inputs': True,
            'materialization': materialization(seed_capsule is not None)},
        'layout': {'bridge_prefix_bytes': len(prefix),
            'bridge_call_displacement_offset': holes['call_displacement'],
            'module_image_bytes': image_bytes, 'module_entry_offset': policy.ENTRY_OFFSET,
            'adapted_entry_target_offset': len(prefix) + policy.ENTRY_OFFSET,
            'module_wrapper_hex': image[policy.ENTRY_OFFSET:policy.ENTRY_OFFSET + 13].hex(),
            'frontend_offset': len(cli_prefix), 'frontend_bytes': files['frontend.image.bin']['bytes'],
            'compiler_offset': len(cli_prefix) + files['frontend.image.bin']['bytes'],
            'compiler_bytes': files['adapted-compiler.image.bin']['bytes'],
            'cli_bytes': files['hia-core-json']['bytes'],
            'compiler_image_sha256': files['adapted-compiler.image.bin']['sha256'],
            'cli_sha256': files['hia-core-json']['sha256'], 'module_entry': observed['module_entry']},
    }
    provenance_pin = json_file(install / 'installation-provenance.json', provenance)
    manifest = {'schema': policy.SCHEMA, 'profile': policy.PROFILE, 'target': policy.TARGET,
                'legacy_manifest_sha256': base_pin, 'provenance_sha256': provenance_pin,
                'source_sha256': request['source_pins'], 'qualification': 'development'}
    manifest_path = install / 'module-manifest.json'
    manifest_pin = json_file(manifest_path, manifest)
    selected = policy.ModuleSelection(manifest_path, manifest_pin)
    report = {'status': 'EXPLICIT_MODULE_CLASSIC_INSTALLATION_BUILT',
              'manifest': str(manifest_path), 'manifest_sha256': manifest_pin,
              'producer': selected.identity(), 'native_calls': observed['native_calls'],
              'native_owner_sha256': files['native-owner.json']['sha256'],
              'new_owned_storage_reconciled_after_ECHILD': True}
    json_file(output / 'installation-result.json', report)
    print(json.dumps({'status': report['status'], 'manifest_sha256': manifest_pin,
                      'native_calls': report['native_calls']}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--child', type=Path)
    parser.add_argument('--request-sha256')
    parser.add_argument('--archive', type=Path)
    parser.add_argument('--seed-capsule', type=Path)
    parser.add_argument('--historical', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.child:
        child(args.child, args.request_sha256)
    else:
        if args.output is None:
            raise ValueError('fresh output required')
        if args.seed_capsule is not None:
            if args.archive is not None or args.historical is not None:
                raise ValueError('seed capsule cannot mix with full archived inputs')
            build(None, None, args.output.resolve(), seed_capsule=args.seed_capsule.absolute())
        else:
            if args.archive is None or args.historical is None:
                raise ValueError('explicit archived inputs and historical source copies required')
            build(args.archive.absolute(), args.historical.absolute(), args.output.resolve())


if __name__ == '__main__':
    main()

