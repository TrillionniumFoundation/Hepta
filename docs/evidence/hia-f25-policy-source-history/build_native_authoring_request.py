"""Prepare a reviewable exact-F24 native source author; never launch it."""
from pathlib import Path
import ast
import base64
import copy
import difflib
import gzip
import hashlib
import json

BASE = Path(__file__).resolve().parent
WORKSPACE = BASE.parent
ACTUAL = WORKSPACE / 'nominal-publication-f24-authoring-v1/complete-artifact/files'
REFERENCE = WORKSPACE / 'nominal-publication-f24-authoring-v1/review-final'
TARGET = BASE / 'native-authoring-v1'
HEAD = '19770161b2589ff80457482f96f8006b3da81693'
TREE = '2de877afbc69f2f5dd81028499aec3d63f68014c'
OLD = '9bc700ad066756e89f02071f6796804fd7fb21d9'
OLD_TREE = '3bec677c931562458f2351f4bb98c9ef02bd0c32'
REMOTE = '/home/qian-qi/HeptaRuntimeTasks/hia-f25-cold-policy-history-a0c846c577cc-v1'
AUTHORED = '/home/qian-qi/HeptaRuntimeTasks/hia-f24-nominal-publication-a0c846c577cc-v1/source'
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
PLAN = 'examples/hia_bootstrap/cold_build_plans/00-semantic-roots.hiacases'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def wire(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


source_packet = json.loads((BASE / 'candidate-payload-source.json').read_bytes())
manifest = source_packet['manifest']
original_request = json.loads((REFERENCE / 'REQUEST.json').read_bytes())
materialization = json.loads((WORKSPACE / 'f24-original-five-prepare-v1/materialization-input.json').read_bytes())
old = (REFERENCE / 'native_source_author.py').read_bytes()
assert pin(old)['git_blob'] == 'b1136b88d2966884d48cbfb4ff4a121671ba01da'
base_pack = base64.b64decode(materialization['pack_base64'], validate=True)
assert pin(base_pack)['sha256'] == materialization['pack_sha256']
after_inventory = json.loads((ACTUAL / 'source-after.json').read_bytes())
new_by_path = {row['path']: row for row in after_inventory}
base_transfer = {
    'head': HEAD, 'tree': TREE, 'parent': OLD, 'authored_source': AUTHORED,
    'pack_base64': materialization['pack_base64'], 'pack_pin': pin(base_pack),
    'commit_raw_sha256': materialization['commit_raw_sha256'],
    'source_blobs': [new_by_path[row['path']] for row in materialization['changes']],
}
for label, filename in (('source_before', 'source-before.json'), ('source_after', 'source-after.json'), ('actual_report', 'report.json')):
    raw = (ACTUAL / filename).read_bytes()
    base_transfer[label] = {'path': str(Path(AUTHORED).parent / 'source-authoring-v1/evidence' / filename), 'pin': pin(raw)}
generated = {row['path']: row for row in source_packet['generated']}
payload = {
    'schema': 'hepta.f25-policy-history-source-authoring.payload.v1',
    'base_commit': HEAD, 'base_tree': TREE,
    'before_files': manifest['before_files'], 'after_files': manifest['after_files'],
    'before_bytes': manifest['before_bytes'], 'after_bytes': manifest['after_bytes'],
    'after_tree': manifest['expected_after_tree_comparison_only'],
    'overlays': source_packet['overlays'],
    'expected_contract_comparison_only': generated[CONTRACT],
    'expected_plan_comparison_only': generated[PLAN],
    'contract_changed_leaves': [PLAN],
    'f24_base_transfer': base_transfer,
    'preserved_f24_nominal_paths': [row['path'] for row in base_transfer['source_blobs'] if row['path'] != CONTRACT],
}
payload_raw = wire(payload)
compressed = gzip.compress(payload_raw, compresslevel=9, mtime=0)
carrier = {'schema': 'hepta.f25-source-authoring.data-carrier.v1', 'compression': 'gzip',
           'payload': pin(payload_raw), 'compressed': pin(compressed),
           'base64': base64.b64encode(compressed).decode()}
carrier_raw = wire(carrier)
assert len(carrier_raw) < 1 << 20
assert gzip.decompress(base64.b64decode(carrier['base64'], validate=True)) == payload_raw
text = old.decode()
edits = []


def replace(before, after, count=1):
    global text
    assert text.count(before) == count, (before[:100], text.count(before), count)
    text = text.replace(before, after)
    edits.append({'before': before, 'after': after, 'count': count})


def assignment(name, expression):
    tree = ast.parse(text)
    node = next(node for node in tree.body if isinstance(node, ast.Assign) and
                any(isinstance(target, ast.Name) and target.id == name for target in node.targets))
    lines = text.splitlines(True)
    before = ''.join(lines[node.lineno - 1:node.end_lineno])
    replace(before, name + ' = ' + expression + '\n')


replace('"""Author the F24 nominal source candidate from exact F23; no qualification is inherited."""',
        '"""Author the policy source-history candidate from exact F24; no qualification is inherited."""')
assignment('HEAD', repr(HEAD))
assignment('TREE', repr(TREE))
assignment('TASK_ROOT', 'Path(' + repr(REMOTE) + ')')
assignment('NEW_TEST', 'None')
assignment('OVERLAY_PATHS', repr(set(row['path'] for row in payload['overlays'])))
assignment('ALLOWED', 'OVERLAY_PATHS | {CONTRACT, PLAN}')
assignment('NATIVE_LEAVES', '{PLAN}')
replace('CONTRACT = "docs/HIA_SELFHOST_CORE_SUPPORT.json"\n',
        'CONTRACT = "docs/HIA_SELFHOST_CORE_SUPPORT.json"\n' +
        'PLAN = ' + repr(PLAN) + '\n' +
        'REFERENCE_HEAD = ' + repr(OLD) + '\n' +
        'REFERENCE_TREE = ' + repr(OLD_TREE) + '\n' +
        'AUTHORED_SOURCE = Path(' + repr(AUTHORED) + ')\n')
assignment('PAYLOAD_PIN', repr(pin(payload_raw)))
assignment('COMPRESSED_PIN', repr(pin(compressed)))
assignment('CARRIER_PIN', repr(pin(carrier_raw)))
assignment('EXPECTED_CONTRACT_PIN', repr(generated[CONTRACT]['candidate']))
replace('hepta.f24-source-authoring.data-carrier.v1', 'hepta.f25-source-authoring.data-carrier.v1')
replace('hepta.f24-nominal-source-authoring.payload.v1', 'hepta.f25-policy-history-source-authoring.payload.v1')
replace('assert payload["before_files"] == 8599 and payload["before_bytes"] == 563683947',
        'assert payload["before_files"] == 8600 and payload["before_bytes"] == 563788399')
replace('assert len(rows) == 8 and {r["path"] for r in rows} == OVERLAY_PATHS',
        'assert len(rows) == 2 and {r["path"] for r in rows} == OVERLAY_PATHS')
replace('assert [r["path"] for r in rows if r["before"] is None] == [NEW_TEST]',
        'assert all(r["before"] is not None for r in rows)')
replace('    assert set(payload["contract_changed_leaves"]) == NATIVE_LEAVES\n    return raw, payload\n',
        '    assert set(payload["contract_changed_leaves"]) == NATIVE_LEAVES\n'
        '    plan = payload["expected_plan_comparison_only"]\n'
        '    assert plan["path"] == PLAN and plan["write_to_source_permitted"] is False\n'
        '    assert plan["encoding"] == "base64" and pin(comparison_bytes(plan)) == plan["candidate"]\n'
        '    assert {CONTRACT, PLAN}.isdisjoint(OVERLAY_PATHS)\n'
        '    return raw, payload\n')
fragment = (BASE / 'base_materialization_fragment.py').read_text()
replace('\ndef main():\n', '\n' + fragment + '\n\ndef main():\n')
replace('hepta.nominal-publication.actual-native-source-authoring.v1', 'hepta.policy-history.actual-native-source-authoring.v1')
replace('"original_author_git_blob": "4e81d8601efec121a6f4b861a58f5768cb357a69"}',
        '"original_author_git_blob": "4e81d8601efec121a6f4b861a58f5768cb357a69",\n'
        '              "direct_reference_author_git_blob": "b1136b88d2966884d48cbfb4ff4a121671ba01da"}')
replace('        assert reference_before == {"head": HEAD, "tree": TREE, "status": ""}\n',
        '        assert reference_before == {"head": REFERENCE_HEAD, "tree": REFERENCE_TREE, "status": ""}\n'
        '        report["f24_base_materialization"] = materialize_f24_objects(payload, output, env, reference_git)\n'
        '        assert reference_git("rev-parse", "HEAD").decode().strip() == REFERENCE_HEAD\n'
        '        assert reference_git("rev-parse", "HEAD^{tree}").decode().strip() == REFERENCE_TREE\n'
        '        assert reference_git("status", "--porcelain", "--untracked-files=all") == b""\n')
replace('assert len(before) == 8599 and sum(r["bytes"] for r in before) == 563683947',
        'assert len(before) == 8600 and sum(r["bytes"] for r in before) == 563788399\n'
        '        assert complete_tree(before) == TREE')
replace('assert CONTRACT in native_paths and set(native_paths) & OVERLAY_PATHS == NATIVE_LEAVES',
        'assert {CONTRACT, PLAN} <= set(native_paths) and not set(native_paths) & OVERLAY_PATHS')
replace('        comparison = payload["expected_contract_comparison_only"]\n',
        '        comparison = payload["expected_contract_comparison_only"]\n'
        '        plan_comparison = payload["expected_plan_comparison_only"]\n'
        '        old_plan_raw = physical(source / PLAN)[0]\n'
        '        assert pin(old_plan_raw) == plan_comparison["before"]\n')
replace('module("nominal-source-controls", "unittest", ["tests.test_hia_core_publication_policy", "-v"])',
        'module("policy-history-source-controls", "unittest", ["tests.test_hia_cold_construction_front", "-v"])')
replace('        report["original_contract_preserved_until_native_prepare"] = True\n',
        '        report["original_contract_preserved_until_native_prepare"] = True\n'
        '        assert physical(source / PLAN)[0] == old_plan_raw\n'
        '        report["original_plan_preserved_until_native_prepare"] = True\n')
replace('assert prepared["changed_sources"] == [CONTRACT]',
        'assert prepared["changed_sources"] == [CONTRACT, PLAN]\n'
        '        actual_plan_raw = physical(source / PLAN)[0]\n'
        '        assert actual_plan_raw == comparison_bytes(plan_comparison)\n'
        '        report["actual_generated_plan"] = pin(actual_plan_raw)')
replace('assert untracked == set(EXTRAS) | {NEW_TEST}, untracked', 'assert untracked == set(EXTRAS), untracked')
replace('all_entries = entries + [{"path": NEW_TEST, "mode": "100644", "git_blob": None}]', 'all_entries = entries')
replace('        expected[CONTRACT] = comparison\n',
        '        expected[CONTRACT] = comparison\n        expected[PLAN] = plan_comparison\n')
replace('assert newraw == expected[row["path"]]["content"].encode("utf-8")',
        'assert newraw == comparison_bytes(expected[row["path"]])')
replace('        assert {r["path"] for r in changed} == ALLOWED\n',
        '        assert {r["path"] for r in changed} == ALLOWED\n'
        '        assert complete_tree(after) == payload["after_tree"]\n'
        '        after_by_name = {row["path"]: row for row in after}\n'
        '        for name in payload["preserved_f24_nominal_paths"]:\n'
        '            assert after_by_name[name] == by_name[name]\n'
        '        report["f24_nominal_source_pins_preserved"] = {name: after_by_name[name] for name in payload["preserved_f24_nominal_paths"]}\n'
        '        report["actual_complete_source_tree"] = complete_tree(after)\n')
replace('assert set(git("diff", "--name-only").decode().splitlines()) == ALLOWED - {NEW_TEST}',
        'assert set(git("diff", "--name-only").decode().splitlines()) == ALLOWED')
replace('assert git("ls-files", "--others", "--exclude-standard").decode().splitlines() == [NEW_TEST]',
        'assert git("ls-files", "--others", "--exclude-standard").decode().splitlines() == []')
replace('hepta.nominal-publication.complete-authoring-before-after.v1', 'hepta.policy-history.complete-authoring-before-after.v1')
replace('hepta.f24-source-authoring.complete-evidence-inventory.v1', 'hepta.f25-source-authoring.complete-evidence-inventory.v1')
replace('NOMINAL_SOURCE_AUTHORING_STAGE', 'POLICY_SOURCE_AUTHORING_STAGE')
replace('NOMINAL_NATIVE_SOURCE_AUTHORING_PASS', 'POLICY_NATIVE_SOURCE_AUTHORING_PASS')
new = text.encode()
ast.parse(new)
restored = text
for edit in reversed(edits):
    assert restored.count(edit['after']) == edit['count'], edit['after'][:100]
    restored = restored.replace(edit['after'], edit['before'])
assert restored.encode() == old
old_ast, new_ast = ast.parse(old), ast.parse(new)
unchanged = []
for name in ('pin', 'save', 'physical', 'unique_object', 'reject_constant', 'data_json', 'write_exact', 'leaves'):
    a = next(node for node in old_ast.body if isinstance(node, ast.FunctionDef) and node.name == name)
    b = next(node for node in new_ast.body if isinstance(node, ast.FunctionDef) and node.name == name)
    assert ast.dump(a, include_attributes=False) == ast.dump(b, include_attributes=False)
    unchanged.append(name)

request = copy.deepcopy(original_request)
for key in ('parent_source_candidate', 'slot_source_fix'):
    request.pop(key)
request.update(schema='hepta.f25-policy-history-source-authoring.review-request.v1',
    execution_status='NOT_RUN', base_commit=HEAD, base_tree=TREE,
    before_files=8600, after_files=8600, before_bytes=manifest['before_bytes'], after_bytes=manifest['after_bytes'],
    candidate_author=pin(new), direct_reference_author=pin(old), overlay_count=2, generated_path_count=2,
    expected_changed_paths=sorted(row['path'] for row in source_packet['overlays'] + source_packet['generated']),
    payload_decoded=pin(payload_raw), payload_compressed=pin(compressed), payload_carrier=pin(carrier_raw),
    new_owned_root=REMOTE, new_worktree=REMOTE + '/source', evidence=REMOTE + '/source-authoring-v1/evidence',
    host_authoring_tmpdir=REMOTE + '/source-authoring-v1/evidence/host-tmp',
    projected_after_tree_comparison_only=manifest['expected_after_tree_comparison_only'],
    expected_contract_comparison_only={'path': CONTRACT, **generated[CONTRACT]['candidate']},
    expected_plan_comparison_only={'path': PLAN, **generated[PLAN]['candidate']},
    expected_plan_never_prewritten_to_source=True,
    actual_fixed_original_failure={'node':1102, 'operation':6, 'args':[94,3,0], 'native_gate_current_status':'FAILED_EXIT1'},
    all_original_root_bytes_and_current_F24_nominal_paths_preserved=True,
    command=['/usr/bin/python3', '-I', '-B', REMOTE + '/request/native_source_author.py', '--source', REMOTE + '/source',
             '--output', REMOTE + '/source-authoring-v1/evidence', '--payload-carrier', REMOTE + '/request/payload-carrier.json'],
    f24_base_materialization={'parent_commit': OLD, 'parent_tree': OLD_TREE,
        'method':'Exact F24 tree/commit-only pack plus nine full pinned source blobs from this round actual F24 authoring; new detached F24 worktree; no source/ref changes to F23 or the prior candidate.',
        'pack':pin(base_pack), 'source_blob_count':9, 'authored_source':AUTHORED},
    transport_files={'native_source_author.py':pin(new), 'payload-carrier.json':pin(carrier_raw)},
    idempotency_key='hia-f25-policy-history-source-authoring-a0c846c577cc-v1')
request['stages'][0] = {'label':'policy-history-source-controls', 'module':'unittest',
                        'args':['tests.test_hia_cold_construction_front','-v'], 'qualification_seconds':60,'cleanup_seconds':3}
request['retention'] = [value.replace('complete nine changed files','complete four changed files') for value in request['retention']]
request['retention'].append('complete original F24 source receipts, all nine exact blob import streams, complete pack and canonical commit bytes')
request['native_root_failure_qualifications_inherited'] = False
request_raw = wire(request)
audit = {'schema':'hepta.f25-source-authoring.full-inverse-source-review.v1', 'original':pin(old), 'candidate':pin(new),
         'complete_inverse_exact':True, 'edits':edits, 'unchanged_original_functions':unchanged,
         'payload':pin(payload_raw), 'carrier':pin(carrier_raw), 'request':pin(request_raw),
         'native_execution':False, 'source_template_code_executed':False}
TARGET.mkdir(mode=0o700, exist_ok=False)
files = {'native_source_author.py':new, 'payload.json':payload_raw, 'payload-carrier.json':carrier_raw,
         'REQUEST.json':request_raw, 'source-audit.json':wire(audit),
         'author-forward.diff':''.join(difflib.unified_diff(old.decode().splitlines(True), text.splitlines(True), fromfile='original-b113/native_source_author.py', tofile='candidate/native_source_author.py')).encode(),
         'author-inverse.diff':''.join(difflib.unified_diff(text.splitlines(True), old.decode().splitlines(True), fromfile='candidate/native_source_author.py', tofile='original-b113/native_source_author.py')).encode()}
for name, raw in files.items():
    with (TARGET / name).open('xb') as stream:
        stream.write(raw)
print(json.dumps({name:pin(raw) for name,raw in files.items()},indent=2))
