"""Bind the original default workflow to an actually produced F4.

This only writes a reviewed runner/baseline/request package. It does not create
a source commit, move a ref, install dependencies, or execute a product.
"""
from pathlib import Path
import argparse
import ast
import difflib
import hashlib
import json
import os
import re
import stat

HERE = Path(__file__).resolve().parent
S4 = '17cd3de53a8da933cbe3425a3e5e11c2469c747e'
S4_TREE = 'af2d4aac2771c2867d3b4ab1657e191ef795f538'
NATIVE_JOB = '1a25763eca3-e37d-1e1c2'
NATIVE_DIGEST = '74ea7d1058961f67eb5c6d2a2fcd8559dc2a82fdc6e67894bc4949d605c56c97'
BASELINE_PIN = (10185, '4a71966dc92ed816f89e313aa6a3be8a5d40f64f8ecffdf50237ec6197fd91f6')
RUNNER_PIN = (35963, '39a58e79929c666acb9564aef6bb70d343ab3e26c2f5c47ee59be3907f571cb7')
S4_PIN = (2755863, 'b65daf57d6e97a5fffcaf44aaadce2dbbd9a9a13ee9af52326b9dae5c9018e80')
REMOTE = '/home/qq/hia-audit-96e358051fdd-root-F4-default-native-v1'
PYTHON = '/home/qq/hia-audit-96e358051fdd-verifier-F2-default-native-v1/venv/bin/python'
DELIVERY_PATHS = {
    'native/bootstrap/linux-x86_64/bin/hia-cold-build',
    'native/bootstrap/linux-x86_64/bin/hia-cold-process-owner',
    'native/bootstrap/linux-x86_64/bin/hia-cold-qualification-driver',
    'native/bootstrap/linux-x86_64/bin/hia-independent-subprocess',
    'native/bootstrap/linux-x86_64/bin/hia-seed-assembly',
    'native/bootstrap/linux-x86_64/bin/hia-seed-backend',
    'native/bootstrap/linux-x86_64/bin/hia-seed-filter-pack',
    'native/bootstrap/linux-x86_64/bin/hia-seed-projector',
    'native/bootstrap/linux-x86_64/manifest.json',
    'native/frontend/linux-x86_64/bin/hia-native-distribution',
    'native/frontend/linux-x86_64/bin/hia-subprocess-wheel',
    'native/frontend/linux-x86_64/manifest.json',
    'native/frontend/linux-x86_64/sources.hiasxm',
}


def pairs_unique(items):
    result = {}
    for key, value in items:
        assert key not in result, key
        result[key] = value
    return result


def parse(raw):
    def reject(value):
        raise ValueError('nonfinite JSON: ' + value)
    return json.loads(raw, object_pairs_hook=pairs_unique, parse_constant=reject)


def read(path, maximum=8 * 1024 * 1024):
    path = Path(path)
    assert path.is_absolute() and path.resolve(strict=True) == path
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC), 'rb') as stream:
        first = os.fstat(stream.fileno())
        assert stat.S_ISREG(first.st_mode) and first.st_nlink == 1 and 0 <= first.st_size <= maximum
        raw = stream.read(first.st_size + 1)
        last = os.fstat(stream.fileno())
    fields = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    assert fields(first) == fields(last) == fields(path.lstat()) and len(raw) == first.st_size
    return raw


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def pinned(path, expected):
    raw = read(path)
    assert (len(raw), hashlib.sha256(raw).hexdigest()) == expected, str(path)
    return raw


def git_object(kind, raw):
    return hashlib.sha1(kind + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def source_rows(value):
    assert type(value['files']) is list and len(value['files']) == 9324
    rows = {}
    for row in value['files']:
        assert set(row) == {'path', 'bytes', 'sha256', 'git_blob', 'git_mode', 'mode'}
        name = row['path']
        assert name not in rows and not name.startswith('/') and '..' not in Path(name).parts
        assert row['git_mode'] in ('100644', '100755')
        assert row['mode'] == (0o755 if row['git_mode'] == '100755' else 0o644)
        assert type(row['bytes']) is int and row['bytes'] >= 0
        assert re.fullmatch('[0-9a-f]{40}', row['git_blob']) and re.fullmatch('[0-9a-f]{64}', row['sha256'])
        rows[name] = row
    return rows


def source_tree(rows):
    root = {}
    for path, row in rows.items():
        parts = path.split('/')
        node = root
        for name in parts[:-1]:
            node = node.setdefault(name, {})
        assert parts[-1] not in node
        node[parts[-1]] = (row['git_mode'], row['git_blob'])

    def walk(node):
        entries = []
        for name, value in node.items():
            if isinstance(value, dict):
                mode, digest, order = '40000', walk(value), name.encode() + b'/'
            else:
                mode, digest = value
                order = name.encode()
            entries.append((order, mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(digest)))
        return git_object(b'tree', b''.join(data for _, data in sorted(entries)))

    return walk(root)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full-files', type=Path, required=True)
    parser.add_argument('--publication', type=Path, required=True)
    parser.add_argument('--delivery-manifest', type=Path, required=True)
    parser.add_argument('--commit', type=Path, required=True)
    parser.add_argument('--expected-head', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert re.fullmatch('[0-9a-f]{40}', args.expected_head)
    commit_raw = read(args.commit)
    assert git_object(b'commit', commit_raw) == args.expected_head
    header = commit_raw.split(b'\n\n', 1)[0].splitlines()
    assert [line for line in header if line.startswith(b'parent ')] == [b'parent ' + S4.encode()]
    tree_lines = [line for line in header if line.startswith(b'tree ')]
    assert len(tree_lines) == 1 and re.fullmatch(b'tree [0-9a-f]{40}', tree_lines[0])
    child_tree = tree_lines[0][5:].decode()
    full_raw, publication_raw, delivery_raw = (read(p) for p in (args.full_files, args.publication, args.delivery_manifest))
    full, publication, delivery = map(parse, (full_raw, publication_raw, delivery_raw))
    assert full['base'] == S4 and full['tree'] == child_tree
    assert publication['source_parent'] == S4 and publication['source_parent_tree'] == S4_TREE
    assert publication['parents'] == [S4] and publication['tree'] == child_tree
    assert publication['native_source_derivation_passed'] is True
    assert publication['operator_job_id'] == NATIVE_JOB and publication['operator_request_digest'] == NATIVE_DIGEST
    assert publication['full_file_manifest'] == pin(full_raw) and publication['delivery_manifest'] == pin(delivery_raw)
    assert publication['delivery_members'] == 13 and publication['actual_source_head_and_active_index_unchanged'] is True
    assert delivery['schema'] == 'hepta.audit.operator-native-derivation-delivery.v1' and delivery['passed'] is True
    assert delivery['source']['head'] == S4 and delivery['source']['tree'] == S4_TREE
    assert delivery['operator_execution']['id'] == NATIVE_JOB and delivery['operator_execution']['request_digest'] == NATIVE_DIGEST
    assert set(delivery['files']) == DELIVERY_PATHS
    s4_raw = pinned(HERE / 'ACTUAL-S4-INPUTS.json', S4_PIN)
    s4 = parse(s4_raw)
    assert s4['head'] == S4 and s4['tree'] == S4_TREE
    before, after = source_rows(s4), source_rows(full)
    assert source_tree(before) == S4_TREE and source_tree(after) == child_tree
    assert set(before) == set(after)
    actual_changed = {name: row for name, row in after.items() if before[name] != row}
    assert actual_changed == publication['files'] and len(actual_changed) == publication['changed_paths']
    assert set(actual_changed) <= DELIVERY_PATHS
    for name, expected in delivery['files'].items():
        assert all(after[name][key] == expected[key] for key in ('bytes', 'sha256', 'git_blob', 'git_mode')), name
        assert expected['mode'] == (0o500 if expected['git_mode'] == '100755' else 0o400), name
    total = sum(row['bytes'] for row in after.values())
    assert publication['complete_source_files'] == len(after) == 9324
    assert publication['complete_source_bytes'] == total

    old_baseline_raw = pinned(HERE / 'ORIGINAL-DEFAULT_BASELINE.json', BASELINE_PIN)
    original_runner = pinned(HERE / 'ORIGINAL-default-native-workflow-runner-v1.py', RUNNER_PIN)
    original_baseline = parse(old_baseline_raw)
    baseline = parse(old_baseline_raw)
    baseline['source'] = {'head': args.expected_head, 'tree': child_tree, 'parent': S4, 'files': len(after), 'bytes': total}
    for name, old in original_baseline['critical_source_pins'].items():
        baseline['critical_source_pins'][name] = {key: after[name][key] for key in old}
        if name not in actual_changed:
            assert baseline['critical_source_pins'][name] == old, name
    assert {k: v for k, v in baseline.items() if k not in ('source', 'critical_source_pins')} == {k: v for k, v in original_baseline.items() if k not in ('source', 'critical_source_pins')}
    baseline_raw = (json.dumps(baseline, sort_keys=True, indent=2) + '\n').encode()
    baseline_sha = hashlib.sha256(baseline_raw).hexdigest()
    runner = original_runner.replace(BASELINE_PIN[1].encode(), baseline_sha.encode())
    assert original_runner.count(BASELINE_PIN[1].encode()) == 1
    before_label = b'Original native-default workflow on the exact published F2.'
    after_label = b'Original native-default workflow on the exact published F4.'
    assert runner.count(before_label) == 1
    runner = runner.replace(before_label, after_label)
    def definitions(raw):
        return {node.name: ast.dump(node, include_attributes=False) for node in ast.parse(raw).body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
    assert definitions(runner) == definitions(original_runner)
    request = {
        'host': 'ai395', 'executable': PYTHON,
        'args': ['-I', '-B', REMOTE + '/default-native-workflow-runner-v1.py', '--source', REMOTE + '/source', '--output', REMOTE + '/campaign', '--head', args.expected_head, '--tree', child_tree, '--parent', S4, '--python', PYTHON, '--expected-source-files', str(len(after)), '--expected-source-bytes', str(total)],
        'cwd': REMOTE, 'env': {'GIT_NO_LAZY_FETCH': '1', 'GIT_OPTIONAL_LOCKS': '0', 'GIT_TERMINAL_PROMPT': '0', 'PYTHONDONTWRITEBYTECODE': '1'},
        'idempotency_key': 'hia-audit-96e358-final-F4-native-default-v1', 'timeout_seconds': 21630,
    }
    result = {
        'schema': 'hia.audit.actual-F4-default-freeze.v1', 'source': baseline['source'],
        'actual_commit': pin(commit_raw), 'actual_full_files': pin(full_raw), 'actual_publication': pin(publication_raw), 'actual_delivery': pin(delivery_raw),
        'full_S4_and_actual_F4_Git_trees_reconstructed': True, 'only_actual_original13_delivery_paths_may_change': True,
        'baseline': pin(baseline_raw), 'runner': pin(runner), 'original_runner': pin(original_runner),
        'runner_all_functions_and_classes_unchanged': True, 'runner_only_baseline_SHA_and_description_changed': True,
        'all_original_four_blocks_budgets_and_native_stage_contracts_unchanged': True,
        'original_total_seconds': 21600, 'h_supervisor_seconds': 21630,
        'source_physical_preparation_still_required': True, 'same_existing_qualified_Python31214_requires_launch_time_recheck': True,
        'launch_sent': False, 'product_qualified': False, 'entire_worker_qualified': False,
    }
    output = args.output
    assert output.is_absolute() and output.parent.resolve(strict=True) == output.parent
    output.mkdir(mode=0o700, exist_ok=False)
    payloads = {
        'DEFAULT_BASELINE.json': baseline_raw,
        'default-native-workflow-runner-v1.py': runner,
        'PROCESS_REQUEST.json': (json.dumps(request, sort_keys=True, indent=2) + '\n').encode(),
        'FREEZE.json': (json.dumps(result, sort_keys=True, indent=2) + '\n').encode(),
        'RUNNER.diff': ''.join(difflib.unified_diff(original_runner.decode().splitlines(keepends=True), runner.decode().splitlines(keepends=True), fromfile='original-F2-runner', tofile='actual-F4-runner')).encode(),
        'BASELINE.diff': ''.join(difflib.unified_diff(old_baseline_raw.decode().splitlines(keepends=True), baseline_raw.decode().splitlines(keepends=True), fromfile='original-F2-baseline', tofile='actual-F4-baseline')).encode(),
    }
    for name, raw in payloads.items():
        with (output / name).open('xb') as stream:
            stream.write(raw)
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
