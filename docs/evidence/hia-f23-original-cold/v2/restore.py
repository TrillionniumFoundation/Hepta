"""Restore this evidence bundle into a new directory; never execute its contents."""
from pathlib import Path
import argparse
import base64
import gzip
import hashlib
import io
import json
import tarfile

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('new_output', type=Path)
args = parser.parse_args()
base = Path(__file__).resolve().parent
index = json.loads((base / 'INDEX.json').read_bytes())
blocks = []
offset = 0
for row in index['parts']:
    raw = (base / row['path']).read_bytes()
    assert pin(raw) == {key: row[key] for key in pin(raw)}
    block = base64.b64decode(raw.strip(), validate=True)
    assert pin(block) == row['decoded'] and row['offset'] == offset
    blocks.append(block)
    offset += len(block)
bundle = b''.join(blocks)
assert pin(bundle) == index['bundle']
expected = {row['path']: row for row in index['members']}
assert len(expected) == index['member_count']
with tarfile.open(fileobj=io.BytesIO(gzip.decompress(bundle)), mode='r:') as archive:
    entries = archive.getmembers()
    assert len(entries) == len(expected)
    assert {entry.name for entry in entries} == set(expected)
    verified = []
    for entry in entries:
        assert entry.isfile() and not Path(entry.name).is_absolute()
        assert '..' not in Path(entry.name).parts
        raw = archive.extractfile(entry).read()
        assert pin(raw) == {key: expected[entry.name][key] for key in pin(raw)}
        verified.append((entry.name, raw))
args.new_output.mkdir(mode=0o700)
for name, raw in verified:
    path = args.new_output / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)
print(json.dumps({'restored_members': len(verified),
                  'restored_bytes': sum(len(raw) for _, raw in verified),
                  'native_executed': False}, sort_keys=True))
