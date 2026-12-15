import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PREFIX = 'docs/audit/evidence/native-da664-construct-export-actions-38b4/archive-parts/'
data = json.loads((ROOT / 'INPUT.json').read_bytes())
plan = data['plan']
assert plan['parts'] == data['published'] and len(plan['parts']) == 19
assert sum(row['bytes'] for row in plan['parts']) == plan['bytes'] == 115882789
manifest = {
    'schema': 'hia.complete-original-artifact-parts.v1',
    'source_head': 'da664843dc2673e731a3d3cc0086ca8d3741c4e8',
    'source_tree': 'a89eff8b570e903c8b35718e50ba819e3678314e',
    'original_run_id': 49538392332,
    'original_job_id': 152520728057,
    'original_artifact_id': 16882430687,
    'original_archive': {key: plan[key] for key in ('bytes', 'sha256', 'git_blob')},
    'original_member_manifest': {
        'commit': '3d622ebde1c584112a0b0f6da2861a544514acf2',
        'path': 'docs/audit/evidence/native-da664-construct-export-actions-38b4/readback/RAW_MEMBER_MANIFEST.json',
        'git_blob': 'da72194e18c35d10bb57dd78c36e819d5af4b758',
        'bytes': 761550,
        'members': 2036,
        'uncompressed_bytes': 465199024,
    },
    'part_bytes': 6291456,
    'parts': [dict(row, path=PREFIX + row['name']) for row in plan['parts']],
    'scope': 'Only existing original ZIP bytes; no reconstruction or native execution.',
    'native_executed': False,
    'product_or_qualification_changed': False,
}
raw = (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode()
(ROOT / 'MANIFEST.json').write_bytes(raw)

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def merkle(entries):
    root = {}
    for row in entries:
        node = root
        parts = row['path'].split('/')
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        assert parts[-1] not in node
        node[parts[-1]] = (row['mode'], row['sha'])
    def encode(node):
        chunks = []
        for name, value in sorted(node.items(), key=lambda x: (x[0] + ('/' if isinstance(x[1], dict) else '')).encode()):
            mode, sha = ('40000', encode(value)) if isinstance(value, dict) else value
            chunks.append(mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(sha))
        body = b''.join(chunks)
        return hashlib.sha1(b'tree ' + str(len(body)).encode() + b'\0' + body).hexdigest()
    return encode(root)

files = []
for name in ('MANIFEST.json', 'prepare_parts.py', 'read_public_parts.py'):
    content = (ROOT / name).read_bytes()
    files.append({'path': PREFIX + name, 'content': content.decode(), **pin(content)})
entries = [{'path': r['path'], 'mode': '100644', 'type': 'blob', 'sha': r['git_blob']} for r in manifest['parts']]
entries += [{'path': r['path'], 'mode': '100644', 'type': 'blob', 'sha': r['git_blob']} for r in files]
existing = data['existing']
assert len(existing) == 64 and merkle(existing) == '07480ef731a9e52fb0778fa33b25f52934354256'
result = {'files': files, 'entries': entries, 'expected_tree': merkle(existing + entries), 'file_count': len(existing + entries)}
(ROOT / 'PREPARED.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
print(json.dumps(result))
