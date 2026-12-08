"""Independent data-only review of the fixed completed Runtime73 release."""
import hashlib
import json
import pathlib
import re
import tarfile

B = pathlib.Path('/tmp/hia-runtime-successor-release-evidence-96e358')
A = pathlib.Path('/tmp/hia-runtime-successor-release-author-96e358')
HEAD = '73d66a1dfc2d38d0a865e1f40544bdaa9ab9f5c1'
TREE = '80735d70ccf6729b449a769de3fad19449752779'
PARENT = '45b28f2bdd87757f03ad1c78db82964402064398'

def digest(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def strict(raw):
    def pairs(rows):
        out = {}
        for k, v in rows:
            assert k not in out, ('duplicate JSON key', k)
            out[k] = v
        return out
    return json.loads(raw, object_pairs_hook=pairs)

def pin(raw, expected):
    assert digest(raw) == {k: expected[k] for k in ('bytes', 'sha256')}

def git_hash(kind, raw):
    return hashlib.sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()

def tree_hash(leaves):
    root = {}
    for path, (mode, blob) in leaves.items():
        parts = path.split('/')
        assert parts and all(x not in ('', '.', '..') for x in parts)
        node = root
        for part in parts[:-1]:
            node = node.setdefault(part, {})
            assert isinstance(node, dict)
        assert parts[-1] not in node
        node[parts[-1]] = (mode, blob)
    def visit(node):
        rows = []
        for name, value in node.items():
            directory = isinstance(value, dict)
            mode, sha = ('40000', visit(value)) if directory else value
            sort = name.encode() + (b'/' if directory else b'')
            rows.append((sort, mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(sha)))
        return git_hash('tree', b''.join(v for _, v in sorted(rows)))
    return visit(root)

def owners_ok(owner):
    assert owner['complete'] is True and owner['observed_echild'] is True
    for key in ('errors', 'live_children_killed', 'remaining_direct_children', 'interrupted_signals'):
        assert owner[key] == [], (key, owner[key])
    assert owner['external_operator_unit_cleanup_required'] is False

archive = B / 'original-release-evidence.tar.xz'
archive_raw = archive.read_bytes()
pin(archive_raw, {'bytes': 3735468, 'sha256': '956c6f60a604490dbbd9ddf4568bcd044f446ae21eb1d0f2e474ce0e3ab74407'})
with tarfile.open(archive, 'r:xz') as tf:
    members = tf.getmembers()
    assert len(members) == 54 and all(x.isfile() for x in members)
    assert len({x.name for x in members}) == 54
    assert all(not pathlib.PurePosixPath(x.name).is_absolute() and '..' not in pathlib.PurePosixPath(x.name).parts for x in members)
    data = {x.name: tf.extractfile(x).read() for x in members}
manifest = strict(data.pop('ORIGINAL_MANIFEST.json'))
assert len(manifest) == 53 and set(manifest) == set(data)
for name, raw in data.items():
    pin(raw, manifest[name])
    assert (B / 'original-53' / name).read_bytes() == raw

r = strict(data['RESULT.json'])
pin(data['RESULT.json'], {'bytes': 90118, 'sha256': 'b034367d2288762dd18d87b2841ffa7ceb9bae6796274021d9b601ccc6ce8706'})
assert r['passed'] is True and r['status'] == 'FINAL_RUNTIME_ORIGINAL_PRIVATE_RELEASE_PASS'
assert r['source_commit'] == HEAD and r['source_tree'] == TREE and r['source_parents'] == [PARENT]
assert r['original_whole_job_seconds'] == 5400 and r['elapsed_seconds'] < 5400
assert r['qualification_deadline_met'] and not r['failed_evidence_grace_extends_qualification']
assert not r['terminal_evidence_outside_qualification_allowed_only_for_failure']
assert not r['github_actions_execution']
authority = strict(strict((B / 'ROOT-AUTHORITATIVE-STATUS.json').read_bytes())['content'][0]['text'])
assert authority['job_id'] == '1a2579545b2-e37d-1e4a2' and authority['state'] == 'succeeded'
assert authority['exit_code'] == 0 and not authority['timed_out']
assert all(authority[k] for k in ('output_complete', 'output_durable', 'terminal_publication_confirmed'))

assert len(r['commands']) == 22
for command in r['commands']:
    assert command['exit_code'] == 0 and command['status'] == 'PASSED'
    assert command['observation_inside_original_qualification_deadline'] is True
    assert command['started_after_seconds'] + command['elapsed_seconds'] <= 5400
    owners_ok(command['process_ownership'])
    for channel in ('stdout', 'stderr'):
        pin(data[command[channel]['path']], command[channel])
owners_ok(r['pre_source_terminal_ownership'])
owners_ok(r['terminal_process_ownership'])
for block in r['product_blocks']:
    assert block['status'] == 'PASSED'
    path = 'scripts/original-step-%02d.sh' % block['index']
    pin(data[path], block['script'])
    assert data[path] == (A / pathlib.Path(path).name).read_bytes()
assert [x['index'] for x in r['product_blocks']] == [3, 4, 5]

assert data['SOURCE_BEFORE.json'] == data['SOURCE_AFTER.json']
assert r['source_before'] == r['source_after']
pin(data['SOURCE_BEFORE.json'], r['source_before']['manifest'])
source = strict(data['SOURCE_BEFORE.json'])
assert len(source['files']) == 30976
assert sum(x['bytes'] for x in source['files'].values()) == 1222398886
leaves = {name: ('100755' if row['physical_mode'] == 0o755 else '100644', row['git_blob'])
          for name, row in source['files'].items()}
assert all(row['physical_mode'] in (0o644, 0o755) for row in source['files'].values())
assert tree_hash(leaves) == TREE
tree_rows = {}
for row in data['logs/002-SOURCE_BEFORE-tree.stdout'].split(b'\0')[:-1]:
    meta, name = row.split(b'\t', 1)
    mode, kind, blob = meta.decode().split()
    assert kind == 'blob' and name.decode() not in tree_rows
    tree_rows[name.decode()] = (mode, blob)
assert tree_rows == leaves
staged_rows = {}
for row in data['logs/003-SOURCE_BEFORE-staged.stdout'].split(b'\0')[:-1]:
    meta, name = row.split(b'\t', 1)
    mode, blob, stage = meta.decode().split()
    assert stage == '0' and name.decode() not in staged_rows
    staged_rows[name.decode()] = (mode, blob)
assert staged_rows == leaves
for before, after in ((0, 16), (1, 17), (2, 18), (3, 19), (4, 20), (5, 21)):
    assert data[r['commands'][before]['stdout']['path']] == data[r['commands'][after]['stdout']['path']]
raw_commit = data['logs/001-SOURCE_BEFORE-raw-commit.stdout']
assert git_hash('commit', raw_commit) == HEAD
assert re.findall(rb'^parent (\w+)$', raw_commit, re.M) == [PARENT.encode()]
assert raw_commit.startswith(('tree ' + TREE + '\n').encode())
assert r['auxiliary_inputs_before'] == r['auxiliary_inputs_after']

pattern = re.compile(r'^\s*(PASS|FAIL|TIMEOUT|LEAK|XFAIL|XPASS)\s+\[\s*([0-9.]+)s\]\s+\(\s*(\d+)/(\d+)\)\s+(\S+)\s+(.+)$', re.M)
def parse_tests(raw, unique, occurrences):
    text = re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]', '', raw.decode())
    matches = pattern.findall(text)
    assert len(matches) == occurrences
    domain = {}
    for status, seconds, position, denominator, binary, method in matches:
        key = binary + ' ' + method
        value = {'binary': binary, 'test': method, 'status': status, 'seconds': float(seconds),
                 'position': int(position), 'denominator': int(denominator)}
        assert key not in domain or domain[key] == value
        domain[key] = value
    assert len(domain) == unique
    assert {v['position'] for v in domain.values()} == set(range(1, unique + 1))
    assert {v['denominator'] for v in domain.values()} == {unique}
    return domain
log = data['logs/013-original-release-step-3.stderr']
current = parse_tests(log, 2813, 2813)
assert current == strict(data['CURRENT-NEXTEST-EXECUTED-DOMAIN.json'])
assert all(v['status'] == 'PASS' for v in current.values())
assert 'Summary [1600.631s] 2813 tests run: 2813 passed (1 slow), 50 skipped' in log.decode()
assert re.search(r'\nRan 9 tests in 0\.685s\n\nOK\n\Z', log.decode())
old_raw = pathlib.Path('/tmp/hia-runtime-512-complete-log-recovery-96e358/original-nextest-all-features.log').read_bytes()
pin(old_raw, r['historical_domain']['log'])
old = parse_tests(old_raw, 2732, 2736)
assert set(old) <= set(current) and len(set(current) - set(old)) == 81
assert sum(v['status'] == 'FAIL' for v in old.values()) == 4

release = r['release']
assert data['release/manifest.json'] == data['release/bundle/manifest.json']
pin(data['release/manifest.json'], release['manifest'])
pin(data['release/bundle/manifest.json'], release['bundle_manifest'])
package = strict(data['release/manifest.json'])
assert package['source_commit'] == HEAD and package['source_tree'] == TREE
assert len(package['files']) == len(release['files']) == 116
assert package['cargo_lock_sha256'] == source['files']['Cargo.lock']['sha256']
for name, row in package['files'].items():
    assert release['files'][name] == {'bytes': row['bytes'], 'sha256': row['sha256'], 'physical_mode': int(row['mode'], 8)}
assert release['regular_members'] == 117 and release['all_archive_entries'] == 127
assert release['entire_archive_reread_and_member_hashes_checked'] is True
assert set(release['cargo_output_link_groups']) == {'bin/hepta-runtime', 'bin/hepta-runtime-jobctl'}
for name, record in release['cargo_output_link_groups'].items():
    links = record['cargo_output_links']
    assert links['complete_group_stable_before_and_after_bytes'] and links['link_count'] == 2
    peers = links['peers']
    assert len(peers) == 2 and 'release/' + pathlib.Path(name).name in peers
    assert len([p for p in peers if p.startswith('release/deps/')]) == 1
    assert len({tuple(v) for v in peers.values()}) == 1
    assert all(v[5] == 2 and v[6] == record['bytes'] for v in peers.values())
    assert record['physical'] in list(peers.values())
    assert all(record[k] == package['files'][name][k] for k in ('bytes', 'sha256'))
assert not r['claims']['native_campaign_qualified'] and not r['claims']['whole_runtime_qualified']
assert not r['claims']['production_activated']

review = {
    'schema': 'hepta.audit.runtime73.original-release.root-complete-review.v1',
    'root_review_passed': True,
    'scope': 'Complete data-only review; no product or test reexecution.',
    'job_id': authority['job_id'], 'commit': HEAD, 'tree': TREE, 'sole_parent': PARENT,
    'archive': digest(archive_raw), 'original_members': 53, 'archive_members': 54,
    'all_53_originals_completely_read_and_sha256_checked': True,
    'result': digest(data['RESULT.json']), 'original_scripts_unchanged': [3, 4, 5],
    'original_budget_seconds': 5400, 'elapsed_seconds': r['elapsed_seconds'],
    'complete_source_maps_identical': True, 'source_files': 30976, 'source_bytes': 1222398886,
    'source_map': digest(data['SOURCE_BEFORE.json']),
    'raw_commit_and_complete_git_tree_and_staged_entries_recomputed': True,
    'all_44_command_output_streams_completely_read_and_pinned': True,
    'outer_owner_records': 24, 'all_owners_ECHILD_no_live_kill': True,
    'nextest_unique_executed_and_passed': 2813, 'nextest_duplicate_rows': 0,
    'nextest_skipped_summary_count': 50, 'skip_ids_available_in_original_log': False,
    'historical_2732_unique_ids_all_retained_and_passed': True,
    'historical_four_failed_ids_currently_pass': True, 'new_executed_ids': 81,
    'additional_file_capabilities_reported_tests': 9,
    'file_capabilities_individual_ids_in_original_log': False,
    'source_bound_release_payload_files': 116, 'release_archive_regular_members': 117,
    'release_archive_all_entries': 127, 'release_archive': {k: release['archive'][k] for k in ('bytes', 'sha256')},
    'release_manifests_cross_checked': True,
    'both_closed_Cargo_hardlink_group_receipts_checked': True,
    'product_binaries_and_release_tar_separately_downloaded_and_rehashed_by_root': False,
    'artifact_verification_scope': 'The unchanged original release reader fully read the archive, every member and the two bounded Cargo link groups; this review completely reads its reports and both manifests, not the untransferred binary bytes.',
    'old_release_failure_rewritten': False, 'whole_runtime_qualified': False,
    'native_campaign_qualified': False, 'production_activated': False,
}
out = B / 'ROOT-COMPLETE-RELEASE-REVIEW.json'
raw = (json.dumps(review, sort_keys=True, indent=2) + '\n').encode()
if out.exists():
    assert out.read_bytes() == raw
else:
    out.write_bytes(raw)
print(json.dumps({'passed': True, 'review': str(out), **digest(raw)}, sort_keys=True))
