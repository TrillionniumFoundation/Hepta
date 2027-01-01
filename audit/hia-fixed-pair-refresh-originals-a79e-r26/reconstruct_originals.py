"""Recover retained original bytes to a new directory without executing them."""
import argparse
import base64
import hashlib
import json
import lzma
from pathlib import Path

def check(raw, pin):
    assert len(raw) == pin['bytes'], 'byte count differs'
    assert hashlib.sha256(raw).hexdigest() == pin['sha256'], 'SHA-256 differs'
    assert hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == pin['git_blob'], 'Git blob differs'

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('new_output_directory', type=Path)
args = parser.parse_args()
root = Path(__file__).resolve().parent
manifest = json.loads((root / 'MANIFEST.json').read_bytes())
args.new_output_directory.mkdir(mode=0o700, parents=False, exist_ok=False)
for archive in manifest['original_archives']:
    pieces = []
    offset = 0
    for index, item in enumerate(archive['parts']):
        path = Path(item['path'])
        assert not path.is_absolute() and '..' not in path.parts
        encoded = (root / path).read_bytes()
        check(encoded, item)
        row = json.loads(encoded)
        assert row['index'] == index and row['offset'] == offset and row['encoding'] == 'base64'
        raw = base64.b64decode(row['data'], validate=True)
        check(raw, row)
        offset += len(raw)
        assert row['next_offset'] == offset
        pieces.append(raw)
    compressed = b''.join(pieces)
    check(compressed, archive['xz'])
    original = lzma.decompress(compressed)
    check(original, archive['original'])
    name = archive['source_name']
    assert Path(name).name == name
    with (args.new_output_directory / name).open('xb') as target:
        target.write(original)
    print(name, len(original), archive['original']['sha256'])
