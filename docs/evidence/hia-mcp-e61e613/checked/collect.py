"""Collect only the allowlisted, redacted summaries produced by the checked trials."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path


def collect(root, kind):
    prefix, suffix = kind.split('-')
    cases = ('depth4','ranges','word') if prefix == 'n3' else ('depth4','ranges','repeated','word')
    result = {}
    for case in cases:
        stage = prefix+'-'+case
        path = root/stage/(suffix+'-summary.json')
        raw = path.read_bytes()
        if any(part in raw for part in (b'/home/',b'/Users/',b'/tmp/',b'ssh_target',b'job_id',
                                        b'request_key',b'operation_id')):
            raise ValueError('unexpected private value')
        item = json.loads(raw)
        if item['case'] != case or item['production'] is not False:
            raise ValueError('wrong trial')
        result[stage] = item
    target = root/(kind+'.json')
    raw = json.dumps(result,sort_keys=True,indent=2).encode()+b'\n'
    with target.open('xb') as stream:
        stream.write(raw)
    print(sha256(raw).hexdigest(),target.name)


if __name__ == '__main__':
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('kinds',nargs='+',choices=['l3-controller','r3-controller','l3-worker','r3-worker','n3-negative'])
    a = p.parse_args()
    for kind in a.kinds:
        collect(a.root,kind)
