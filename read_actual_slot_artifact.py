"""Read the fixed official Slot full-matrix artifact; no product execution.

This validates original public-v4 scope and retains the distinct raw-v3 HOLD.
Source FD inventories are evidence from the actual original CI source reader;
this consumer does not pretend to reopen GitHub runner physical file handles.
"""
from __future__ import annotations
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import stat
import sys
import time
import zipfile

EXPECTED = {'bytes': 14396090, 'sha256': '58caaddc8be925bd6cea833feae121b9864ebb96f41d89af336094c420e25c25'}
HEAD = '93dc38752bc4300664d57aee58086a7c6d92fda8'
TREE = '7b48fe7bda828f7fc28f110ce84f04d6b3afcef3'
LEAF = 'examples/hia_bootstrap/slot_operations.hepta'
OLD = {'bytes': 113306, 'sha256': 'd67c3102bc84c4cc266ade0106ab418876b70f7d85752908048517c91a4e4ee2'}
NEW = {'bytes': 209996, 'sha256': '856cccd91b1597b79c9ce0e8202533bf855f2577aa9b9618c652b83d48033878'}
START = time.monotonic()
DEADLINE = START + 300


def need(ok, label):
    if not ok:
        raise ValueError(label)
    if time.monotonic() >= DEADLINE:
        raise TimeoutError('independent artifact readback 300 seconds')


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def git(kind, raw):
    return hashlib.sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def tree_of(rows):
    root = {}
    for path, row in rows.items():
        parts = path.split('/')
        need(parts and all(p not in ('', '.', '..') for p in parts), 'canonical tracked path')
        branch = root
        for part in parts[:-1]:
            branch = branch.setdefault(part, {})
            need(isinstance(branch, dict), 'no path prefix collision')
        need(parts[-1] not in branch and row['mode'] in ('100644', '100755'), 'unique regular source leaf')
        branch[parts[-1]] = (row['mode'], row['git_blob'])
    objects = set()
    def build(branch):
        body = bytearray()
        for name in sorted(branch, key=lambda k: k.encode() + (b'/' if isinstance(branch[k], dict) else b'')):
            value = branch[name]
            mode, oid = ('40000', build(value)) if isinstance(value, dict) else value
            body += mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(oid)
        oid = git('tree', bytes(body))
        objects.add(oid)
        return oid
    return build(root), len(objects)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--artifact', type=Path, required=True)
    p.add_argument('--original-source', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    zip_before = a.artifact.stat()
    raw = a.artifact.read_bytes()
    need(pin(raw) == EXPECTED, 'exact official ZIP full bytes')
    z = zipfile.ZipFile(io.BytesIO(raw))
    names = z.namelist()
    need(len(names) == len(set(names)) == 137, 'exact full ZIP set')
    members = {}
    for i in z.infolist():
        q = Path(i.filename)
        need(not q.is_absolute() and '..' not in q.parts and not stat.S_ISLNK(i.external_attr >> 16), 'ZIP member path/type')
        digest = hashlib.sha256()
        size = 0
        with z.open(i) as f:
            while b := f.read(1 << 20):
                digest.update(b)
                size += len(b)
                need(size <= i.file_size, 'ZIP decompressed cap')
        need(size == i.file_size, 'complete member CRC and bytes')
        members[i.filename] = {'bytes': size, 'sha256': digest.hexdigest(), 'crc32': i.CRC,
                               'archive_mode': i.external_attr >> 16}

    def mp(name):
        return {k: members[name][k] for k in ('bytes', 'sha256')}
    def data(name):
        b = z.read(name)
        need(pin(b) == mp(name), 'whole second read: ' + name)
        return b
    def js(name):
        return json.loads(data(name))
    def gz(name):
        return json.loads(gzip.decompress(data(name)))

    prefix = [n.rsplit('/', 1)[0] for n in names if n.endswith('/complete-supervision.json')]
    need(len(prefix) == 1, 'one actual matrix')
    prefix = prefix[0]
    original = gz('source-before.json.gz')
    original_after = gz('source-after-author.json.gz')
    before = gz('overlay-source-before-matrix.json.gz')
    after = gz('overlay-source-after-matrix.json.gz')
    rows, identity = js('source-rows.json'), js('source-identity.json')
    need(original == original_after and before == after, 'whole physical source inventories unchanged')
    need(len(rows) == original['file_count'] == before['file_count'] == 8591, 'full source file count')
    need(original['total_bytes'] == 562972600 and before['total_bytes'] == 563069290, 'exact original and overlay bytes')
    tree, count = tree_of(rows)
    need(tree == TREE and count == identity['unique_tree_objects'] == 293, 'independently rebuilt full Git tree')
    need(identity['commit'] == HEAD and identity['tree'] == TREE and identity['sole_parent'] == '299fd1af52044dbd68e9710a7235744d09a159fd' and identity['actual_index_equal'] is True, 'actual source Git identity')
    need(set(rows) == set(original['files']) == set(before['files']), 'full source sets')
    for name, row in rows.items():
        old, new = original['files'][name], before['files'][name]
        need(all(old[k] == v == new[k] for k, v in row.items()), 'authority leaf invariant')
        need(len(old['version']) == len(new['version']) == 8, 'eight source physical fields')
        for item in (old, new):
            need(item['version'][4] == 1 and stat.S_ISREG(item['version'][2]) and stat.S_IMODE(item['version'][2]) == int(row['mode'][-3:], 8) and item['version'][5] == item['bytes'], 'source physical mode/size/links')
        if name == LEAF:
            need({k: old[k] for k in OLD} == OLD and {k: new[k] for k in NEW} == NEW, 'exact original and candidate leaf')
            need(new['physical_git_blob'] == git('blob', data('slot_operations_fields.hepta')), 'candidate actual Git bytes')
        else:
            need(all(new[k] == v for k, v in old.items()) and new['physical_git_blob'] == row['git_blob'], 'all other sources full bytes/mode/identity equal')
    need(pin(data('original-slot-operations.hepta')) == OLD and pin(data('slot_operations_fields.hepta')) == NEW, 'two whole HIA bodies')
    need(sum(r['bytes'] for r in original['files'].values()) == original['total_bytes'] and sum(r['bytes'] for r in before['files'].values()) == before['total_bytes'], 'full inventory byte totals')

    local_pins = {}
    def local(name):
        b = (a.original_source / name).read_bytes()
        need(pin(b) == {k: original['files'][name][k] for k in ('bytes', 'sha256')} and git('blob', b) == rows[name]['git_blob'], 'actual original reader/fixture bytes: ' + name)
        local_pins[name] = {**pin(b), 'git_blob': rows[name]['git_blob']}
        return b
    for name in ('tools/read_hia_slot_public_observations_v4.py', 'tools/read_hia_slot_operations_observations.py',
                 'tools/read_hia_slot_mechanical_observations.py', 'tests/hia_slot_operations_qualification_support.py',
                 'tests/test_hia_slot_operations_native.py', 'tools/qualify_hia_slot_public_observations_v4.py',
                 'tests/fixtures/hia_slot_operations_original_r1/observe_originals.py'):
        local(name)
    sys.path.insert(0, str(a.original_source))
    from tools import read_hia_slot_public_observations_v4 as public_reader
    cases = {}
    for group, name, expected in (
        ('original248', 'tests/fixtures/hia_slot_operations_original_r1/cases.json', 248),
        ('derived7574', 'tests/fixtures/hia_slot_operations_derived_r1/inputs.json', 7574)):
        cases[group] = json.loads(local(name))['cases']
        need(len(cases[group]) == expected and len({x['id'] for x in cases[group]}) == expected, 'all original immutable case IDs')

    plan = js(prefix + '/plan.json')
    supervision = js(prefix + '/complete-supervision.json')
    supervisor = js(prefix + '/supervisor.json')
    reader = js(prefix + '/independent-readback/report.json')
    finish, invocation = js('finish-report.json'), js('matrix-invocation-result.json')
    need(plan['backends'] == ['vm'] and plan['original_repetitions'] == 2 and plan['original_seconds'] == 180 and plan['candidate_seconds'] == plan['total_seconds'] == 1800 and plan['cleanup_seconds'] == 5, 'original matrix/budgets')
    need(supervision['status'] == reader['status'] == 'PASS' and supervision['total_seconds'] == 1800 and supervision['cleanup_seconds'] == 5 and supervision['wall_seconds_including_independent_readback'] < 1800, 'complete original supervisor terminal')
    need(supervision['capture_supervisor'] == mp(prefix + '/supervisor.json') and supervision['independent_readback'] == mp(prefix + '/independent-readback/report.json'), 'original terminal full report pins')
    need(supervisor['failure'] is None and supervisor['custody_failure'] is None and supervisor['old_deadlines_inputs_cases_tests_modified'] is False and supervisor['source_stable'] is True, 'no original supervisor failure')
    need(invocation['status'] == 'PASS' and invocation['tests_run'] == 1 and invocation['failures'] == invocation['errors'] == invocation['skips'] == 0 and invocation['native_execution'] is False, 'actual one original test terminal')
    need(invocation['original_test_file'] == pin(local('tests/test_hia_slot_operations_native.py')), 'actual full test bytes')
    need(finish['status'] == 'ORIGINAL_SLOT_248_7574_COMPONENT_PASS' and finish['all_physical_source_before_after_equal'] is True and finish['candidate'] == NEW, 'final source fence terminal')
    need(not any(n.endswith('failure.json') for n in names), 'no failure/late artifact')
    freeze_name = prefix.rsplit('/', 1)[0] + '/qualification-source-freeze.json'
    freeze = js(freeze_name)
    for name, wanted in freeze['files'].items():
        need(wanted == {k: before['files'][name][k] for k in ('bytes', 'sha256')}, 'whole128 product freeze source relation')
    need(reader['product_freeze'] == mp(freeze_name), 'reader actual product freeze')
    evidence = js('original-complete-evidence-inventory.json')
    need(set(evidence) == {n for n in names if n.startswith('original-source-test/')} and len(evidence) == 121, 'all original raw evidence inventory')
    for name, expected in evidence.items():
        need(mp(name) == {k: expected[k] for k in ('bytes', 'sha256')}, 'all121 raw full pins')
    source_prefix = '/home/runner/work/Hepta/Hepta/source/'
    evidence_prefix = '/home/runner/work/_temp/slot-bounded-fields-full-v1/'
    for path, wanted in reader['physical_inputs'].items():
        if path.startswith(source_prefix):
            row = before['files'][path[len(source_prefix):]]
            got = {k: row[k] for k in ('bytes', 'sha256')}
        else:
            need(path.startswith(evidence_prefix), 'known recorded physical-input prefix')
            got = mp(path[len(evidence_prefix):])
        need(got == wanted, 'all original reader physical-input pins')

    children, comparisons = {}, []
    raw_differences = []
    for group in ('original248', 'derived7574'):
        c = cases[group]
        ordered = [v['id'] for v in c]
        need(plan['original_cases'][group]['ordered_ids'] == ordered, 'complete original plan IDs')
        arms = []
        for arm in ('original-1', 'original-2', 'vm'):
            label = group + '-' + arm
            directory = prefix + '/' + label
            obs = directory + '/observation/'
            result = js(directory + '/result.json')
            command = js(directory + '/command.json')
            report = js(obs + 'report.json')
            runtime = js(obs + 'runtime.json')
            planned = js(obs + 'planned.json')
            contract = js(obs + 'contract.json')
            need(result['command'] == command and supervisor['children'][label] == result, 'actual child owner/report binding')
            need(result['exit_code'] == 0 and result['interruption'] is None and result['timed_out'] is False and result['elapsed_seconds'] < command['effective_timeout_seconds'] <= command['timeout_seconds'] <= 1800, 'actual child terminal/budget')
            cleanup = result['owned_cleanup']
            need(cleanup['reaped'] is True and cleanup['after'] == [] and cleanup['cleanup_elapsed_seconds'] <= command['cleanup_seconds'] == 5, 'original owned cleanup')
            need(result['pid'] == command['pid'] == command['pgid'] == runtime['pid'] == runtime['pgid'] and runtime['ppid'] == plan['parent_pid'], 'real child/process identity')
            need(result['stdout'] == mp(directory + '/stdout.log') and result['stderr'] == mp(directory + '/stderr.log'), 'whole actual child streams')
            need(planned['ordered_ids'] == report['started'] == report['stopped'] == ordered and report['planned'] == len(c) and report['failures'] == [] and report['status'] == 'RECORDED', 'all child cases completed in original order')
            need(report['source_stable'] is True and report['product_stable'] is True and data(obs + 'source-before.json') == data(obs + 'source-after.json') and data(obs + 'product-before.json') == data(obs + 'product-after.json'), 'all original child source/product fences')
            need(contract['base_observer_returncode'] == 0 and contract['observer_capture_version'] == 'deferred-json-snapshots-v3' and contract['original_v1_relabelled_as_pass'] is False, 'original v4 contract')
            for name, wanted in contract['files'].items():
                need(mp(obs + name) == wanted, 'full child contract file pin')
            child = reader['children'][label]
            need(child['records'] == len(c) and child['command'] == mp(directory + '/command.json') and child['result'] == mp(directory + '/result.json'), 'original reader child summary')
            for name, wanted in child['raw'].items():
                need(mp(obs + name) == wanted, 'original reader all raw member pins')
            counts = public_reader.witness_counts(js(obs + 'collector-witness.json'), c, planned['input'], a.original_source / 'tests/fixtures/hia_slot_operations_original_r1')
            if arm == 'vm':
                controller = js(obs + 'controller.json')
                need(controller['admission']['source'] == NEW and controller['admission']['step_limit'] == 4000000 and controller['admission']['scratch_bytes'] == 16777216 and controller['admission']['call_depth'] == 128 and controller['admission']['native_mapping'] is False, 'actual original IndependentMachine interface/limits')
            arms.append((obs, counts))
            children[label] = {'cases': len(c), 'pid': result['pid'], 'elapsed_seconds': result['elapsed_seconds'],
                               'effective_timeout_seconds': command['effective_timeout_seconds'], 'cleanup_seconds': cleanup['cleanup_elapsed_seconds'],
                               'owner': mp(directory + '/result.json'), 'public': mp(obs + 'public-observations.jsonl'), 'raw': mp(obs + 'observations.jsonl')}
        streams = [(z.open(obs + 'observations.jsonl'), z.open(obs + 'public-observations.jsonl')) for obs, _ in arms]
        try:
            for case in c:
                records, projections = [], []
                for index, ((raw_stream, projected_stream), (_, counts)) in enumerate(zip(streams, arms)):
                    line, public_line = raw_stream.readline(), projected_stream.readline()
                    need(line and public_line, 'complete original record present')
                    record, projection = json.loads(line), json.loads(public_line)
                    need(line == public_reader.canonical(record) + b'\n' and public_line == public_reader.canonical(projection) + b'\n', 'canonical exact original JSONL framing')
                    expected, _ = public_reader.public_record(record, case, counts)
                    need(public_reader.typed_equal(expected, projection), 'original exact collector-only public projection')
                    records.append(record)
                    projections.append(projection)
                need(public_reader.typed_equal(records[0], records[1]), 'both complete original raw repetitions exactly equal')
                need(all(public_reader.typed_equal(projections[0], x) for x in projections[1:]), 'all whole public case fields/order/values exactly equal')
                if not public_reader.typed_equal(records[0], records[2]):
                    raw_differences.append({'group': group, 'id': case['id'], 'differences': list(public_reader.leaves(records[0], records[2]))})
            need(all(not f.read(1) for pair in streams for f in pair), 'all complete original streams consumed')
        finally:
            for pair in streams:
                for f in pair:
                    f.close()
        comparisons.append({'group': group, 'original_repetitions': 2, 'cases': len(c), 'public_different_cases': 0})
    need(reader['total_cases_per_backend'] == 7822 and reader['raw_capture_v3_status'] == 'HOLD' and reader['whole_stack_qualified'] is False and len(raw_differences) == 2, 'retain exact original scope distinctions')
    expected_diff = [json.loads(x) for x in data(prefix + '/independent-readback/original248-vm-complete-capture-v3-raw-diffs.jsonl').splitlines()]
    need(all(a['id'] == b['id'] and a['differences'] == b['differences'] for a, b in zip(raw_differences, expected_diff)) and len(expected_diff) == 2, 'all raw differences exactly match retained original v3 HOLD')
    controls = js('vm-controls/report.json')
    control_raw = gzip.decompress(data('vm-controls/observations.jsonl.gz'))
    need(controls['pairs'] == 1914 and controls['status'] == 'BOUNDED_FIELDS_VM_CONTROLS_PASS' and controls['observations']['gzip'] == mp('vm-controls/observations.jsonl.gz') and controls['observations']['decoded'] == pin(control_raw), 'actual1914 whole control raw binding')
    control_rows = [json.loads(x) for x in control_raw.splitlines()]
    need(len(control_rows) == 1914 and all(x['equal'] is True for x in control_rows), 'all1914 actual controls')
    need(a.artifact.stat() == zip_before and a.artifact.read_bytes() == raw, 'whole fixed ZIP terminal reread')
    report = {'schema': 'slot-full-original-matrix-independent-artifact-readback.v1', 'status': 'PASS_ORIGINAL_PUBLIC_V4_COMPONENT',
        'run': 47222746752, 'job': 144668994625, 'head': 'b0359194e6b82533ce44e7bfbf1331b4705c251b',
        'artifact_id': 15784150575, 'artifact': EXPECTED, 'members': len(members), 'decoded_bytes': sum(x['bytes'] for x in members.values()),
        'source': {'commit': HEAD, 'tree': tree, 'unique_tree_objects': count, 'files': len(rows), 'original_bytes': original['total_bytes'], 'overlay_bytes': before['total_bytes'],
                   'one_changed_path': LEAF, 'all_original_authoring_before_after_equal': True, 'all_overlay_matrix_before_after_equal': True,
                   'scope': 'full recorded actual held-FD inventories plus independent whole Git tree reconstruction; no reopen of remote CI file handles'},
        'candidate': NEW, 'original': OLD, 'children': children, 'comparisons': comparisons,
        'original_complete_supervision': supervision, 'actual_original_test': invocation,
        'original_reader': mp(prefix + '/independent-readback/report.json'), 'original_finish': mp('finish-report.json'),
        'original_reader_physical_inputs_bound': len(reader['physical_inputs']), 'original_evidence_members': len(evidence),
        'actual_controls': {'pairs': 1914, 'report': mp('vm-controls/report.json')}, 'local_original_reader_and_case_inputs': local_pins,
        'retained_raw_v3': {'status': 'HOLD', 'differences': raw_differences, 'scope': reader['raw_tracebacks_scope']},
        'qualification': {'original_public_v4_test01': True, 'normal_generator_test00': False, 'native_alias': False, 'whole_slot_source_suite': False, 'whole_cold': False, 'production_activated': False},
        'old_timeout_preserved': True, 'new_product_execution': False, 'reader': pin(Path(__file__).read_bytes()),
        'observation_seconds': time.monotonic() - START, 'observer_budget_seconds': 300,
        'member_inventory': members}
    out = (json.dumps(report, indent=2, sort_keys=True) + '\n').encode()
    with a.output.open('xb') as f:
        f.write(out)
    need(a.output.read_bytes() == out, 'complete output readback')
    print(json.dumps({'status': report['status'], 'report': pin(out), 'observed_seconds': supervision['wall_seconds_including_independent_readback'], 'raw_v3': 'HOLD', 'seconds': time.monotonic() - START}), flush=True)
    need(time.monotonic() < DEADLINE, 'terminal observer deadline')
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as error:
        # A failure never publishes an accepted readback report. Raw artifact stays unchanged.
        import traceback
        traceback.print_exc()
        raise
