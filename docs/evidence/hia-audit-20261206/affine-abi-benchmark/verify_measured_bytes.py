"""Independently check the retained measured HIA objects and final ELF bytes."""
from hashlib import sha256
from pathlib import Path
import builtins
import json
import sys
import time

ROOT=Path(__file__).resolve().parent
SOURCE=Path('/tmp/hia-mcp-discovery-cec2f540')
sys.dont_write_bytecode=True
sys.path.insert(0,str(SOURCE))
original_import=builtins.__import__
def guarded_import(name,*args,**kwargs):
    if name in ('hepta.hia_program_native','hia_program_native','hepta.hia_machine_x64','hia_machine_x64','hepta.hia_machine_elf','hia_machine_elf'):
        raise AssertionError('producer import is forbidden in this independent readback')
    return original_import(name,*args,**kwargs)
builtins.__import__=guarded_import
from hepta.hia_safe_core import validate_safe_core_artifact

records=[]
for row in json.loads((ROOT/'OBSERVED.json').read_text())['variants']:
    label=row['label']
    if not label.startswith('hia_'):
        continue
    source=ROOT/(label+'.core.json')
    obj=ROOT/(label+'.o')
    final=ROOT/(label+'.so')
    document=json.loads(source.read_bytes())
    object_bytes,final_bytes=obj.read_bytes(),final.read_bytes()
    assert sha256(final_bytes).hexdigest()==row['artifact_sha256']
    output=ROOT/(label+'.independent-proof.json')
    assert not output.exists()
    started=time.monotonic_ns()
    observation={'label':label,'object_sha256':sha256(object_bytes).hexdigest(),
                 'final_sha256':sha256(final_bytes).hexdigest(),'producer_import_guard_active':True}
    try:
        report=validate_safe_core_artifact(document,object_bytes,final_bytes,timeout_ms=15000,
                                           query_directory=ROOT/(label+'.smt'),profile_version=1)
        observation['report']=report
    except Exception as exc:
        observation['exception']={'type':type(exc).__name__,'message':str(exc)}
    observation['elapsed_ns']=str(time.monotonic_ns()-started)
    output.write_text(json.dumps(observation,indent=2)+'\n')
    records.append({'label':label,'status':observation.get('report',{}).get('status'),
                    'ok':observation.get('report',{}).get('ok',False),'exception':observation.get('exception'),
                    'elapsed_ns':observation['elapsed_ns']})
summary={'schema':'hia-audit.measured-bytes-independent-proof.v1','scope':'the exact previously measured HIA object/final byte pairs; source and SMT assumptions remain explicit',
         'records':records,'measured_images_regenerated':False,
         'timing_report_modified':False,'producer_imported':any(name in sys.modules for name in ('hepta.hia_program_native','hepta.hia_machine_x64','hepta.hia_machine_elf'))}
(ROOT/'INDEPENDENT-PROOFS.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
