"""Build both sides of an Agent-proposed rewrite with one admitted compiler."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

parser = argparse.ArgumentParser(description=__doc__)
for key in ('root', 'manifest', 'output'):
    parser.add_argument('--' + key, type=Path, required=True)
parser.add_argument('--pin', required=True)
args = parser.parse_args()
root = args.root.resolve(strict=True)
sys.path.insert(0, str(root))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_api import build_optimized_core_selfhost

def sha(data):
    return hashlib.sha256(data).hexdigest()

def source(split):
    ops = ('a:u8 = const 17\n  b:u8 = int.add.wrap(t,a)\n  c:u8 = const 29\n  y:u8 = int.add.wrap(b,c)'
           if split else 'c:u8 = const 46\n  y:u8 = int.add.wrap(t,c)')
    return f"""hia-asm.v2 hepta.hia.program.v8 offsets
fn adjust(x:u8) -> (u8) effects() entry(start)
block start(*)
  mask:u8 = const 90
  t:u8 = bit.xor(x,mask)
  {ops}
  ret(y)
end
"""

def git(*argv):
    return subprocess.check_output(['git', '-C', root, *argv], text=True).strip()

if git('status', '--porcelain'):
    raise ValueError('clean source required')
args.output.mkdir(mode=0o700)
base = assemble_program(source(True))
summary = {'head': git('rev-parse', 'HEAD'), 'manifest_sha256': args.pin, 'images': {}}
for name, split in [('original', True), ('candidate', False)]:
    path = args.output / (name + '.so')
    proposed = assemble_program(source(split))
    receipt = build_optimized_core_selfhost(
        base, proposed, path, kind='shared', manifest=args.manifest, manifest_sha256=args.pin)
    raw = json.dumps(receipt, sort_keys=True, indent=2).encode() + b'\n'
    (args.output / (name + '.receipt.json')).write_bytes(raw)
    native = receipt['native']
    proof = native['validation']
    if (proof['status'] != 'smt_validated' or not proof['complete']
            or receipt['verification']['status'] != 'verified'
            or sha(path.read_bytes()) != receipt['binding']['artifact_sha256']):
        raise ValueError('unqualified artifact')
    summary['images'][name] = {'receipt_sha256': sha(raw), 'source': source(split),
        'binding': receipt['binding'], 'bytes': path.stat().st_size,
        'code_ranges': {k: proof['image_binding'][k] for k in ('internal_body_range', 'public_wrapper_range')},
        'obligations': [{k: row[k] for k in ('name','result','expected','query_sha256')}
                        for row in proof['obligations']]}
if git('status', '--porcelain') or summary['head'] != git('rev-parse', 'HEAD'):
    raise ValueError('source changed')
(args.output / 'proof.json').write_text(json.dumps(summary, sort_keys=True, indent=2) + '\n')
