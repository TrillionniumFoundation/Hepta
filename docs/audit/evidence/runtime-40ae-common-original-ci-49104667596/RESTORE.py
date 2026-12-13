"""Restore the verified selected-original ZIP; never extract or execute it."""
from pathlib import Path
import hashlib
import json
import sys


def main():
    if len(sys.argv) != 2:
        raise SystemExit('usage: RESTORE.py NEW_OUTPUT_ZIP')
    root = Path(__file__).resolve().parent
    manifest = json.loads((root / 'PARTS.json').read_text(encoding='utf-8'))
    chunks = []
    offset = 0
    for row in manifest['parts']:
        name = row['name']
        if Path(name).name != name or row['offset'] != offset:
            raise SystemExit('part path or offset differs')
        raw = (root / name).read_bytes()
        if len(raw) != row['bytes'] or hashlib.sha256(raw).hexdigest() != row['sha256']:
            raise SystemExit('part identity differs: ' + name)
        chunks.append(raw)
        offset += len(raw)
    raw = b''.join(chunks)
    expected = manifest['archive']
    if len(raw) != expected['bytes'] or hashlib.sha256(raw).hexdigest() != expected['sha256']:
        raise SystemExit('complete archive identity differs')
    with Path(sys.argv[1]).open('xb') as output:
        output.write(raw)
    print(str(len(raw)) + ' bytes; sha256=' + expected['sha256'])


if __name__ == '__main__':
    main()
