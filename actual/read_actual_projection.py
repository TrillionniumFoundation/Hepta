#!/usr/bin/env python3
"""Data-only readback of the exact original 17-method retained input run."""
import ast
import base64
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys
import time
import zipfile


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def require(value, context):
    if not value:
        raise AssertionError(context)


def read_json(raw):
    def pairs(rows):
        out = {}
        for key, value in rows:
            require(key not in out, ('duplicate key', key))
            out[key] = value
        return out
    return json.loads(raw, object_pairs_hook=pairs)


def merkle(rows):
    root = {}
    for row in rows:
        current = root
        parts = row['path'].split('/')
        require(all(p not in ('', '.', '..') for p in parts), 'safe path')
        for part in parts[:-1]:
            current = current.setdefault(part, {})
        require(parts[-1] not in current, 'unique path')
        current[parts[-1]] = (row['mode'], row['git_blob'])
    def digest(node):
        entries = []
        for name, item in node.items():
            directory = isinstance(item, dict)
            mode, sha = ('40000', digest(item)) if directory else item
            entries.append((name.encode() + (b'/' if directory else b''),
                            mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(sha)))
        raw = b''.join(value for _, value in sorted(entries))
        return hashlib.sha1(b'tree ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    return digest(root)


def main(root):
    start = time.monotonic_ns()
    zip_raw = (root / 'readback/evidence.zip').read_bytes()
    require(pin(zip_raw) == {'bytes': 5955448, 'sha256': '9c4dc3003db2f78a24a4893d6b03cb20d388f75984c94d3d53ab44aea05f207a',
                            'git_blob': 'e9c675a4ad35fa55cdde2f46bccafa7480ce6bbf'}, 'fixed whole ZIP')
    raw = {}
    inventory = []
    with zipfile.ZipFile(root / 'readback/evidence.zip') as z:
        require(len(z.infolist()) == 27, '27 full original members')
        for info in z.infolist():
            require(info.filename not in raw and not info.is_dir() and not info.filename.startswith('/') and
                    all(p not in ('', '.', '..') for p in info.filename.split('/')), 'member namespace')
            value = z.read(info)
            require(len(value) == info.file_size, 'full member length')
            raw[info.filename] = value
            inventory.append({'path': info.filename, **pin(value), 'crc32': info.CRC})
    archive_index = read_json(raw['evidence/archive-index.json'])
    require(len(archive_index) == 26 and {r['path'] for r in archive_index} == set(raw) - {'evidence/archive-index.json'}, 'all indexed raw members')
    for row in archive_index:
        require(pin(raw[row['path']]) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')}, ('archive index whole byte match', row['path']))
    require(raw['run_projection.py'] == (root / 'run_projection.py').read_bytes() and
            pin(raw['run_projection.py'])['git_blob'] == '1f62a0940bce737c1a1cbc7da5fa8ef117bec714', 'actual exact reviewed controller')
    inputs_raw = gzip.decompress(raw['inputs.json.gz'])
    inputs = read_json(inputs_raw)
    require(inputs_raw == (root / 'inputs.json').read_bytes(), 'original complete two-tree input packet')
    report = read_json(raw['evidence/report.json'])
    projection = read_json(raw['evidence/projection.json'])
    summary = read_json(raw['evidence/tests.summary.json'])
    owner = read_json(raw['evidence/owner.json'])
    request = read_json(raw['evidence/owner.json.request.json'])
    require(report['status'] == 'PASS_17_ORIGINAL_METHODS_IN_EXPLICIT_RETAINED_INPUT_VIEW' and
            report['raw_current_setup_failure_preserved'] is True and report['raw_current_source_qualified'] is False and
            report['original_methods_modified'] is False and report['native_executed'] is False, 'qualification scope')
    require(inputs['candidate_commit'] == report['candidate_commit'] == 'ab64d469e4ea90e8196cc8e2c95c499dd3e90dd9' and
            inputs['reference_commit'] == report['reference_commit'] == '0054e4851ddaffe4cb8caa10de25a886d4f8bcb7', 'exact F29/F28 domains')
    expected = {name: {r['path']: r for r in inputs[name]} for name in ('candidate', 'reference')}
    for name in expected:
        require(len(expected[name]) == len(inputs[name]) == 8603, 'whole 8603 input inventory')
        require(merkle(inputs[name]) == inputs[name + '_tree'], ('input full Merkle', name))
    require(inputs['candidate_tree'] == report['candidate_tree'] == '2333c1f60b154adc8512c117bd6ca19e76b72ccf', 'F29 full tree')
    snapshot_result = {}
    snapshots = {}
    attributes = {'st_ctime_ns', 'st_dev', 'st_gid', 'st_ino', 'st_mode', 'st_mtime_ns', 'st_nlink', 'st_size', 'st_uid'}
    for domain in ('current', 'reference', 'projected'):
        before = raw['evidence/' + domain + '-before.json.gz']
        after = raw['evidence/' + domain + '-after.json.gz']
        require(before == after, (domain, 'complete raw compressed observations before/after'))
        decoded = gzip.decompress(before)
        rows = read_json(decoded)
        require(len(rows) == 8603 and len({r['path'] for r in rows}) == 8603, 'whole physical observed namespace')
        for row in rows:
            require(set(row['stamp']) == attributes and int(row['stamp']['st_size']) == row['pin']['bytes'], 'full nine attributes')
        snapshots[domain] = {row['path']: row for row in rows}
        for suffix in ('before', 'after'):
            claimed = report[domain + '_' + suffix]
            require(claimed['stored'] == pin(before) and claimed['decoded'] == pin(decoded), 'reported full snapshot pin')
        snapshot_result[domain] = {'stored': pin(before), 'decoded': pin(decoded), 'paths': 8603, 'full_nine_attributes_unchanged': True}
    for domain, name in [('current', 'candidate'), ('reference', 'reference')]:
        for path, row in snapshots[domain].items():
            frozen = expected[name][path]
            require(row['pin']['git_blob'] == frozen['git_blob'] and row['pin']['bytes'] == frozen['bytes'], (domain, 'physical Git/full size'))
            require(bool(int(row['stamp']['st_mode']) & 0o111) == (frozen['mode'] == '100755'), 'Git executable semantics')
    changes = projection['changes']
    paths = {'hepta/hia_program_runtime_dispatch.py', 'tests/test_hia_program_runtime_dispatch.py', 'tests/test_hia_current_source_generation.py'}
    require({row['path'] for row in changes} == paths and len(changes) == 3 and projection['complete_unchanged_file_count'] == 8600,
            'exact three retained input substitutions')
    change_result = []
    for row in changes:
        original = base64.b64decode(row['current_raw_base64'], validate=True)
        retained = base64.b64decode(row['retained_raw_base64'], validate=True)
        require(pin(original) == row['physical_current'] == snapshots['current'][row['path']]['pin'] and
                pin(retained) == row['explicit_retained'] == snapshots['projected'][row['path']]['pin'], 'whole before/retained bytes')
        change_result.append({k: v for k, v in row.items() if not k.endswith('_base64')})
    for path in set(snapshots['current']) - paths:
        require(snapshots['current'][path]['pin'] == snapshots['projected'][path]['pin'], ('all 8600 unmodified bytes', path))
    projected_index = read_json(gzip.decompress(raw['evidence/projected-source-index.json.gz']))
    require(len(projected_index) == 8603 and all(row['git_blob'] == snapshots['projected'][row['path']]['pin']['git_blob'] for row in projected_index), 'complete projected physical index')
    original_test_path = 'tests/test_hia_source8_builder_history.py'
    original_test = raw['evidence/inputs/' + original_test_path]
    require(pin(original_test)['git_blob'] == 'b3047242465a95bb3e17827bc521f77f3c88e782' and
            pin(original_test) == projection['unchanged_test'] == summary['original_test'] == snapshots['current'][original_test_path]['pin'] ==
            snapshots['projected'][original_test_path]['pin'], 'entire original 17-method test unchanged')
    tree = ast.parse(original_test)
    cls = next(x for x in tree.body if isinstance(x, ast.ClassDef) and x.name == 'Source8BuilderHistoryTests')
    ids = sorted('tests.test_hia_source8_builder_history.Source8BuilderHistoryTests.' + x.name for x in cls.body
                 if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef)) and x.name.startswith('test_'))
    require(len(ids) == 17 and ids == summary['planned_test_ids'] == projection['declared_original_method_ids'], 'all exact original test IDs')
    require([x['id'] for x in summary['events'] if x['event'] == 'start'] == ids and
            [x['id'] for x in summary['events'] if x['event'] == 'stop'] == ids and len(summary['events']) == 34, 'all original methods started and completed')
    require(summary['tests_run'] == 17 and summary['was_successful'] is True and
            all(summary[k] == [] for k in ('errors', 'failures', 'skipped', 'expected_failures', 'unexpected_successes')) and
            summary['raw_current_source_qualified'] is False and summary['native_executed'] is False, 'actual full 17 result')
    require(raw['evidence/tests.stdout'] == b'' and b'Ran 17 tests' in raw['evidence/tests.stderr'] and
            raw['evidence/tests.stderr'].endswith(b'\nOK\n'), 'complete original unittest streams')
    for name in ('stdout', 'stderr'):
        require(report[name] == pin(raw['evidence/tests.' + name]), ('original stream pin', name))
    require(request['qualification_seconds'] == owner['qualification_seconds'] == report['qualification_seconds'] == 60 and
            request['cleanup_seconds'] == owner['cleanup_seconds'] == report['cleanup_seconds'] == 3, 'unchanged original 60+3')
    require(request['deadline_ns'] - request['started_ns'] == 60000000000 and
            request['env'] == {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8', 'PYTHONDONTWRITEBYTECODE': '1'}, 'original environment and absolute deadline')
    require(owner['request_sha256'] == pin(raw['evidence/owner.json.request.json'])['sha256'] and
            owner['returncode'] == 0 and owner['timed_out'] is False and owner['exit_observed_before_deadline'] is True and
            owner['event_overflow'] is False and owner['interrupted_signals'] == [] and owner['subreaper_enabled'] is True, 'original owner result')
    cleanup = owner['cleanup']
    require(cleanup['complete'] and cleanup['observed_echild'] and cleanup['leader_reaped'] and not cleanup['deadline_exceeded'] and
            cleanup['errors'] == cleanup['remaining_direct_children'] == [] and cleanup['elapsed_ns'] <= 3000000000, 'original cleanup complete inside budget')
    for row in owner['direct_and_adopted_children']:
        require(any(x['kind'] == 'owned_child_reaped' and x['pid'] == row['pid'] and x['start_ticks'] == row['start_ticks'] for x in owner['events']), 'PID/starttime complete terminal pair')
    require(report['control_files']['before'] == report['control_files']['after'], 'controller/input full bytes and nine attributes unchanged')
    require(projection['source_files'] == 8603, 'complete projection source count')
    audited = {path[len('evidence/inputs/'):]: value for path, value in raw.items() if path.startswith('evidence/inputs/')}
    require(len(audited) == 8, 'eight complete original audit sources')
    for path, value in audited.items():
        require(pin(value) == snapshots['current'][path]['pin'], ('complete original input audit source', path))
    workflows = read_json((root / 'reference/all-workflows.json').read_bytes())
    require(len(workflows) == 17, 'all F29 workflows')
    workflow_rows = []
    for row in workflows:
        raw_workflow = row['raw'].encode()
        require(pin(raw_workflow)['git_blob'] == row['sha'] == expected['candidate'][row['path']]['git_blob'] and
                len(raw_workflow) == row['size'], 'whole exact F29 workflow bytes')
        hits = []
        for ordinal, line in enumerate(row['raw'].splitlines(), 1):
            if 'unittest discover' in line or 'pytest' in line or 'defaultTestLoader.discover' in line:
                hits.append({'line': ordinal, 'text': line})
                require('unittest discover' in line and re.search(r"-p 'test_hia_(?:machine_x64_privileged|x86_[^']+)\.py'", line), 'only explicit unrelated x86 discovery patterns')
        require('tests.test_hia_source8_builder_history' not in row['raw'] and 'Source8BuilderHistoryTests' not in row['raw'], 'no direct old17 workflow selector')
        workflow_rows.append({'path': row['path'], **pin(raw_workflow), 'discovery_lines': hits})
    gate = (root / 'reference/run_hia_unittest_gate.py').read_bytes()
    require(pin(gate)['git_blob'] == 'e3fd4bd38f16ae32c8b6e2c403d15f24f9a8d08d', 'exact explicit selector gate')
    gate_ast = ast.parse(gate)
    require(any(isinstance(x, ast.Call) and any(k.arg == 'nargs' and isinstance(k.value, ast.Constant) and k.value.value == '+' for k in x.keywords) for x in ast.walk(gate_ast)) and b'load_declared_suite' in gate, 'declared selector requirement')
    return {'schema': 'hepta.source8.original17.independent-readback.v1',
            'result': 'PASS_17_ORIGINAL_METHODS_IN_EXPLICIT_RETAINED_INPUT_VIEW',
            'original_zip': pin(zip_raw), 'full_original_members': inventory,
            'original_report': pin(raw['evidence/report.json']), 'original_controller': pin(raw['run_projection.py']),
            'candidate_head': inputs['candidate_commit'], 'candidate_tree': inputs['candidate_tree'],
            'reference_head': inputs['reference_commit'], 'reference_tree': inputs['reference_tree'],
            'projection_content_tree': merkle(projected_index), 'three_full_input_substitutions': change_result,
            'all_8600_other_files_unchanged': True, 'snapshots': snapshot_result,
            'original_test': pin(original_test), 'all_original_17_test_ids': ids,
            'actual_summary': summary, 'original_owner': owner, 'original_request': request,
            'bounded_owner_historical_descendant_inventory_complete': owner['historical_descendant_inventory_complete'],
            'workflow_inventory': workflow_rows, 'explicit_selector_gate': pin(gate),
            'ci_entry_finding': 'All seventeen exact F29 workflow files contain no direct selector for the retained old Source8 seventeen-method class. Their only discover calls are explicit unrelated x86 file patterns. The original unittest gate requires explicit declared selectors. This does not assert that arbitrary external commands or every transitive tool can never invoke the old module.',
            'raw_current_setup_failure_preserved': True, 'raw_current_source_qualified': False,
            'product_files_modified_by_reader': False, 'native_executed': False,
            'needed_product_change': 'None established by this original-domain result. Direct raw-current use of the old module remains a separate unresolved entry mismatch; no workflow, method, assertion, or fixture was changed to erase it.',
            'limits': ['Before/after observations are the actual captured full 8603-file observations; this local reader does not claim to have reobserved remote inodes.',
                       'The owner explicitly reports historical_descendant_inventory_complete=false. PID/start terminal pairs, final ECHILD and empty direct child list are verified without upgrading that field.',
                       'No native, performance, current VM semantic or full CI qualification follows from this retained-input historical test run.'],
            'elapsed_ns': time.monotonic_ns() - start}


if __name__ == '__main__':
    root = Path(sys.argv[1])
    value = main(root)
    output = root / 'readback/independent-readback.json'
    output.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'result': value['result'], 'elapsed_ns': value['elapsed_ns'], 'report': pin(output.read_bytes())}))
