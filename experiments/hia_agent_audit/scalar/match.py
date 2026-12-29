"""Prepare a matched timing pair with the very same Core on both routes."""
import json
from hashlib import sha256
from pathlib import Path
import sys

ordinary, leaf, target = map(Path,sys.argv[1:])
def candidate(directory):
    proof = json.loads((directory/'proof.json').read_bytes())
    row = proof['images']['candidate']
    data = (directory/'candidate.so').read_bytes()
    if sha256(data).hexdigest() != row['binding']['artifact_sha256']:
        raise ValueError('retained image changed')
    return proof['head'],row,data

a,x,left = candidate(ordinary)
b,y,right = candidate(leaf)
if a != b or x['binding']['candidate_core_sha256'] != y['binding']['core_sha256'] or x['source'] != y['source']:
    raise ValueError('comparison requires the same Core and checkout')
target.mkdir(mode=0o700)
(target/'original.so').write_bytes(left)
(target/'candidate.so').write_bytes(right)
(target/'proof.json').write_text(json.dumps(dict(head=a,images=dict(original=x,candidate=y)),indent=2)+'\n')
