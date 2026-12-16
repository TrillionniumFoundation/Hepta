"""Read back completed ordinary compiler calls without executing any product."""
from pathlib import Path
import copy
import hashlib
import json
import os
import stat
import struct
import time

HERE = Path(__file__).resolve().parent
RUN = HERE / 'attempt002'
COMP = RUN / 'component'
OUT = HERE / 'actual-readback'
READS = {}

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def stamp(st):
    return [st.st_dev, st.st_ino, st.st_mode, st.st_nlink, st.st_uid, st.st_gid,
            st.st_size, st.st_mtime_ns, st.st_ctime_ns]

def parents(path):
    result = {}
    for p in path.parents:
        st = p.lstat()
        assert stat.S_ISDIR(st.st_mode)
        result[str(p)] = [st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid]
    return result

def read(path, expected=None, observed=None):
    p = Path(path)
    assert p.is_absolute()
    before, parent = p.lstat(), parents(p)
    assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1
    assert before.st_uid in (0, os.getuid()) and not before.st_mode & 0o022
    assert 0 <= before.st_size <= 64 << 20
    raw = p.read_bytes()
    after = p.lstat()
    assert stamp(before) == stamp(after) and parent == parents(p)
    row = {**pin(raw), 'mode': stat.S_IMODE(after.st_mode),
           'physical': stamp(after), 'parents': parent}
    if expected is not None:
        assert pin(raw) == {k: expected[k] for k in pin(b'')}, str(p)
    if observed is not None:
        assert row == observed, ('historical custody changed', str(p))
    if str(p) in READS:
        assert READS[str(p)] == row
    READS[str(p)] = row
    return raw

def parse(raw):
    def unique(pairs):
        value = {}
        for key, item in pairs:
            assert key not in value
            value[key] = item
        return value
    return json.loads(raw, object_pairs_hook=unique,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))

def save(name, value):
    raw = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()
    with (OUT / name).open('xb') as f:
        f.write(raw)
    (OUT / name).chmod(0o600)
    assert (OUT / name).read_bytes() == raw
    return {'path': name, **pin(raw)}

def metrics(doc):
    blocks = [b for f in doc['functions'] for b in f['blocks']]
    m = {'functions': len(doc['functions']), 'blocks': len(blocks),
         'operations': sum(len(b['ops']) for b in blocks)}
    assert m['functions'] <= 128 and m['blocks'] <= 1536 and m['operations'] <= 8192
    return m

def frame(front):
    assert len(front) == 9 and all(front)
    offsets = [48 + sum(len(b) for b in front[3:3+i]) for i in range(6)]
    inner = struct.pack('<6Q', *offsets) + b''.join(front[3:])
    sections = front[:3] + [inner]
    return b'HIASBA01' + struct.pack('<4Q', *(len(b) for b in sections)) + b''.join(sections)

def main():
    started = time.monotonic_ns()
    os.umask(0o077)
    OUT.mkdir(mode=0o700)
    config_raw = read(HERE / 'INPUTS.json')
    assert pin(config_raw)['git_blob'] == 'b37353341d865bb181edbca14dc2d7b9ecd3070e'
    observer_raw = read(HERE / 'observe.py')
    assert pin(observer_raw)['git_blob'] == 'd620a115effbfebb705fe7fee1f46dee9a16c947'
    cfg = parse(config_raw)
    assert cfg['source_head'] == '27cf72205df9af0c740f13c1f54acc078ee2b0df'
    assert [cfg[k] for k in ('build_calls', 'comparison_calls', 'total_calls', 'call_seconds',
                              'qualification_seconds', 'cleanup_seconds')] == [12, 32, 44, 20, 180, 3]
    expected_nodes = [('reference-capacity', 148, 0), ('reference-capacity', 170, 2),
                      ('reference-capacity', 199, 0), ('reference-capacity', 221, 2)]
    expected_nodes += [('reference-loan', n, 0) for n in (276, 292, 308, 324, 340, 356)]
    expected_nodes += [('reference-loan', n, 2) for n in (1412, 1441, 1470, 1499, 1528, 1557)]
    assert [(c['id'], c['original_run_node'], c['returncode']) for c in cfg['cases']] == [
        (label + '-' + str(node), node, rc) for label, node, rc in expected_nodes]
    maps = [parse(read(p)) for p in (RUN / 'INPUTS_BEFORE.json', COMP / 'INPUTS_BEFORE.json',
                                    COMP / 'INPUTS_AFTER.json', RUN / 'INPUTS_AFTER.json')]
    assert all(m == maps[0] for m in maps) and not maps[0]['errors']
    frozen = maps[0]['files']
    expected_paths = {r['path'] for group in ('inputs', 'source_proofs', 'code') for r in cfg[group].values()}
    expected_paths.update(str(HERE / n) for n in ('INPUTS.json', 'observe.py'))
    assert set(frozen) == expected_paths and len(frozen) == 92
    for path, old in frozen.items():
        read(path, observed=old)
    values = {key: read(row['path'], row) for key, row in cfg['inputs'].items()}
    for group in ('source_proofs', 'code'):
        for row in cfg[group].values():
            read(row['path'], row)
    assert pin(read(HERE / 'hia_selfhost_process_owner.py'))['git_blob'] == '6f600ab75894859b9840c0311cc8891a67b6c53a'
    assert pin(read(HERE / 'observation_io.py'))['git_blob'] == 'e05f32426fd720e2141bb1f918d1bfe2aa29ed3e'
    assert pin(read(HERE / 'component_runner.py'))['git_blob'] == '77ca595956bf5ba5f66656cff1e24672d70b453f'
    outer_raw = read(RUN / 'RESULT.json')
    outer = parse(outer_raw)
    component_raw = read(COMP / 'RESULT.json', outer['component_result'])
    assert pin(component_raw)['git_blob'] == '7cb57eaf7d966b43ab684b068ede6cd00cfcc9a2'
    component = parse(component_raw)
    assert outer['success'] and component['success']
    assert outer['all_frozen_inputs_unchanged'] and component['all_frozen_inputs_unchanged']
    assert component['derived_images_unchanged'] and component['original_two_full_products_exact']
    for r in (outer, component):
        assert not r['whole_cold_qualified'] and not r['installed_entry_executed'] and not r['candidate_integrated']
    assert not component['statistical_speed_qualification'] and not component['executed_python_code_attested']
    owner_raw = read(RUN / 'owner.json')
    owner = parse(owner_raw)
    outer_owner = dict(outer['owner'])
    assert outer_owner.pop('receipt_sha256') == hashlib.sha256(owner_raw).hexdigest()
    assert outer_owner.pop('supervisor_returncode') == 0
    assert outer_owner == owner
    assert owner['implementation_sha256'] == cfg['code']['hia_selfhost_process_owner.py']['sha256']
    assert owner['qualification_seconds'] == 180 and owner['cleanup_seconds'] == 3
    assert owner['status'] == 'OWNED_PROCESS_COMPLETED' and owner['returncode'] == 0
    assert owner['qualification_started'] and owner['exit_observed_before_deadline']
    assert not owner['timed_out'] and not owner['event_overflow'] and not owner['interrupted_signals']
    assert not owner['historical_descendant_inventory_complete']
    cleanup = owner['cleanup']
    assert cleanup['complete'] and cleanup['leader_reaped'] and cleanup['observed_echild']
    assert not cleanup['errors'] and not cleanup['remaining_direct_children'] and not cleanup['deadline_exceeded']
    assert cleanup['elapsed_ns'] <= 3_000_000_000
    log = parse(read(RUN / 'component.stdout'))
    assert log == {'success': True, 'calls': 44, 'wall_ns': component['wall_ns'], 'error': None}
    assert read(RUN / 'component.stderr') == b''
    labels = [variant + '-' + suffix for variant in ('old', 'new')
              for suffix in ('core', 'project', 'bootstrap-flat', 'cold-flat', 'bootstrap-pack', 'cold-pack')]
    labels += [case['id'] + '-' + variant for case in cfg['cases'] for variant in ('old', 'new')]
    assert [row['label'] for row in component['calls']] == labels and len(labels) == 44
    assert sorted(p.name for p in (COMP / 'calls').iterdir()) == sorted(labels)
    calls, streams = {}, {}
    for row in component['calls']:
        label = row['label']
        calls[label] = row
        folder = COMP / 'calls' / label
        assert parse(read(folder / 'RESULT.json')) == row
        assert row['timeout_seconds'] == 20 and row['term_seconds'] == row['kill_seconds'] == 3
        assert row['root_reaped'] and not row['timed_out']
        assert row['group_present_after_wait'] is False and row['group_present_after_cleanup'] is False
        assert row['image_unchanged'] and row['image_before'] == row['image_after']
        assert not row['observation_error'] and 'error' not in row
        assert row['returncode'] == row['expected_returncode'] and row['returncode'] in (0, 2)
        assert not row['historical_descendant_inventory_complete']
        read(row['image_path'], observed=row['image_after'])
        for name in ('stdin', 'stdout', 'stderr'):
            streams[label, name] = read(folder / (name + '.bin'), row[name], row[name + '_observed'])
        assert not streams[label, 'stderr']
    assert sum(row['returncode'] == 0 for row in calls.values()) == 28
    assert sum(row['returncode'] == 2 for row in calls.values()) == 16
    builds = {row['label']: row for row in component['builds']}
    assert set(builds) == {'old', 'new'}
    images, native_cores, projections = {}, {}, []
    for variant in ('old', 'new'):
        b = builds[variant]
        for suffix, key, argv in [('core', 'assembly', ['hia-seed-assembly', '--agent-compact']),
                                 ('project', 'projector', ['child']),
                                 ('bootstrap-flat', 'word_backend', ['child']),
                                 ('cold-flat', 'cold_backend', ['child']),
                                 ('bootstrap-pack', 'packer', ['child']), ('cold-pack', 'packer', ['child'])]:
            row = calls[variant + '-' + suffix]
            assert row['image_path'] == cfg['inputs'][key]['path'] and row['argv'] == argv and row['returncode'] == 0
        assert streams[variant + '-core', 'stdin'] == values[variant + '_hia']
        core = streams[variant + '-core', 'stdout']
        assert core == values[variant + '_core'] and pin(core) == b['core']
        assert pin(values[variant + '_hia']) == b['source']
        native_cores[variant] = parse(core)
        assert metrics(native_cores[variant]) == b['counts']
        assert streams[variant + '-project', 'stdin'] == b'[' + core + b',"f0",1]'
        projected = streams[variant + '-project', 'stdout']
        assert len(projected) >= 64 and projected[:8] == b'HIAERW02'
        assert struct.unpack_from('<Q', projected, 56)[0] == 0 and pin(projected) == b['projected']
        projections.append({'label': variant, 'pin': pin(projected), 'header_words': list(struct.unpack_from('<8Q', projected))})
        if variant == 'old':
            assert projected == values['old_projected']
        for profile in ('bootstrap', 'cold'):
            prod = b['products'][profile]
            flat_label, pack_label = variant + '-' + profile + '-flat', variant + '-' + profile + '-pack'
            assert streams[flat_label, 'stdin'] == projected
            flat = streams[flat_label, 'stdout']
            assert flat and pin(flat) == prod['flat']
            front = [values[key] for key in cfg['fragments'][profile]]
            assert len(front) == 9
            if variant == 'old':
                assert flat == front[1]
            front[1] = flat
            packet = frame(front)
            assert streams[pack_label, 'stdin'] == packet and pin(packet) == prod['frame']
            image = streams[pack_label, 'stdout']
            assert image[:4] == b'\x7fELF' and pin(image) == prod['image']
            assert read(prod['path'], prod['image'], prod['image_before']) == image
            assert prod['executed_in_comparisons'] == (profile == 'cold')
            assert prod['image_before']['mode'] == (0o500 if profile == 'cold' else 0o600)
            images[variant, profile] = image
            if variant == 'old':
                assert packet == values['old_' + profile + '_frame'] and image == values['old_' + profile + '_image']
    assert component['complete_core_changed_functions'] == ['f70']
    assert [a['name'] for a, b in zip(native_cores['old']['functions'], native_cores['new']['functions']) if a != b] == ['f70']
    restored = copy.deepcopy(native_cores['new'])
    restored['functions'][70] = native_cores['old']['functions'][70]
    assert restored == native_cores['old']
    assert len(component['comparisons']) == 16
    pairs = []
    for case, comp in zip(cfg['cases'], component['comparisons']):
        name = case['id']
        assert comp['case'] == name and comp['original_run_node'] == case['original_run_node']
        assert comp['original_returncode'] == case['returncode'] and comp['full_stdout_and_stderr_exact']
        assert comp['source'] == pin(values[name + '_input'])
        times = []
        for variant, obs in zip(('old', 'new'), comp['observed']):
            label = name + '-' + variant
            row = calls[label]
            assert row['image_path'] == builds[variant]['products']['cold']['path']
            assert row['argv'] == case['argv'] and row['returncode'] == case['returncode']
            assert streams[label, 'stdin'] == values[name + '_input']
            assert streams[label, 'stdout'] == values[name + '_stdout']
            assert streams[label, 'stderr'] == values[name + '_stderr']
            doc = parse(streams[label, 'stdout'])
            if case['returncode'] == 0:
                assert doc['schema'] in ('hepta.hia.program.v8', 'hepta.hia.program.v9')
                count = metrics(doc)
            else:
                assert doc['ok'] is False and doc['status'] == 'error'
                count = None
            assert obs == {'variant': variant, 'returncode': case['returncode'], 'stdout': pin(streams[label, 'stdout']), 'core_counts': count}
            times.append(row['wall_ns'])
        assert times == [comp['old_ns'], comp['new_ns']] and comp['single_pair_ratio'] == times[0] / times[1]
        pairs.append({'case': name, 'returncode': case['returncode'], 'stdout': pin(values[name + '_stdout']),
                      'old_ns': times[0], 'new_ns': times[1], 'single_pair_ratio': times[0]/times[1]})
    assert not component['derived_images_after']['errors']
    assert set(component['derived_images_after']['files']) == {p['path'] for b in builds.values() for p in b['products'].values()}
    for p, old in component['derived_images_after']['files'].items():
        read(p, observed=old)
    for p in sorted(RUN.rglob('*')):
        if p.is_file():
            read(p)
    for path, observed in list(READS.items()):
        read(path, observed=observed)
    inventory = {'schema': 'hepta.normal-assembly-originals.inventory.v1',
                 'files': {p: READS[p] for p in sorted(READS)}, 'file_count': len(READS),
                 'total_bytes': sum(r['bytes'] for r in READS.values()),
                 'all_original_bytes_and_physical_identity_unchanged': True}
    manifest = save('MANIFEST.json', inventory)
    report = {'schema': 'hepta.normal-assembly-completed-calls.data-readback.v1',
        'status': 'ACTUAL_44_CALLS_AND_16_PAIRS_FULL_BYTES_PASS',
        'source_head': cfg['source_head'], 'outer_result': pin(outer_raw),
        'component_result': pin(component_raw), 'raw_owner': pin(owner_raw),
        'owner': {'qualification_seconds': 180, 'cleanup_seconds': 3, 'cleanup_elapsed_ns': cleanup['elapsed_ns'],
                  'observed_echild': True, 'leader_reaped': True, 'timed_out': False},
        'native_calls_already_completed': 44, 'new_native_calls': 0,
        'calls_rc0': 28, 'calls_expected_rc2': 16, 'call_streams_fully_read': 132,
        'four_full_input_maps_equal': True, 'fixed_input_count': 92,
        'whole_original_two_products_exact': True, 'projections': projections,
        'base_compiler_word_flat_delta_bytes': len(streams['new-bootstrap-flat','stdout']) - len(streams['old-bootstrap-flat','stdout']),
        'cold_compiler_flat_delta_bytes': len(streams['new-cold-flat','stdout']) - len(streams['old-cold-flat','stdout']),
        'pairs': pairs, 'outer_wall_ns': outer['wall_ns'], 'component_wall_ns': component['wall_ns'],
        'manifest': manifest, 'all_original_bytes_and_physical_identity_unchanged': True,
        'decision': 'SCALAR_FAST_PATH_HOLD', 'performance': 'Mixed single pairs; no statistical or whole-cold speed conclusion.',
        'whole_cold_qualified': False, 'installed_entry_executed': False,
        'executed_python_code_attested': False, 'historical_descendant_inventory_complete': False,
        'candidate_integrated': False, 'wall_ns': time.monotonic_ns() - started}
    result = save('READBACK.json', report)
    print(json.dumps({'status': report['status'], 'result': result, 'manifest': manifest,
                      'files': len(READS), 'bytes': inventory['total_bytes']}, sort_keys=True))

if __name__ == '__main__':
    main()
