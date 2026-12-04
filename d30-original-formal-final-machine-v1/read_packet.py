"""Read every fresh Git carrier and every capsule member without executing it."""
from pathlib import Path
from hashlib import sha256, sha1
import base64
import gzip
import io
import json
import tarfile
import sys
import time
import zipfile

def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def need(value, message):
    if not value:
        raise ValueError(message)

def main(base):
    start = time.monotonic_ns()
    index = json.loads((base / 'INDEX.json').read_bytes())
    rows = json.loads((base / 'CARRIERS.json').read_bytes())
    need(rows == index['carriers'], 'exact full carrier inventory')
    parts = []
    offset = 0
    for n, row in enumerate(rows):
        need(row['index'] == n and row['offset'] == offset, 'contiguous exact carrier sequence')
        raw = (base / 'fresh-git' / row['path']).read_bytes()
        need(pin(raw) == row['encoded'], 'fresh whole encoded identity')
        receipt = json.loads((base / 'fresh-git-receipts' / ('%03d.json' % n)).read_bytes())
        need(receipt == {**row, 'full_fresh_equal': True}, 'whole fresh receipt')
        decoded = base64.b64decode(raw.strip(), validate=True)
        need(pin(decoded) == row['raw'], 'decoded exact carrier bytes')
        offset += len(decoded)
        need(offset == row['end_offset'], 'decoded carrier end')
        parts.append(decoded)
    full = b''.join(parts)
    need(pin(full) == index['container'], 'complete reconstructed container')
    expected = {r['path']: r for r in index['members']}
    need(len(expected) == len(index['members']), 'unique declared capsule members')
    seen = {}
    nested = {}
    with tarfile.open(fileobj=io.BytesIO(full), mode='r:gz') as archive:
        for member in archive:
            name = member.name
            need(member.isfile() and not name.startswith('/') and '..' not in Path(name).parts and
                 name in expected and name not in seen, 'exact regular capsule member')
            raw = archive.extractfile(member).read()
            actual = pin(raw)
            need(member.size == len(raw) and all(actual[k] == expected[name][k] for k in actual),
                 'whole decoded capsule member ' + name)
            seen[name] = actual
            if name.endswith('.zip'):
                rows_zip = []
                with zipfile.ZipFile(io.BytesIO(raw)) as original:
                    need(len(set(original.namelist())) == len(original.namelist()), 'unique original ZIP member names')
                    for z in original.infolist():
                        body = original.read(z)
                        rows_zip.append({'path': z.filename, 'crc32': format(z.CRC, '08x'),
                                         'full_crc_verified': True, **pin(body)})
                nested[name] = {'container': actual, 'members': rows_zip,
                                'decoded_bytes': sum(r['bytes'] for r in rows_zip)}
    need(set(seen) == set(expected), 'all capsule members read')
    result = {'schema': 'hepta.full-fresh-git-capsule-readback.v1',
              'status': 'PASS_COMPLETE_CARRIERS_AND_ALL_DECLARED_MEMBERS',
              'scope': index['scope'], 'container': pin(full), 'carrier_count': len(rows),
              'members': seen, 'member_count': len(seen), 'nested_complete_original_zips': nested,
              'decoded_bytes': sum(v['bytes'] for v in seen.values()), 'artifact_code_executed': False,
              'elapsed_ns': str(time.monotonic_ns() - start)}
    output = base / 'full-fresh-readback.json'
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'status': result['status'], 'members': len(seen), 'carriers': len(rows),
                      'report': pin(output.read_bytes()), 'elapsed_ns': result['elapsed_ns']}))

if __name__ == '__main__':
    main(Path(sys.argv[1]))
