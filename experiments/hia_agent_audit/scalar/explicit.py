"""Compare the same verified Core and register map with two explicit instruction plans."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

p = argparse.ArgumentParser(description=__doc__)
for key in ('root','v1','v2','output'):
    p.add_argument('--'+key, type=Path, required=True)
for key in ('pin1','pin2'):
    p.add_argument('--'+key, required=True)
args = p.parse_args()
root = args.root.resolve(strict=True)
sys.path.insert(0,str(root))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_api import build_optimized_core_leaf

def digest(data):
    return sha256(data).hexdigest()

def head():
    def cmd(*items):
        return subprocess.check_output(['git','-C',root,*items]).strip()
    if cmd('status','--porcelain'):
        raise ValueError('source must be clean')
    return cmd('rev-parse','HEAD').decode()

args.output.mkdir(mode=0o700)
inputs = Path(__file__).with_name('leaf-proof.json').read_bytes()
doc = json.loads(inputs)['images']
base, target = [assemble_program(doc[k]['source']) for k in ('original','candidate')]
summary = dict(head=head(), input_sha256=digest(inputs), images={})
for version, name, manifest, pin in [(1,'original',args.v1,args.pin1),(2,'candidate',args.v2,args.pin2)]:
    plan = dict(doc['candidate']['machine_plan'])
    if version == 2:
        plan.update(schema="hepta.hia.scalar-leaf-plan.v2",
            profile="hepta.hia.pure-u8-sysv-leaf.x86_64.v2",
            constant_forms={"mask":"embedded_only","c":"embedded_only"},
            operation_forms={"t":"rhs_simm8","y":"rhs_simm8"})
    path = args.output / (name+'.so')
    r = build_optimized_core_leaf(base, target, path, machine_plan=plan,
            manifest=manifest, manifest_sha256=pin)
    binding, native = r['binding'], r['native']
    if not (r['verification']['status']=='verified' and native['validation']['status']=='smt_validated'
            and native['validation']['complete'] is True and binding['candidate_core_sha256']==target.sha256
            and digest(path.read_bytes())==binding['artifact_sha256'] and head()==summary['head']):
        raise ValueError('artifact or proof mismatch')
    raw = json.dumps(r,sort_keys=True,indent=2).encode()+b'\n'
    (args.output/(name+'.receipt.json')).write_bytes(raw)
    summary['images'][name] = dict(binding=binding,receipt_sha256=digest(raw),machine_plan=plan,
        size=native['machine_text_bytes'],file_bytes=path.stat().st_size,
        obligations=[{key:x[key] for key in ('name','expected','result','query_sha256')}
                     for x in native['validation']['obligations']])
(args.output/'proof.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
