import base64
import datetime
import hashlib
import json
from pathlib import Path

ROOT = Path('/tmp/hia-root-recovered-a79e-r23')
j = json.loads((ROOT / 'mac-current-pair-git-objects-input.json').read_bytes())
parent_docs = json.loads((ROOT / 'core957-docs-tree.json').read_bytes())

def oid(kind, raw):
    return hashlib.sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()

def obj(kind, raw, **extra):
    return {'type': kind, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(), 'git_oid': oid(kind, raw), **extra}

def commit(c):
    lines = ['tree ' + c['tree']['sha']] + ['parent ' + p['sha'] for p in c['parents']]
    for key in ('author', 'committer'):
        p = c[key]
        t = int(datetime.datetime.fromisoformat(p['date'].replace('Z', '+00:00')).timestamp())
        lines.append(f"{key} {p['name']} <{p['email']}> {t} -0500")
    raw = ('\n'.join(lines) + '\n\n' + c['message']).encode()
    assert oid('commit', raw) == c['sha']
    return obj('commit', raw, utf8=raw.decode(), api_readback=c)

def tree(t):
    assert not t['truncated']
    entries = sorted(t['tree'], key=lambda x: (x['path'] + ('/' if x['type'] == 'tree' else '')).encode())
    raw = b''.join((('40000' if x['type'] == 'tree' else x['mode']) + ' ' + x['path']).encode() + b'\0' + bytes.fromhex(x['sha']) for x in entries)
    assert oid('tree', raw) == t['sha']
    return obj('tree', raw, base64=base64.b64encode(raw).decode(), api_readback=t)

old, new, docs = j['trees']
assert old['sha'] == j['core_parent']['tree']['sha'] and new['sha'] == j['core']['tree']['sha']
def entries_without(t, name):
    return [{k: x[k] for k in ('path', 'mode', 'type', 'sha')} for x in t['tree'] if x['path'] != name]
assert entries_without(old, 'docs') == entries_without(new, 'docs')
assert entries_without(parent_docs, 'HIA_SELFHOST_CORE_SUPPORT.json') == entries_without(docs, 'HIA_SELFHOST_CORE_SUPPORT.json')
raw = j['core_support_utf8'].encode()
support = obj('blob', raw, utf8=raw.decode(), path='docs/HIA_SELFHOST_CORE_SUPPORT.json')
assert support['git_oid'] == '7fa2451515b20014a2120c4a9b4089a6cc1eabc3'
assert next(x['sha'] for x in docs['tree'] if x['path'] == 'HIA_SELFHOST_CORE_SUPPORT.json') == support['git_oid']
assert len(j['compare']['files']) == 1 and j['compare']['files'][0]['sha'] == support['git_oid']
out = {
    'schema': 'hepta.audit.current-pair-normal-git-object-closure.v1',
    'status': 'PASS_EXACT_PUBLISHED_GIT_OBJECT_BYTES',
    'core': {'repository': 'TrillionniumFoundation/Hepta', 'head': j['core']['sha'], 'parent': j['core_parent']['sha'], 'tree': j['core']['tree']['sha'], 'changed_leaf': support['path'], 'changed_blobs': 1, 'objects': [commit(j['core']), tree(new), tree(docs), support], 'parent_commit': commit(j['core_parent']), 'parent_trees': [tree(old), tree(parent_docs)]},
    'runtime': {'repository': 'TrillionniumFoundation/hepta-runtime', 'head': j['runtime']['sha'], 'tree': j['runtime']['tree']['sha'], 'commit': commit(j['runtime'])},
    'all_other_core_root_and_docs_entries_unchanged': True,
    'scope': 'Only exact objects already published in Git. Normal private source preparation must still verify actual Git checkout, complete 7452 source files and tree, original shallow boundary, ownership and before/after native identities.',
    'new_source_preparation_or_native_execution_performed_by_this_packet': False,
    'prior_network_timeout_or_prior_C7_qualification_changed': False,
    'product_result_inherited': False
}
data = (json.dumps(out, ensure_ascii=False, indent=2) + '\n').encode()
(ROOT / 'mac-current-pair-git-objects.json').write_bytes(data)
print(json.dumps(obj('blob', data, core_objects=4, parent_objects=3, runtime_commit=1, support_bytes=len(raw))))
