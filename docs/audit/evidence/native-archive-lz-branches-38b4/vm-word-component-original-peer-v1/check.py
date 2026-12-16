"""Read fixed, already completed VM component evidence. Never execute a product."""
from pathlib import Path
import ast
import copy
import gzip
import hashlib
import json
import os
import re
import stat
import struct

BASE = Path('/workspace/scratch/38b49c2e4241/native-continuation-001')
ROOT = BASE.parent / 'root-vm-word-001'
OUT = Path(__file__).resolve().parent
READ = {}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def physical(st):
    return [st.st_dev, st.st_ino, st.st_mode, st.st_nlink, st.st_uid, st.st_gid,
            st.st_size, st.st_mtime_ns, st.st_ctime_ns]


def read(path, expected=None):
    path = Path(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode), 'nonregular data input: ' + str(path))
        chunks = []
        while chunk := os.read(fd, 1024 * 1024):
            chunks.append(chunk)
        after = os.fstat(fd)
    finally:
        os.close(fd)
    require(physical(before) == physical(after), 'input changed during complete read: ' + str(path))
    raw = b''.join(chunks)
    actual = pin(raw)
    if expected is not None:
        require(all(actual[k] == expected[k] for k in actual), 'fixed content mismatch: ' + str(path))
    row = {'path': str(path), **actual, 'physical': physical(after), 'mode': stat.S_IMODE(after.st_mode)}
    if str(path) in READ:
        require(READ[str(path)] == row, 're-read identity changed: ' + str(path))
    READ[str(path)] = row
    return raw


def git_read(path, sha):
    raw = read(path)
    require(pin(raw)['git_blob'] == sha, 'fixed Git object differs: ' + str(path))
    return raw


def js(path):
    return json.loads(read(path))


def content_pin(row):
    return {key: row[key] for key in ('bytes', 'sha256', 'git_blob')}


def differences(a, b, path=()):
    if type(a) is not type(b):
        return [(path, a, b)]
    if isinstance(a, dict):
        require(a.keys() == b.keys(), 'different dictionary shape')
        return [d for k in a for d in differences(a[k], b[k], path + (k,))]
    if isinstance(a, list):
        require(len(a) == len(b), 'different list length')
        return [d for i, (x, y) in enumerate(zip(a, b)) for d in differences(x, y, path + (i,))]
    return [] if a == b else [(path, a, b)]


def functions(raw):
    matches = list(re.finditer(rb'^fn (f[0-9]+)\b', raw, re.M))
    require(len(matches) == 86, 'actual HIA function inventory differs')
    return {m.group(1).decode(): raw[m.start():matches[i + 1].start() if i + 1 < len(matches) else len(raw)]
            for i, m in enumerate(matches)}


def main():
    observer = git_read(ROOT / 'observe.py', '58094bde36e1e83a503302e5f1623aea25af7c7b')
    git_read(ROOT / 'component_runner.py', '3a57f26b25e0df48c3c67553f5c823b8d1185729')
    git_read(ROOT / 'observation_io.py', 'e05f32426fd720e2141bb1f918d1bfe2aa29ed3e')
    owner_raw = git_read(ROOT / 'hia_selfhost_process_owner.py', '6f600ab75894859b9840c0311cc8891a67b6c53a')
    cfg = json.loads(git_read(ROOT / 'INPUTS.json', 'be3e9f48ecb0d216a2ae9260f5f9ca07bb9b138c'))
    require((cfg['build_calls'], cfg['component_call_seconds'], cfg['qualification_seconds'], cfg['cleanup_seconds'])
            == (24, 20, 180, 3), 'original limits changed')
    require(cfg['source_head'] == '27cf72205df9af0c740f13c1f54acc078ee2b0df', 'source head changed')
    require(len(cfg['inputs']) == 17, 'fixed input count changed')
    values = {name: read(row['path'], row) for name, row in cfg['inputs'].items()}
    source_map = {row['path']: row for row in json.loads(gzip.decompress(read(
        BASE / 'fullcold-original-001/readback/members/observation/SOURCE_BEFORE.json.gz')))}
    for key in ('old_owned_hia', 'old_30m_hia', 'word_owned_hia', 'word_30m_hia'):
        path = Path(cfg['inputs'][key]['path']).relative_to(ROOT / 'sources').as_posix()
        require(pin(values[key]) == content_pin(source_map[path]), 'HIA source is not exact 27cf source')
    stage = read(ROOT / 'reference-sources/generate_hia_cold_toolchain_build.py',
                 source_map['tools/generate_hia_cold_toolchain_build.py'])
    read(ROOT / 'reference-sources/hia_reference_word_access.py', source_map['tools/hia_reference_word_access.py'])
    stage_ast = ast.parse(stage)
    stage_vms = next(n for n in stage_ast.body if isinstance(n, ast.FunctionDef) and n.name == 'stage_vms')
    original_word_checks = [ast.literal_eval(n.args[1]) for n in ast.walk(stage_vms)
                            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                            and n.func.attr == 'word' and len(n.args) == 3]
    require(sorted(original_word_checks) == [0, 56], 'original word assertions differ')
    require(b'p.word(projected, 56, 0)' in stage, 'original offset 56 assertion absent')
    require(b'projected[56:64]' not in observer, 'original observer no longer has documented omission')
    hia_changed = []
    for old_key, new_key in [('old_owned_hia', 'word_owned_hia'), ('old_30m_hia', 'word_30m_hia')]:
        old, new = functions(values[old_key]), functions(values[new_key])
        require(old.keys() == new.keys(), 'HIA names differ')
        changed = [name for name in old if old[name] != new[name]]
        require(changed == ['f81', 'f82', 'f83'], 'HIA changes outside the three existing helpers')
        for name in changed:
            require(old[name].splitlines()[0] == new[name].splitlines()[0], 'HIA helper signature changed')
        hia_changed.append({'old': old_key, 'new': new_key, 'functions': 86, 'unchanged': 83, 'changed': changed})

    targets = {}
    for phase, expected_sha, indices in [
            ('reference-chain', '34317e22cc1fb938716e74f2f43d92b2a095fd58', [365, 527]),
            ('base', 'c48107eb8ad613d007f19cc193148837a7f641d3', [3141])]:
        doc = json.loads(git_read(BASE / 'target-path-source-001' / (phase + '-TARGETS.json'), expected_sha))
        for node in indices:
            row, = [r for r in doc['analysis']['calls'] if r['node_index'] == node]
            case = ('base' if phase == 'base' else 'chain') + str(node)
            require(row['status'] == 0 and row['seconds'] == 20, 'original actual input status or deadline differs')
            require(pin(values[case + '_input']) == row['input']['pin'], 'actual hot input differs')
            require(pin(values[case + '_stdout']) == row['streams']['stdout'], 'golden is not original full stdout')
            old_image = 'old_30m_elf' if phase == 'base' else 'old_owned_elf'
            require(pin(values[old_image]) == row['image']['pin'], 'old comparison image differs')
            require(row['streams']['stderr']['bytes'] == 0, 'original stderr is not empty')
            targets[case] = row

    build_metadata = js(BASE / 'target-path-source-001/vm-build-originals-001/READBACK.json')
    # The fixed images were independently extracted from the complete original s3 journal.
    expected_images = {
        'assembly': ('tmp-cold-assembly.elf', '7687241bba68182d25f83e7a94bb05c173541016'),
        'vm_backend': ('seed-vm.elf', '69bb13644c7072a19a54101bee2837eecae73408'),
        'linker': ('cold_reference_kernel_linker.elf', 'b3d69b9a0129ce1dfc3b5270863b7134b35690b8'),
        'packer': ('owned_reference_cli_packer.elf', 'b026286b255d05c584759232643a445367f6eec9'),
    }
    for key, (filename, sha) in expected_images.items():
        require(values[key] == git_read(BASE / 'target-path-source-001/vm-build-originals-001' / filename, sha),
                'stage 3 actual image differs')
    require(pin(values['projector'])['git_blob'] == 'bb7477ab9733433b89bcb825346544abdb82e0a0',
            'actual original projector differs')

    attempt = ROOT / 'attempt001'
    outer = json.loads(git_read(attempt / 'RESULT.json', 'e1e145bc604896282ad1aa95bdad45560f0c14ba'))
    component_raw = git_read(attempt / 'component/RESULT.json', '77f2c56f06cdcacc09a9f8950b8382c8b29a1067')
    component = json.loads(component_raw)
    require(pin(component_raw) == outer['component_result'], 'outer-to-component link differs')
    require(outer['success'] is True and component['success'] is True, 'original observation failed')
    require(outer['whole_cold_qualified'] is component['whole_cold_qualified'] is False, 'unexpected cold qualification')
    maps = [js(attempt / suffix) for suffix in ('INPUTS_BEFORE.json', 'INPUTS_AFTER.json',
                                               'component/INPUTS_BEFORE.json', 'component/INPUTS_AFTER.json')]
    require(all(m == maps[0] and not m['errors'] for m in maps), 'complete four fixed input maps differ')
    require(len(maps[0]['files']) == 26, 'actual complete frozen input inventory differs')
    for path, recorded in maps[0]['files'].items():
        read(path, recorded)
        require(READ[path]['physical'] == recorded['physical'], 'fixed input physical identity changed')
        for parent, recorded_stat in recorded['parents'].items():
            st = os.lstat(parent)
            require([st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid] == recorded_stat,
                    'fixed parent identity changed')
    owner = js(attempt / 'owner.json')
    actual_owner = {k: v for k, v in outer['owner'].items() if k not in ('receipt_sha256', 'supervisor_returncode')}
    require(owner == actual_owner, 'outer owner receipt JSON differs')
    require(owner['implementation_sha256'] == hashlib.sha256(owner_raw).hexdigest(), 'owner implementation pin differs')
    require(owner['status'] == 'OWNED_PROCESS_COMPLETED' and owner['returncode'] == 0
            and owner['qualification_seconds'] == 180 and owner['cleanup_seconds'] == 3
            and not owner['timed_out'] and owner['exit_observed_before_deadline'], 'original owner failed')
    require(owner['cleanup']['complete'] and owner['cleanup']['observed_echild']
            and owner['cleanup']['leader_reaped'] and not owner['cleanup']['deadline_exceeded']
            and not owner['cleanup']['errors'] and owner['cleanup']['elapsed_ns'] < 3000000000,
            'original cleanup failed')
    request = read(attempt / 'owner.json.request.json')
    require(hashlib.sha256(request).hexdigest() == owner['request_sha256'], 'owner request pin differs')

    calls = component['calls']
    require(len(calls) == 30 and len({r['label'] for r in calls}) == 30, 'call count or uniqueness differs')
    streams = {}
    by_label = {}
    for row in calls:
        label = row['label']
        by_label[label] = row
        folder = attempt / 'component/calls' / label
        require(js(folder / 'RESULT.json') == row, 'complete individual call receipt differs')
        require((row['timeout_seconds'], row['term_seconds'], row['kill_seconds']) == (20, 3, 3), 'call limits changed')
        require(row['returncode'] == 0 and not row['timed_out'] and row['root_reaped']
                and not row['group_present_after_wait'] and not row['group_present_after_cleanup']
                and not row['observation_error'] and row['image_unchanged'], 'actual call failed or cleanup incomplete')
        require(row['image_before'] == row['image_after'], 'actual compiler physical capture differs')
        image = read(row['image_path'], row['image_before'])
        require(READ[row['image_path']]['physical'] == row['image_after']['physical'], 'actual compiler changed after run')
        streams[label] = {}
        for stream in ('stdin', 'stdout', 'stderr'):
            raw = read(folder / (stream + '.bin'), row[stream])
            require(content_pin(row[stream + '_observed']) == row[stream], 'stream receipt link differs')
            require(READ[str(folder / (stream + '.bin'))]['physical'] == row[stream + '_observed']['physical'],
                    'stream physical identity changed')
            streams[label][stream] = raw
        require(not streams[label]['stderr'], 'nonempty native stderr')

    expected_labels = []
    projects, build_checks, docs = [], [], {}
    for label, source_key in [('old-owned', 'old_owned_hia'), ('word-owned', 'word_owned_hia'), ('word-30m', 'word_30m_hia')]:
        label_core = label + '-core'
        expected_labels.append(label_core)
        require(streams[label_core]['stdin'] == values[source_key], 'whole-source Core input differs')
        require(by_label[label_core]['argv'] == ['hia-seed-assembly', '--agent-compact'], 'normal Core argv differs')
        require(content_pin(by_label[label_core]['image_before']) == pin(values['assembly']), 'Core producer image differs')
        core = streams[label_core]['stdout']
        doc = json.loads(core)
        docs[label] = doc
        require(doc['schema'] == 'hepta.hia.program.v9', 'whole Core schema differs')
        counts = {'functions': len(doc['functions']), 'blocks': sum(len(f['blocks']) for f in doc['functions']),
                  'operations': sum(len(b['ops']) for f in doc['functions'] for b in f['blocks'])}
        require(counts['functions'] <= 128 and counts['blocks'] <= 1536 and counts['operations'] <= 8192,
                'actual Core capacity exceeded')
        parts = []
        for entry, mode in [('f0', 3), ('f3', 7)]:
            names = [label + '-' + entry + '-' + suffix for suffix in ('project', 'object', 'link')]
            expected_labels.extend(names)
            project, obj, link = (streams[name] for name in names)
            for name, role in zip(names, ('projector', 'vm_backend', 'linker')):
                require(content_pin(by_label[name]['image_before']) == pin(values[role]), 'normal build producer differs')
                require(by_label[name]['argv'] == ['child'], 'normal component argv differs')
            require(project['stdin'] == b'[' + core + b',' + json.dumps(entry).encode() + b',1]', 'full projector input differs')
            projected = project['stdout']
            require(len(projected) >= 64 and projected[:8] == b'HIAERW02', 'original magic assertion fails')
            require(projected[56:64] == bytes(8), 'omitted original offset-56 assertion fails on actual output')
            expected = b'HIAVMR01' + projected[8:56] + struct.pack('<Q', mode) + projected[64:]
            require(obj['stdin'] == expected, 'full actual VM frame differs from original stage_vms')
            require(link['stdin'] == b'HIAVLK01' + struct.pack('<2Q', mode, len(obj['stdout'])) + obj['stdout'],
                    'full actual linker frame differs')
            parts.append(link['stdout'])
            projects.append({'label': names[0], 'projected': pin(projected), 'offset_56_value': 0,
                             'original_magic_assertion_passed': True, 'omitted_original_offset_56_assertion_passed': True,
                             'full_vm_frame_exact': True, 'full_link_frame_exact': True})
        pack_label = label + '-pack'
        expected_labels.append(pack_label)
        joined = b''.join(parts)
        require(streams[pack_label]['stdin'] == b'HIAOPK01' + struct.pack('<2Q', len(joined), len(parts[0])) + joined,
                'full normal packer frame differs')
        require(content_pin(by_label[pack_label]['image_before']) == pin(values['packer']), 'normal packer image differs')
        image = read(attempt / 'component' / (label + '.elf'))
        require(image == streams[pack_label]['stdout'], 'derived image differs from actual packer stdout')
        require(image[:4] == b'\x7fELF', 'actual output not ELF')
        if label == 'old-owned':
            require(image == values['old_owned_elf'], 'baseline full image did not reproduce')
        build, = [r for r in component['builds'] if r['label'] == label]
        require(build['counts'] == counts and build['source'] == pin(values[source_key])
                and build['core'] == pin(core) and build['image'] == pin(image), 'build summary disagrees with full bytes')
        build_checks.append({'label': label, 'source': pin(values[source_key]), 'core': pin(core), 'counts': counts,
                             'image': pin(image), 'normal_build_frame_checks': 8})
    old, new = docs['old-owned'], docs['word-owned']
    require(len(old['functions']) == len(new['functions']) == 86, 'actual Core function inventory differs')
    changed = [a['name'] for a, b in zip(old['functions'], new['functions']) if a != b]
    require(changed == ['f81', 'f82', 'f83'], 'actual Core changes leave three helpers')
    restored = copy.deepcopy(new)
    restored['module'] = old['module']
    for i in (81, 82, 83):
        for key in ('params', 'returns', 'effects'):
            require(old['functions'][i][key] == new['functions'][i][key], 'actual Core helper ABI differs')
        restored['functions'][i] = old['functions'][i]
    require(restored == old, 'actual full normal Core inverse failed')
    new30 = docs['word-30m']
    same_module = copy.deepcopy(new)
    same_module['module'] = new30['module']
    delta = differences(same_module, new30)
    require(len(delta) == 2 and all(path[-2:] == ('attrs', 'value') and a == 10000000 and b == 30000000
                                  for path, a, b in delta), '30M profile changes beyond original admission limits')
    pairs = []
    for case in ('chain365', 'chain527', 'base3141'):
        times = []
        for suffix in ('old', 'word'):
            label = case + '-' + suffix
            expected_labels.append(label)
            row = by_label[label]
            require(row['argv'] == ['child'] and streams[label]['stdin'] == values[case + '_input'], 'actual case argv/input differs')
            require(streams[label]['stdout'] == values[case + '_stdout'], 'full original golden output differs')
            if suffix == 'old':
                expected_image = pin(values['old_30m_elf' if case == 'base3141' else 'old_owned_elf'])
            else:
                expected_image = next(r['image'] for r in build_checks if r['label'] == ('word-30m' if case == 'base3141' else 'word-owned'))
            require(content_pin(row['image_before']) == expected_image, 'comparison image differs')
            times.append(row['wall_ns'])
        pairs.append({'case': case, 'full_golden_byte_equality': True, 'old_ns': times[0], 'word_ns': times[1],
                      'single_observation_ratio': times[0] / times[1], 'statistical_qualification': False})
    require(expected_labels == [r['label'] for r in calls], 'actual complete call order differs')
    require(component['derived_images_unchanged'] and not component['derived_images_after']['errors'], 'derived custody failed')
    for path, recorded in component['derived_images_after']['files'].items():
        read(path, recorded)
        require(READ[path]['physical'] == recorded['physical'], 'derived image physical identity changed')

    # Read every original attempt file, including all owner streams and complete maps.
    attempt_files = sorted(p for p in attempt.rglob('*') if p.is_file())
    require(len(attempt_files) == 135, 'complete original attempt file inventory differs')
    for path in attempt_files:
        read(path)
    require(not read(attempt / 'component.stderr'), 'owner component stderr is nonempty')
    for path, row in READ.items():
        require(physical(os.lstat(path)) == row['physical'], 'data input changed during whole readback')
    manifest = {'schema': 'hepta.vm-word-complete-original-data-readback.v1',
                'files': sorted(READ.values(), key=lambda row: row['path'])}
    manifest_raw = (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode()
    (OUT / 'MANIFEST.json').write_bytes(manifest_raw)
    report = {
        'schema': 'hepta.vm-word-original-peer.v1', 'status': 'ACTUAL_BYTES_PASS_WITH_OBSERVER_PRECHECK_OMISSION',
        'reader': pin(Path(__file__).read_bytes()), 'product_executed_by_peer': False,
        'source_head': cfg['source_head'], 'observer': pin(observer), 'outer_result': pin(read(attempt / 'RESULT.json')),
        'component_result': pin(component_raw), 'manifest': pin(manifest_raw),
        'full_original_attempt_files': len(attempt_files), 'all_read_files': len(READ),
        'all_read_bytes': sum(row['bytes'] for row in READ.values()), 'fixed_inputs': 26, 'configured_inputs': 17,
        'four_original_physical_and_byte_maps_equal': True, 'all_actual_streams_and_call_receipts_match': True,
        'all_30_calls_rc_zero_reaped_and_groups_absent': True, 'call_seconds': 20,
        'owner_qualification_seconds': 180, 'owner_cleanup_seconds': 3, 'owner_final_echild': True,
        'owner_elapsed_ns': outer['wall_ns'], 'builds': build_checks, 'hia_relations': hia_changed,
        'normal_core_full_inverse_passed': True, 'original_30m_admission_only_differences': delta,
        'six_actual_projected_and_frame_checks': projects, 'three_actual_input_pairs': pairs,
        'limitation': 'The executed observer omitted the original projected offset-56 precondition. This independent read-only supplement verifies all six actual projected values equal zero and all actual frames match stage_vms; it does not retroactively add the precondition to the executed observer.',
        'current_product_stage_vms_keeps_original_assertion': True,
        'complete_normal_gate_observer_claimed': False, 'whole_cold_qualified': False,
        'statistical_speed_qualification': False, 'installed_entry_executed': False,
        'execution_code_attestation_claimed': False, 'original_cold_failure_unchanged': True,
    }
    report_raw = (json.dumps(report, indent=2, sort_keys=True) + '\n').encode()
    (OUT / 'READBACK.json').write_bytes(report_raw)
    print(json.dumps({'status': report['status'], 'files': len(READ), 'bytes': report['all_read_bytes'],
                      'report': pin(report_raw), 'manifest': pin(manifest_raw), 'six_projected_offset_56_zero': True}))


if __name__ == '__main__':
    main()
