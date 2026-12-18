"""Run the original 19 inputs, 76 calls and 180+3 deadline on the ASCII profile."""
from __future__ import annotations
import argparse,hashlib,json,os,resource,subprocess
from pathlib import Path
from tools import observe_hia_front_bulk_strings_work as predecessor
from tools import observe_hia_current_front_inline_work as original
from tools.build_hia_front_ascii_scalar_native import admit
ROOT=Path(__file__).resolve().parents[1]

def derive(raw):
    before,proof=predecessor.derive(raw);text=before
    edits=(('tools/observe_hia_front_bulk_strings_work.py','tools/observe_hia_front_ascii_scalar_work.py'),
           ('tools/qualify_hia_front_bulk_strings_native.py','tools/build_hia_front_ascii_scalar_native.py'),
           ('hepta.hia.canonical-word-copy-work-observation.v1','hepta.hia.ascii-scalar-work-observation.v1'))
    for old,new in edits:
        assert text.count(old)==1;text=text.replace(old,new,1)
    restored=text
    for old,new in reversed(edits):
        assert restored.count(new)==1;restored=restored.replace(new,old,1)
    assert restored==before
    proof=dict(proof,explicit_ascii_boundary_inverse=True,
               derived_function_sha256=hashlib.sha256(text.encode()).hexdigest())
    return text,proof

def observe(source,construction,output,expected_head):
    source=Path(source).resolve(strict=True)
    def git(*args):return subprocess.check_output(['git','--no-replace-objects','-C',str(source),*args]).decode().strip()
    assert source==ROOT and git('rev-parse','HEAD')==expected_head
    assert git('status','--porcelain=v1','--untracked-files=all')==''
    raw=(ROOT/predecessor.RETAINED).read_bytes();derived,proof=derive(raw)
    namespace=dict(vars(original));namespace.update(ROOT=ROOT,admit=admit,HEAD=expected_head,
        TREE=git('rev-parse','HEAD^{tree}'),__file__=str(Path(__file__)))
    exec(compile(derived,str(Path(__file__)),'exec'),namespace)
    result=namespace['observe'](source,Path(construction),Path(output))
    assert (ROOT/predecessor.RETAINED).read_bytes()==raw
    (Path(output)/'SOURCE_INVERSE.json').write_text(json.dumps(proof,sort_keys=True,indent=2)+'\n')
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True)
    p.add_argument('--construction',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--expected-head',required=True);a=p.parse_args()
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});resource.setrlimit(resource.RLIMIT_AS,(1<<30,1<<30))
    r=observe(a.source,a.construction,a.output,a.expected_head)
    print(json.dumps({k:r[k] for k in ('passed','cases','native_calls','elapsed_ns','pre_entry_elapsed_ns','totals',
                                    'echild','whole_cold_qualified','whole_delivery_qualified')},sort_keys=True),flush=True)
