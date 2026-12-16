"""Read one completed original run as data; execute no product code."""
from pathlib import Path, PurePosixPath
import gzip
import hashlib
from io import BytesIO
import json
import stat
import zipfile

HERE = Path(__file__).resolve().parent
ARCHIVE = Path('/workspace/scratch/38b49c2e4241/native-continuation-001/fullcold-original-001/original.zip')
EXPECTED = 'cb0b96e42d8d64050312a657a34911c05d2086013990c1a29570a13e058ae0bf'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def tree_sha(rows):
    root = {}
    for row in rows:
        parts = row['path'].split('/')
        current = root
        for part in parts[:-1]:
            current = current.setdefault(part, {})
        assert parts[-1] not in current
        current[parts[-1]] = (row['mode'], row['git_blob'])
    def digest(node):
        entries = []
        for name, value in node.items():
            if isinstance(value, dict):
                mode, sha, order = '40000', digest(value), name.encode()+b'/'
            else:
                mode, sha = value
                order = name.encode()
            entries.append((order, mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(sha)))
        raw = b''.join(value for _, value in sorted(entries))
        return hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    return digest(root)

def counters(raw):
    return {k: int(v) for k, v in (line.split() for line in raw.splitlines())}

archive = ARCHIVE.read_bytes()
assert hashlib.sha256(archive).hexdigest() == EXPECTED
members = {}
with zipfile.ZipFile(BytesIO(archive)) as z:
    for item in z.infolist():
        path = PurePosixPath(item.filename)
        assert not path.is_absolute() and '..' not in path.parts
        assert item.filename not in members
        assert not item.is_dir()
        raw = z.read(item)
        assert len(raw) == item.file_size
        mode = item.external_attr >> 16
        assert stat.S_ISREG(mode)
        members[item.filename] = {**pin(raw), 'zip_mode': mode, 'crc32': item.CRC}
    assert len(members) == 2027
    before_raw = z.read('observation/SOURCE_BEFORE.json.gz')
    after_raw = z.read('observation/SOURCE_AFTER.json.gz')
    assert before_raw == after_raw
    source = json.loads(gzip.decompress(before_raw))
    assert len(source) == 11344
    assert all(row['matches_git'] and row['git_blob'] == row['expected_git_blob']
               and row['actual_mode'] == (int(row['mode'], 8) & 0o777) for row in source)
    actual_tree = tree_sha(source)
    assert actual_tree == '21d6514982d9a055a45e321b7de81a98d41835b2'
    outer = json.loads(z.read('observation/RESULT.json'))
    chain = json.loads(z.read('chain/qualification.json'))
    assert outer['status'] == 'FAIL' and chain['passed'] is False
    assert outer['source_unchanged'] and outer['runner_unchanged']
    assert outer['source_modified'] is False and outer['changed_sources'] == []
    assert outer['captured_inputs_before'] == outer['captured_inputs_after']
    assert len(outer['captured_inputs_before']) == 3964
    assert outer['all_captured_inputs_attempted'] and not outer['postflight_errors']
    assert outer['restored_all_members_and_directories_unchanged']
    assert chain['qualification_wall_limit_seconds'] == 180
    assert chain['cleanup_wall_limit_seconds'] == 3
    assert [row['label'] for row in chain['commands']] == ['full-cold']
    command = chain['commands'][0]
    assert command['returncode'] == 1 and command['terminal']
    resource_raw = z.read('chain/full-cold.resources.jsonl')
    assert pin(resource_raw)['sha256'] == command['read_only_resource_observation']['sha256']
    samples = [json.loads(line) for line in resource_raw.splitlines()]
    observed = [row for row in samples if 'child_cgroup_counters' in row]
    first, last = observed[0], observed[-1]
    first_cpu = counters(first['child_cgroup_counters']['cpu.stat'])
    last_cpu = counters(last['child_cgroup_counters']['cpu.stat'])
    elapsed = (last['monotonic_ns']-first['monotonic_ns'])/1e9
    delta = {key: last_cpu[key]-first_cpu[key] for key in first_cpu}
    def pressure_totals(row, name):
        return {line.split()[0]: int(line.split('total=')[1])
                for line in row['child_cgroup_counters'][name].splitlines()}
    first_io = pressure_totals(first, 'io.pressure')
    last_io = pressure_totals(last, 'io.pressure')
    resource = {
        'raw_pin': pin(resource_raw), 'samples': len(samples),
        'cgroup_samples': len(observed), 'observed_elapsed_seconds': elapsed,
        'service_cgroup_cpu_delta': delta,
        'service_cgroup_io_pressure_delta_usec': {key:last_io[key]-first_io[key] for key in first_io},
        'service_cgroup_mean_cores': delta['usage_usec']/1e6/elapsed,
        'service_cgroup_is_exclusive_to_this_product': False,
        'all_observed_cpu_max': sorted({row['child_cgroup_counters']['cpu.max'].strip() for row in observed}),
        'minimum_available_memory_kib': min(int(row['memory']['MemAvailable'].split()[0]) for row in samples),
        'minimum_available_storage_bytes': min(v['available_bytes'] for row in samples for v in row['storage'].values() if 'available_bytes' in v),
        'all_observed_cgroup_memory_pressure': sorted({row['child_cgroup_counters']['memory.pressure'].strip() for row in observed}),
        'inference': 'No cgroup CPU-quota throttle increments or cgroup memory-pressure increments were observed. These are service-group samples, not a per-function profile or a causal proof of the hotspot.',
    }
    result = {
        'schema': 'hepta.same-source-full-cold-root-data-review.v1',
        'status': 'ORIGINAL_FAILURE_CONFIRMED', 'run': 49697254040,
        'job': 153085508757, 'artifact': 16952804621, 'archive': pin(archive),
        'members': len(members), 'expanded_bytes': sum(x['bytes'] for x in members.values()),
        'every_member_crc_full_sha_git_and_mode_read': True,
        'source': outer['source_head'], 'source_files': len(source),
        'source_bytes': sum(row['bytes'] for row in source),
        'reconstructed_git_tree': actual_tree, 'source_full_maps_equal': True,
        'captured_physical_inputs': 3964, 'captured_physical_inputs_equal': True,
        'outer_seconds': outer['wall_seconds'], 'full_cold_seconds': command['elapsed_ns']/1e9,
        'full_cold_returncode': command['returncode'],
        'original_inner_seconds': 180, 'original_cleanup_seconds': 3,
        'original_owner_receipt': members['chain/cold/process-owner.receipt'],
        'original_outer': members['observation/RESULT.json'],
        'original_chain': members['chain/qualification.json'],
        'later_five_stages_executed': False,
        'resource_observation': resource,
        'product_imported_or_executed_by_reader': False,
        'old_workspace_physical_identity_continuity_claimed': False,
        'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
    }
(HERE/'ROOT_REVIEW.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
