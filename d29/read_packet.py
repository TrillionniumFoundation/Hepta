#!/usr/bin/env python3
"""Restore all original bytes from freshly fetched Git carrier files, data only."""
import base64
import gzip
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import sys
import tarfile
import time
import zipfile


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def load(raw):
    def pairs(rows):
        value = {}
        for k, v in rows:
            if k in value:
                raise ValueError('duplicate key')
            value[k] = v
        return value
    return json.loads(raw, object_pairs_hook=pairs)


def safe_name(name):
    if PurePosixPath(name).is_absolute() or any(p in ('', '.', '..') for p in name.split('/')):
        raise ValueError('invalid path')
    return name


def main(packet, output):
    started = time.monotonic_ns()
    index_raw = (packet / 'INDEX.json').read_bytes()
    index = load(index_raw)
    if index['schema'] != 'hepta.d29.lossless-original-artifact-packet.v1':
        raise ValueError('schema')
    output.mkdir(parents=True, exist_ok=False)
    payloads = {}
    carrier_pins = []
    for label, spec in index['payloads'].items():
        path = output / safe_name(spec['path'])
        end = 0
        with path.open('xb') as target:
            for row in spec['carriers']:
                raw = (packet / 'fresh-git' / safe_name(row['path'])).read_bytes()
                if pin(raw) != row['carrier']:
                    raise ValueError('whole carrier identity')
                value = load(raw)
                if (value['schema'], value['payload'], value['offset'], row['offset']) != ('hepta.original-artifact.lossless-carrier.v1', label, end, end):
                    raise ValueError('exact contiguous carrier sequence')
                decoded = base64.b64decode(value['data_base64'], validate=True)
                if pin(decoded) != value['decoded'] or value['decoded'] != row['decoded'] or len(decoded) > index['chunk_limit']:
                    raise ValueError('whole decoded carrier identity')
                target.write(decoded)
                end += len(decoded)
                carrier_pins.append({'path': row['path'], 'pin': pin(raw)})
        if pin(path.read_bytes()) != spec['original']:
            raise ValueError('whole reconstructed payload')
        payloads[label] = path
    metadata_raw = gzip.decompress(payloads['metadata'].read_bytes())
    if pin(metadata_raw) != index['metadata_decoded_pin']:
        raise ValueError('whole decoded metadata')
    metadata = load(metadata_raw)
    if set(metadata['files']) != set(index['metadata_files']):
        raise ValueError('metadata full path domain')
    retained = output / 'metadata'
    for name, row in metadata['files'].items():
        raw = base64.b64decode(row['data_base64'], validate=True)
        if pin(raw) != row['pin'] or row['pin'] != index['metadata_files'][name]:
            raise ValueError('whole metadata file')
        path = retained / safe_name(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(raw)
    review = load((retained / 'independent/report.json').read_bytes())
    original_members = {}
    small = {}
    for label in ('delivery', 'evidence'):
        inventory = review['zip_inventories'][label]
        expected = {r['path']: r for r in inventory['members']}
        with zipfile.ZipFile(payloads[label]) as z:
            if len(z.infolist()) != len(expected) or len(set(z.namelist())) != len(expected):
                raise ValueError('whole original ZIP namespace')
            total = 0
            rows = []
            for info in z.infolist():
                name = safe_name(info.filename)
                raw = z.read(info)
                row = expected[name]
                if pin(raw) != {k: row[k] for k in ('bytes', 'sha256', 'git_blob')} or info.CRC != row['crc32']:
                    raise ValueError('complete original member mismatch')
                total += len(raw)
                rows.append({'path': name, **pin(raw)})
                if label == 'delivery':
                    small[name] = raw
            if total != inventory['decoded_bytes']:
                raise ValueError('full ZIP decoded total')
            original_members[label] = {'count': len(rows), 'bytes': total, 'complete_member_pins': rows}
    manifest = load(small['delivery-manifest.json'])
    products = []
    with tarfile.open(fileobj=io.BytesIO(small['delivery.tar']), mode='r:') as t:
        members = t.getmembers()
        if len(members) != len(manifest['files']) or len(set(x.name for x in members)) != 13:
            raise ValueError('exact 13 tar files')
        for member in members:
            safe_name(member.name)
            row = manifest['files'][member.name]
            if not member.isfile() or member.mode != row['mode']:
                raise ValueError('regular tar file/mode')
            raw = t.extractfile(member).read()
            if pin(raw) != {k: row[k] for k in ('bytes', 'sha256', 'git_blob')}:
                raise ValueError('whole tar product bytes')
            products.append({'path': member.name, **pin(raw), 'tar_mode': member.mode, 'git_mode': row['git_mode']})
    report = {'schema': 'hepta.d29.fresh-git-full-custody-readback.v1', 'result': 'PASS_LOSSLESS_CUSTODY',
              'index': pin(index_raw), 'reader': pin(Path(__file__).read_bytes()),
              'complete_transport': True, 'carriers': carrier_pins,
              'payloads': {k: pin(v.read_bytes()) for k, v in payloads.items()},
              'metadata_files': index['metadata_files'], 'all_1020_original_members': original_members,
              'all_13_original_tar_products': products,
              'independent_semantic_report': pin((retained / 'independent/report.json').read_bytes()),
              'source_delivery_result': review['result'], 'qualification_upgraded': False,
              'native_executed': False, 'elapsed_ns': time.monotonic_ns() - started}
    (output / 'readback.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
    print(json.dumps({'result': report['result'], 'elapsed_ns': report['elapsed_ns'],
                      'report': pin((output / 'readback.json').read_bytes()),
                      'carriers': len(carrier_pins), 'metadata_files': len(index['metadata_files'])}))


if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]))
