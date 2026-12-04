#!/usr/bin/env python3
"""Lossless transport of the existing original ZIP; never execute it."""
import base64
import hashlib
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path('/workspace/scratch/a0c846c577cc/source8-retained-original-projection-v1')
CHUNK = 524288


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def encode(row):
    return (json.dumps(row, sort_keys=True, separators=(',', ':')) + '\n').encode()


def carrier(offset, raw):
    return encode({'schema': 'hepta.source8.original-zip-carrier.v1', 'offset': offset,
                   'decoded': pin(raw), 'data_base64': base64.b64encode(raw).decode()})


def index():
    raw = (ROOT / 'readback/evidence.zip').read_bytes()
    assert pin(raw)['sha256'] == '9c4dc3003db2f78a24a4893d6b03cb20d388f75984c94d3d53ab44aea05f207a'
    rows = []
    for i, offset in enumerate(range(0, len(raw), CHUNK)):
        decoded = raw[offset:offset + CHUNK]
        encoded = carrier(offset, decoded)
        rows.append({'path': f'actual/carriers/zip-{i:04d}.json', 'offset': offset,
                     'decoded': pin(decoded), 'carrier': pin(encoded)})
    result = {'schema': 'hepta.source8.original-zip-packet.v1', 'original': pin(raw), 'carriers': rows,
              'original_job': '1a242689ddc-e37d-afd9', 'host': 'pocket4',
              'qualification_scope': 'EXPLICIT_RETAINED_INPUT_PROJECTION_NOT_RAW_CURRENT',
              'raw_current_source_qualified': False, 'native_executed': False}
    (ROOT / 'readback/zip-index.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'index': pin((ROOT / 'readback/zip-index.json').read_bytes()), 'carriers': len(rows)}))


def emit(ordinal):
    i = json.loads((ROOT / 'readback/zip-index.json').read_bytes())
    row = i['carriers'][ordinal]
    with (ROOT / 'readback/evidence.zip').open('rb') as stream:
        stream.seek(row['offset']); decoded = stream.read(row['decoded']['bytes'])
    assert pin(decoded) == row['decoded']
    raw = carrier(row['offset'], decoded)
    assert pin(raw) == row['carrier']
    path = Path('/tmp/source8-retained-original-projection-custody-a0c846c577cc-v1') / row['path']
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        assert path.read_bytes() == raw
    else:
        with path.open('xb') as stream: stream.write(raw)
    sys.stdout.buffer.write(raw)


def restore(directory, output):
    i = json.loads((ROOT / 'readback/zip-index.json').read_bytes())
    end = 0
    with output.open('xb') as stream:
        for row in i['carriers']:
            raw = (directory / row['path']).read_bytes(); assert pin(raw) == row['carrier']
            value = json.loads(raw); assert value['schema'] == 'hepta.source8.original-zip-carrier.v1'
            assert value['offset'] == row['offset'] == end
            decoded = base64.b64decode(value['data_base64'], validate=True)
            assert pin(decoded) == value['decoded'] == row['decoded']
            stream.write(decoded); end += len(decoded)
    assert pin(output.read_bytes()) == i['original']
    expected = json.loads((ROOT / 'readback/independent-readback.json').read_bytes())['full_original_members']
    expected = {r['path']: r for r in expected}
    rows = []
    with zipfile.ZipFile(output) as z:
        assert len(z.infolist()) == len(set(z.namelist())) == len(expected) == 27
        for info in z.infolist():
            raw = z.read(info); row = expected[info.filename]
            assert pin(raw) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')} and info.CRC == row['crc32']
            rows.append({'path': info.filename, **pin(raw)})
    result = {'result': 'PASS_COMPLETE_ORIGINAL_ZIP_FROM_FULL_FRESH_GIT_CARRIERS', 'original': i['original'],
              'all_original_members': rows, 'carriers': i['carriers'], 'native_executed': False,
              'raw_current_source_qualified': False}
    p = ROOT / 'readback/complete-git-custody-readback.json';p.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'result': result['result'], 'report': pin(p.read_bytes())}))


if __name__ == '__main__':
    if sys.argv[1] == 'index': index()
    elif sys.argv[1] == 'emit': emit(int(sys.argv[2]))
    elif sys.argv[1] == 'restore': restore(Path(sys.argv[2]), Path(sys.argv[3]))
    else: raise ValueError('command')
