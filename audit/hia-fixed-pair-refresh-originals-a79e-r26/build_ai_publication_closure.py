import base64
import datetime
import hashlib
import json
from pathlib import Path

ROOT = Path('/tmp/hia-root-recovered-a79e-r23')
inp = json.loads((ROOT / 'ai-publication-closure-complete-input.json').read_text())

def oid(kind, data):
    return hashlib.sha1(kind.encode() + b' ' + str(len(data)).encode() + b'\0' + data).hexdigest()

def pin(kind, data):
    return {'type': kind, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'git_oid': oid(kind, data)}

commits = []
for c in inp['commits']:
    lines = ['tree ' + c['tree']['sha']] + ['parent ' + p['sha'] for p in c['parents']]
    for key in ('author', 'committer'):
        a = c[key]
        timestamp = int(datetime.datetime.fromisoformat(a['date'].replace('Z', '+00:00')).timestamp())
        lines.append(f"{key} {a['name']} <{a['email']}> {timestamp} -0500")
    raw = ('\n'.join(lines) + '\n\n' + c['message']).encode()
    assert oid('commit', raw) == c['sha']
    commits.append({**pin('commit', raw), 'utf8': raw.decode(), 'api_readback': c})

trees = []
for t in inp['trees']:
    assert not t['truncated']
    entries = sorted(t['tree'], key=lambda e: (e['path'] + ('/' if e['type'] == 'tree' else '')).encode())
    raw = b''.join((('40000' if e['type'] == 'tree' else e['mode']) + ' ' + e['path']).encode() + b'\0' + bytes.fromhex(e['sha']) for e in entries)
    assert oid('tree', raw) == t['sha']
    trees.append({**pin('tree', raw), 'base64': base64.b64encode(raw).decode(), 'api_readback': t})

bysha = {t['sha']: t for t in inp['trees']}
subtrees = []
for c in inp['commits']:
    root = bysha[c['tree']['sha']]
    ci = bysha[next(e['sha'] for e in root['tree'] if e['path'] == 'ci')]
    sub = bysha[next(e['sha'] for e in ci['tree'] if e['path'] == 'hia_current_installation_public')]
    subtrees.append(sub)

sources = {}
for ch in inp['candidate']['changes']:
    for side in ('before', 'after'):
        v = ch[side]
        raw = v['utf8'].encode()
        assert len(raw) == v['bytes'] and hashlib.sha256(raw).hexdigest() == v['sha256'] and oid('blob', raw) == v['git_blob']
        sources[v['git_blob']] = raw
raw = inp['ssh_plan_utf8'].encode()
assert oid('blob', raw) == 'c2a097e1bea5d22cd53a606887bc3d68fef175ab'
sources[oid('blob', raw)] = raw

deltas = []
blobs = {}
for i in range(2):
    before, after = subtrees[i:i + 2]
    old = {e['path']: e for e in before['tree']}
    assert set(old) == {e['path'] for e in after['tree']}
    changed = []
    for entry in after['tree']:
        if old[entry['path']] == entry:
            continue
        if old[entry['path']]['sha'] == entry['sha'] and old[entry['path']]['mode'] == entry['mode']:
            continue
        raw = sources[entry['sha']]
        assert oid('blob', raw) == entry['sha']
        changed.append({'path': 'ci/hia_current_installation_public/' + entry['path'], 'before': old[entry['path']]['sha'], 'after': entry['sha'], 'mode': entry['mode']})
        blobs[entry['sha']] = {**pin('blob', raw), 'utf8': raw.decode()}
    assert len(changed) == (4 if i == 0 else 6)
    oldroot, newroot = [bysha[c['tree']['sha']] for c in inp['commits'][i:i + 2]]
    assert [{k: e[k] for k in ('path', 'mode', 'type', 'sha')} for e in oldroot['tree'] if e['path'] != 'ci'] == [{k: e[k] for k in ('path', 'mode', 'type', 'sha')} for e in newroot['tree'] if e['path'] != 'ci']
    deltas.append({'parent': inp['commits'][i]['sha'], 'child': inp['commits'][i + 1]['sha'], 'changed_blobs': changed, 'all_other_subtree_entries_unchanged': True, 'all_other_root_entries_unchanged': True})

out = {
    'schema': 'hepta.audit.ai395-carrier-publication-object-closure.v1',
    'status': 'PASS_RAW_GIT_OBJECT_RECONSTRUCTION_AND_EXACT_TREE_DELTAS',
    'repository': 'TrillionniumFoundation/Hepta',
    'branch': 'audit/hia-current-installed-native-ssh-core05-ai395-a79e-r1',
    'head': 'fa31c11e353d9ad5b56293c5fadaefab8316581f',
    'base': '6068c51dc5ad2a1556480129aecc93af7c4642e5',
    'commits': commits, 'trees': trees, 'blobs': list(blobs.values()), 'deltas': deltas,
    'root_source_review': inp['source_review'],
    'scope': {'ordinary_carrier_materialization': True, 'product_execution_or_installation_qualified': False, 'fixed_product_tuple_unchanged': True, 'new_security_policy_mutations': False},
    'immutability': 'Existing objects, original failure records and native version strings are unchanged. This packet adds the exact two carrier commits, their changed tree closure and all ten changed blob objects to the existing 6068 source view.'
}
data = (json.dumps(out, ensure_ascii=False, indent=2) + '\n').encode()
(ROOT / 'ai-fa31-publication-closure.json').write_bytes(data)
review = {'status': out['status'], **pin('blob', data), 'commits': len(commits), 'trees': len(trees), 'changed_blobs': len(blobs), 'deltas': [len(x['changed_blobs']) for x in deltas], 'head': out['head']}
(ROOT / 'ai-fa31-publication-closure-review.json').write_text(json.dumps(review, indent=2) + '\n')
print(json.dumps(review))
