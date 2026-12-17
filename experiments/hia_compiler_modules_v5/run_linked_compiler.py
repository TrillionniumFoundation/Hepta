"""Execute the real linked compiler with owned three-resource inputs.

Compare the complete original native compiler through its classic ABI against
the modular compiler through its new slot ABI. Preserve every output/workspace
byte, then exercise actual self-generation and a causal wrapper-source mutation.
This is finite native evidence, not the repository's full cold release gate.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workspace_v5 import HERE, REPO
from native_transport_v5 import unpack_linked, public_entry_symbol, MEMORY_AUTHORITY
from owned_compiler_adapter import OwnedCompiler, LIMIT
from run_native_admission import ORIGINAL_SOURCE, PINNED_CLASSIC
from run_native_pipeline import pins as pipeline_pins, digest, write_json
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_native_helpers import _read, _decode, native_helpers_scope_active
from tools.qualify_hia_selfhost import SAMPLE, invalid_sources, readonly_call_source, mutate_compiler, hash_reference
from tools.hia_selfhost_bulk import bulk_cases, fixture_source
from tools.hia_selfhost_contract import CONTRACT_PATH


def source_pins():
    result = pipeline_pins()
    for name in ('experiments/hia_compiler_modules_v5/owned_compiler_adapter.py',
                 'experiments/hia_compiler_modules_v5/run_linked_compiler.py',
                 'tests/hia_borrowed_cfg_owned_adapter.py', 'tools/qualify_hia_selfhost.py',
                 'tools/hia_selfhost_bulk.py', 'tools/hia_selfhost_cases.py',
                 'examples/hia_bootstrap/bytesum.hepta',
                 'tools/hia_selfhost_contract.py', CONTRACT_PATH):
        path = REPO / name
        result[str(path)] = digest(path.read_bytes())
    return result


def cases():
    sample = SAMPLE.read_bytes()
    rows = []
    def add(name, source, *, capacity=LIMIT, workspace=LIMIT, fill=0, expected='accepted'):
        rows.append({'name': name, 'source': source, 'capacity': capacity,
                     'workspace': workspace, 'fill': fill, 'expected': expected})
    add('bytesum', sample)
    add('bytesum_dirty_workspace', sample, fill=0x5a)
    add('zero_output', sample, capacity=0, expected=0xfffffffe)
    add('short_output', sample, capacity=16, expected=0xfffffffe)
    add('zero_workspace', sample, workspace=0, expected=0xfffffffe)
    add('short_workspace', sample, workspace=LIMIT - 1, expected=0xfffffffe)
    add('readonly_call_alias', readonly_call_source())
    for name, source in invalid_sources(sample).items():
        add('invalid_' + name, source, expected=0xffffffff)
    used = set()
    for case in bulk_cases():
        if case['opcode'] not in used:
            source = fixture_source(case)
            add('compile_' + case['opcode'].replace('.', '_'), source.encode() if isinstance(source, str) else source)
            used.add(case['opcode'])
    add('complete_original_compiler', (REPO / 'examples/hia_bootstrap/selfhost.hepta').read_bytes())
    return rows


def child(request_path, expected_sha):
    if not sys.flags.isolated or not sys.dont_write_bytecode or native_helpers_scope_active():
        raise ValueError('isolated explicit linked compiler worker required')
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    request = _read(request_path, 65536)
    if digest(request.raw) != expected_sha:
        raise ValueError('linked compiler request SHA differs')
    value = _decode(request.raw)
    if (set(value) != {'schema', 'source_pins', 'pipeline', 'pipeline_sha256', 'classic_image',
                       'classic_sha256', 'memory_authority', 'cases'}
            or value['schema'] != 'hepta.audit.linked-classic-compiler-request.v5'
            or value['source_pins'] != source_pins() or value['memory_authority'] != MEMORY_AUTHORITY
            or value['classic_sha256'] != PINNED_CLASSIC):
        raise ValueError('linked compiler request contract differs')
    output = request_path.parent
    pipeline = Path(value['pipeline'])
    build_file = _read(pipeline / 'native-result.json', 262144)
    if digest(build_file.raw) != value['pipeline_sha256']:
        raise ValueError('native pipeline record differs')
    build = _decode(build_file.raw)
    if (build['status'] != 'V5_FULL_ORIGINAL_COMPILER_NATIVE_GRAPH_FRONTEND_OBJECT_LINK_PASS'
            or build['source_pins'] != pipeline_pins() or build['linked_entry_executed'] is not False
            or build['retained_inputs_unchanged'] is not True or build['graph']['all_original_bodies_unchanged'] is not True
            or build['graph']['functions'] != 126 or build['graph']['calls'] != 1805 or build['graph']['imports'] != 122):
        raise ValueError('complete source-bound native pipeline required')
    objects = tuple(_read(pipeline / (row['module'] + '.native.o'), LIMIT) for row in build['modules'])
    if any(digest(obj.raw) != row['object_sha256'] for obj, row in zip(objects, build['modules'], strict=True)):
        raise ValueError('retained original native module object differs')
    payload = _read(pipeline / 'f0.native.linked', 8 << 20)
    image, _descriptor, abi = unpack_linked(payload.raw, tuple(obj.raw for obj in objects), public_entry_symbol('f0'))
    if abi != build['entry'] or digest(payload.raw) != build['linked_payload_sha256']:
        raise ValueError('actual linked f0 layout or object binding differs')
    classic_file = _read(Path(value['classic_image']), LIMIT)
    if digest(classic_file.raw) != PINNED_CLASSIC:
        raise ValueError('retained classic native compiler differs')
    snapshots = [(_read(Path(path), 2 << 20), 2 << 20) for path in value['source_pins']]
    snapshots += [(build_file, 262144), (payload, 8 << 20), (classic_file, LIMIT), *((obj, LIMIT) for obj in objects)]
    linked = OwnedCompiler(output, NativeHiaJsonImage(image, abi['image_sha256']), image, entry_offset=abi['callable_offset'])
    classic = OwnedCompiler(output, NativeHiaJsonImage(classic_file.raw, PINNED_CLASSIC), classic_file.raw)
    observations, pairs = [], []
    def save_progress():
        (output / 'progress.json').write_text(json.dumps({'status': 'UNFINALIZED_NATIVE_OBSERVATIONS',
            'observations': observations, 'pairs': pairs, 'full_cold_qualification_passed': False}, indent=2) + '\n')
    self_image = None
    sample_image = None
    actual_cases = cases()
    if len(actual_cases) != len(value['cases']):
        raise ValueError('linked compiler input inventory differs')
    for case, expected in zip(actual_cases, value['cases'], strict=True):
        name, source = case['name'], case['source']
        metadata = {key: val for key, val in case.items() if key != 'source'} | {'source_sha256': digest(source)}
        if metadata != expected or (output / (name + '.source.bin')).read_bytes() != source:
            raise ValueError('exact compiler input or case policy differs')
        initial_out = b'\xa5' * case['capacity']; initial_work = bytes([case['fill']]) * case['workspace']
        old, old_out, old_work = classic.invoke('classic-' + name, source, initial_out, initial_work)
        new, new_out, new_work = linked.invoke('linked-' + name, source, initial_out, initial_work)
        observations += [old, new]
        if old['core_u32'] != new['core_u32'] or old_out != new_out or old_work != new_work:
            write_json(output / 'failed-comparison.json', {'case': metadata, 'classic': old, 'linked': new,
                       'outputs_equal': old_out == new_out, 'workspaces_equal': old_work == new_work})
            raise AssertionError('linked original compiler differs from native classic: ' + name)
        result = new['core_u32']
        if (case['expected'] == 'accepted' and not 0 < result <= case['capacity']
                or type(case['expected']) is int and result != case['expected']):
            raise AssertionError('compiler case result differs from independent expected acceptance: ' + name)
        if result >= 0xfffffffe and new_out != initial_out:
            raise AssertionError('compiler refusal changed output: ' + name)
        pairs.append(metadata | {'core_u32': result, 'output_sha256': digest(new_out),
                                  'workspace_sha256': digest(new_work), 'complete_buffers_equal': True})
        save_progress()
        if name == 'bytesum': sample_image = new_out[:result]
        if name == 'complete_original_compiler': self_image = new_out[:result]
    if self_image is None or sample_image is None:
        raise AssertionError('actual self-compiled and sample images required')
    original_source = (REPO / 'examples/hia_bootstrap/selfhost.hepta').read_bytes()
    if digest(original_source) != ORIGINAL_SOURCE:
        raise ValueError('original self source changed')
    initial_out, initial_work = b'\xa5' * LIMIT, bytes(LIMIT)
    (output / 'self-B1.image.bin').write_bytes(self_image)
    generations = [{'generation': 'B1', 'producer': 'linked-original-f0', 'bytes': len(self_image), 'sha256': digest(self_image)}]
    last = self_image
    for name in ('B2', 'B3'):
        engine = OwnedCompiler(output, NativeHiaJsonImage(last, digest(last)), last)
        record, out, _work = engine.invoke('self-' + name, original_source, initial_out, initial_work)
        observations.append(record)
        save_progress()
        if not 0 < record['core_u32'] <= LIMIT:
            raise AssertionError('native self generation rejected the complete original compiler')
        current = out[:record['core_u32']]
        (output / ('self-' + name + '.image.bin')).write_bytes(current)
        if current != self_image:
            raise AssertionError('full-source native fixed point differs at ' + name)
        generations.append({'generation': name, 'producer_sha256': digest(last), 'bytes': len(current), 'sha256': digest(current)})
        last = current
    stable = OwnedCompiler(output, NativeHiaJsonImage(last, digest(last)), last)
    record, out, _work = stable.invoke('self-B3-sample', SAMPLE.read_bytes(), initial_out, initial_work)
    observations.append(record)
    save_progress()
    if out[:record['core_u32']] != sample_image:
        raise AssertionError('self-produced compiler cannot reproduce the independent sample image')
    mutated_source = mutate_compiler(original_source)
    (output / 'wrapper-mutated.hepta').write_bytes(mutated_source)
    mutation, last = [], self_image
    images = []
    for name in ('M1', 'M2', 'M3'):
        engine = OwnedCompiler(output, NativeHiaJsonImage(last, digest(last)), last)
        record, out, _work = engine.invoke('mutation-' + name, mutated_source, initial_out, initial_work)
        observations.append(record)
        save_progress()
        if not 0 < record['core_u32'] <= LIMIT:
            raise AssertionError('native generation rejected the explicit wrapper source mutation')
        current = out[:record['core_u32']]
        (output / (name + '.image.bin')).write_bytes(current)
        mutation.append({'generation': name, 'producer_sha256': digest(last),
                         'source_sha256': digest(mutated_source), 'bytes': len(current), 'sha256': digest(current)})
        images.append(current); last = current
    if images[0] == images[1] or images[1] != images[2] or images[0] == self_image:
        raise AssertionError('causal compiler-source mutation or successor fixed point differs')
    if (self_image[:8] != bytes.fromhex('554889e54883ec40')
            or images[0][:8] != bytes.fromhex('554889e54883ec40')
            or images[2][:8] != bytes.fromhex('554889e54883ec50')):
        raise AssertionError('wrapper source mutation did not reach its exact machine instruction')
    mutated = OwnedCompiler(output, NativeHiaJsonImage(last, digest(last)), last)
    record, out, _work = mutated.invoke('mutation-sample', SAMPLE.read_bytes(), initial_out, initial_work)
    observations.append(record)
    save_progress()
    if not 0 < record['core_u32'] <= LIMIT:
        raise AssertionError('mutated compiler failed sample compilation')
    produced_sample = out[:record['core_u32']]
    (output / 'mutated-sample.image.bin').write_bytes(produced_sample)
    if produced_sample == sample_image:
        raise AssertionError('source mutation did not affect later sample emission')
    sample_engine = OwnedCompiler(output, NativeHiaJsonImage(produced_sample, digest(produced_sample)), produced_sample)
    behavior = []
    for index, data in enumerate((b'', b'Hepta HIA native compiler v5', bytes(range(256)))):
        record, out, work = sample_engine.invoke('sample-run-' + str(index), data, b'\xa5', b'\x00')
        observations.append(record)
        save_progress()
        expected_byte = bytes([hash_reference(data) & 255])
        if record['core_u32'] != hash_reference(data) or out != expected_byte or work != expected_byte:
            raise AssertionError('native compiler-produced sample disagrees with independent hash oracle')
        behavior.append({'input_sha256': digest(data), 'expected': hash_reference(data), 'observed': record['core_u32']})
    for snapshot, maximum in snapshots:
        if _read(snapshot.path, maximum) != snapshot:
            raise ValueError('retained linked compiler input changed')
    if _read(request_path, 65536) != request:
        raise ValueError('linked compiler request changed')
    report = {'schema': 'hepta.audit.linked-classic-compiler.v5',
              'status': 'FULL_ORIGINAL_COMPILER_NATIVE_DIFFERENTIAL_SELF_GENERATION_AND_MUTATION_PASS',
              'pairs': pairs, 'observations': observations, 'self_generations': generations,
              'mutation_generations': mutation, 'produced_sample_behavior': behavior,
              'native_calls': len(observations), 'entry': abi, 'source_pins': value['source_pins'],
              'build_sha256': value['pipeline_sha256'], 'memory_authority': MEMORY_AUTHORITY,
              'all_input_refinement_proved': False, 'production_activated': False,
              'full_cold_qualification_passed': False, 'linked_entry_executed': True,
              'os_entry_called': False, 'three_resources_have_disjoint_owned_backings': True,
              'retained_inputs_unchanged': True, 'ordinary_RX_loader_reused': True,
              'ordinary_owned_mutable_regions_reused': True}
    write_json(output / 'native-result.json', report)
    print(json.dumps({'status': report['status'], 'paired_cases': len(pairs), 'native_calls': len(observations)}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--child', type=Path)
    parser.add_argument('--request-sha256')
    parser.add_argument('--pipeline', type=Path)
    parser.add_argument('--classic-image', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.child is not None:
        child(args.child, args.request_sha256); return
    if args.pipeline is None or args.classic_image is None or args.output is None:
        raise ValueError('explicit pipeline, pinned classic image and fresh output are required')
    output = args.output.resolve(); output.mkdir(mode=0o700, parents=True, exist_ok=False)
    metadata = []
    for case in cases():
        (output / (case['name'] + '.source.bin')).write_bytes(case['source'])
        metadata.append({key: value for key, value in case.items() if key != 'source'} | {'source_sha256': digest(case['source'])})
    request = {'schema': 'hepta.audit.linked-classic-compiler-request.v5', 'source_pins': source_pins(),
               'pipeline': str(args.pipeline.resolve()), 'pipeline_sha256': digest((args.pipeline / 'native-result.json').read_bytes()),
               'classic_image': str(args.classic_image.resolve()), 'classic_sha256': PINNED_CLASSIC,
               'memory_authority': MEMORY_AUTHORITY, 'cases': metadata}
    path = output / 'request.json'; request_sha = write_json(path, request)
    from tools.hia_selfhost_process_owner import run_owned
    result = run_owned([sys.executable, '-I', '-B', str(Path(__file__).resolve()), '--child', str(path),
                        '--request-sha256', request_sha], cwd=output,
                       env={'PATH': os.defpath, 'PYTHONDONTWRITEBYTECODE': '1',
                            'HIA_COMPILER_MODULE_V4_OUTPUT': os.environ['HIA_COMPILER_MODULE_V4_OUTPUT'],
                            'HIA_COMPILER_MODULE_V5_OUTPUT': str(HERE)},
                       stdout_path=output / 'child.stdout.raw', stderr_path=output / 'child.stderr.raw',
                       receipt_path=output / 'owner.json', qualification_seconds=20)
    passed = (result['exit_observed_before_deadline'] and not result['timed_out']
              and result['cleanup']['complete'] and result['cleanup']['observed_echild'] and result.get('returncode') == 0)
    if passed:
        # No parent inspection of shared mutable data occurs before ECHILD.
        observed = _decode((output / 'native-result.json').read_bytes())
        for row in observed['observations']:
            for role in ('output', 'workspace'):
                storage = output / row[role + '_storage']
                captured = _read(storage, LIMIT + 32)
                current = os.stat(storage, follow_symlinks=False)
                identity = {'dev': current.st_dev, 'ino': current.st_ino, 'mode': current.st_mode,
                            'uid': current.st_uid, 'gid': current.st_gid, 'nlink': current.st_nlink,
                            'size': current.st_size}
                if identity != row[role + '_identity'] or _read(storage, LIMIT + 32) != captured:
                    raise AssertionError('parent observed different physical owned storage after cleanup')
                raw = captured.raw
                if raw[:16] != b'\xa7' * 16 or raw[-16:] != b'\x7a' * 16 or digest(raw[16:-16]) != row[role + '_sha256']:
                    raise AssertionError('parent observed different guarded bytes after cleanup')
    write_json(output / 'experiment.json', {'status': 'PASS' if passed else 'FAIL', 'owner': result,
                                           'full_cold_qualification_passed': False, 'production_activated': False})
    print(json.dumps({'status': 'PASS' if passed else 'FAIL', 'returncode': result.get('returncode'),
                      'timed_out': result['timed_out']}))
    if not passed:
        print((output / 'child.stderr.raw').read_text()[-5000:])
        raise SystemExit(1)


if __name__ == '__main__':
    main()
