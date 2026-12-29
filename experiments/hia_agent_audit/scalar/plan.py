"""Second, explicit register allocation trial on the same two verified Core programs."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

parser = argparse.ArgumentParser(description=__doc__)
for key in ('root','manifest','input','output'):
    parser.add_argument('--' + key, type=Path, required=True)
parser.add_argument('--pin',required=True)
args = parser.parse_args()
root = args.root.resolve(strict=True)
sys.path.insert(0,str(root))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_optimization import require_verified
from hepta.hia_scalar_leaf_native_shared import build_verified_native_scalar_leaf
from hepta.hia_scalar_leaf import PLAN_SCHEMA, PROFILE

def digest(data):
    return sha256(data).hexdigest()

def need(value):
    if not value:
        raise ValueError('source, proof or image identity mismatch')

def git(*argv):
    return subprocess.check_output(['git', '-C', root, *argv], text=True).strip()

inputs = json.loads((args.input / 'proof.json').read_text())
need(git('rev-parse','HEAD') == inputs['head'] and not git('status','--porcelain'))
args.output.mkdir(mode=0o700)
summary = {'head':inputs['head'],'producer_manifest_sha256':args.pin,'images':{}}
for name in ('original','candidate'):
    source = inputs['images'][name]['source']
    program = assemble_program(source)
    base = assemble_program(inputs['images']['original']['source'])
    proof = require_verified(base, program)
    need(proof['candidate_sha256'] == program.sha256 == inputs['images'][name]['binding']['candidate_core_sha256'])
    registers = {'x':'r8', 'mask':'r9', 't':'rdx', 'c':'r8', 'y':'r9'}
    if name == 'original':
        registers.update(a='r8', b='r9', c='rdx', y='r8')
    plan = {'schema':PLAN_SCHEMA,'profile':PROFILE,'core_sha256':program.sha256,'value_registers':registers}
    path = args.output / (name+'.so')
    receipt = build_verified_native_scalar_leaf(program, path, machine_plan=plan,
        manifest=args.manifest, manifest_sha256=args.pin, query_directory=args.output / (name+'-proof'))
    validation = receipt['validation']
    need(validation['ok'] is True and validation['complete'] is True
         and validation['status']=='smt_validated' and receipt['core_sha256']==program.sha256
         and receipt['artifact_sha256']==digest(path.read_bytes())
         and validation['subject']['final_image_sha256']==receipt['artifact_sha256'])
    raw = json.dumps({'verification':proof,'native':receipt},sort_keys=True,indent=2).encode()+b'\n'
    (args.output / (name+'.receipt.json')).write_bytes(raw)
    summary['images'][name] = {'source':source, 'machine_plan':plan, 'receipt_sha256':digest(raw),
        'binding':{k:receipt[k] for k in ('core_sha256','machine_plan_sha256','machine_text_sha256',
            'machine_text_bytes','object_sha256','artifact_sha256','artifact_bytes')},
        'obligations':[{k:x[k] for k in ('name','result','expected','query_sha256')}
                       for x in validation['obligations']]}
need(git('rev-parse','HEAD') == inputs['head'] and not git('status','--porcelain'))
(args.output / 'proof.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
