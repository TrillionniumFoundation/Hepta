#!/usr/bin/env python3
"""Decode and verify checkpoint data; never execute or extract its contents."""
import argparse,base64,hashlib,json,pathlib
p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=pathlib.Path);a=p.parse_args()
root=pathlib.Path(__file__).resolve().parent
manifest=json.loads((root/'manifest.json').read_bytes())
a.output.mkdir(mode=0o700)
for archive in manifest['archives']:
    selected=sorted((r for r in manifest['parts'] if r['version']==archive['version']),key=lambda r:r['index'])
    assert [r['index'] for r in selected]==list(range(len(selected)))
    raw=bytearray()
    for row in selected:
        payload=(root/row['version']/('archive.xz.b64.part-'+str(row['index']).zfill(3))).read_bytes()
        assert len(payload)==row['payload_bytes'] and hashlib.sha256(payload).hexdigest()==row['payload_sha256']
        part=base64.b64decode(payload.removesuffix(bytes([10])),validate=True)
        assert len(part)==row['bytes'] and hashlib.sha256(part).hexdigest()==row['sha256']
        raw.extend(part)
    assert len(raw)==archive['bytes'] and hashlib.sha256(raw).hexdigest()==archive['sha256']
    target=a.output/(archive['version']+'.tar.xz')
    with target.open('xb') as out: out.write(raw)
    target.chmod(0o400)
    print(archive['version'],len(raw),archive['sha256'])
