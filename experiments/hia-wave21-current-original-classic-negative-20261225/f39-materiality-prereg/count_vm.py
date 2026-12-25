"""Developer-only semantic dynamic count on exact existing compiler fixtures.
No modification to original verifier/VM or native compiler; generated output is never executed.
"""
import argparse,collections,hashlib,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
def h(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,x):
 with p.open('x') as f:json.dump(x,f,sort_keys=True,indent=2);f.write('\n')
ORDER=('names-minimum','names-median','scalar-casts-minimum','scalar-casts-median')
SOURCE_SHA='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35'
VM_SOURCE_SHA='cca465ef3cad591fe1a41d0f51e7671b5b9417593e032273c0b2cbc87e9c94db'
def inner(a):
 sys.path.insert(0,str(a.root))
 from hepta.hia_agent_assembly import assemble_program
 from hepta import hia_program_runtime as vm
 assert h(Path(vm.__file__).read_bytes())==VM_SOURCE_SHA
 source=(a.root/'examples/hia_bootstrap/selfhost.hepta').read_bytes();assert h(source)==SOURCE_SHA
 custody=read(HERE/'input-custody.json');row=next(x for x in custody['fixtures'] if x['name']==a.fixture);d=HERE/'inputs'/a.fixture
 for name,p in row['pins'].items():
  b=(d/name).read_bytes();assert len(b)==p['bytes'] and h(b)==p['sha256']
 receipt=read(d/'receipt.json');request=read(d/'request.json');src=(d/'input.bin').read_bytes();expected=(d/'output.bin').read_bytes()
 assert receipt['source_sha256']==h(src) and receipt['output_sha256']==h(expected)
 initial=bytes([0xa5])*request['capacity'];assert h(initial)==request['output_initial_sha256']
 w_size=request['workspace_size'];assert w_size==request['capacity']==1048576
 program=assemble_program(source)  # unchanged full public static verifier.
 roots=[vm._Owner(-1,bytearray(src)),vm._Owner(-2,bytearray(initial)),vm._Owner(-3,bytearray([request['workspace_fill']])*w_size)]
 class Counted(vm._Machine):
  def __init__(self,*args,**kwargs):
   super().__init__(*args,**kwargs);self.calls=collections.Counter();self.f39_offsets=collections.Counter();self.f39_complete_word=0
  def invoke(self,fn,arguments,depth=0):
   name=fn['name'];self.calls[name]+=1
   if name=='f39':
    assert len(arguments)==2 and type(arguments[1]) is int and vm._underlying(arguments[0]) is roots[2]
    at=arguments[1];self.f39_offsets[at]+=1
    if at<=w_size and 8<=w_size-at:self.f39_complete_word+=1
   return super().invoke(fn,arguments,depth)
 # Same original admitted public VM max step ceiling, heap/call controls
 # as existing standalone VM tests. No native execution/timing measurement.
 machine=Counted(program,10_000_000,16*1024**2,None,256)
 status='returned';err=None;values=None
 try:values=machine.invoke(machine.functions['f0'],[vm._View(roots[0],False),vm._View(roots[1],True),vm._View(roots[2],True)])
 except (vm.HIAProgramTrap,vm.HIAProgramBudgetExceeded) as e:
  status='bounded_vm_refusal';err={'class':type(e).__name__,'code':e.code,'message':str(e)}
 out=bytes(roots[1].data);work=bytes(roots[2].data);unchanged=bytes(roots[0].data)==src
 (a.out/'actual-output.bin').write_bytes(out);(a.out/'actual-workspace.bin').write_bytes(work)
 header={k:int.from_bytes(work[int(k):int(k)+8],'little') for k in receipt['workspace_header']}
 exact=status=='returned' and values==[receipt['core_u32']] and out==expected and unchanged and header==receipt['workspace_header']
 report={'status':'COMPLETE_EXACT_SEMANTIC_DYNAMIC_COUNT' if exact else 'REFUSED_OR_MISMATCH_NO_DYNAMIC_MATERIALITY_CREDIT','fixture':a.fixture,'original_source_sha256':SOURCE_SHA,
  'source_canonical_sha256':h(program.canonical_bytes),'actual_native_receipt_sha256':row['original_native_receipt_sha256'],'actual_native_existing_output_sha256':h(expected),
  'vm_status':status,'vm_refusal':err,'vm_values':values,'vm_steps':machine.steps,'vm_resources':machine.resources(),'vm_source_unchanged':unchanged,
  'vm_output_sha256':h(out),'vm_full_output_exact_native':out==expected,'vm_workspace_sha256':h(work),'vm_header_exact_native':header==receipt['workspace_header'],'vm_header':header,
  'semantic_dynamic_calls':dict(machine.calls),'semantic_dynamic_total_calls':sum(machine.calls.values()),'semantic_dynamic_f39_calls':machine.calls['f39'],'semantic_dynamic_f39_complete_word_calls':machine.f39_complete_word,
  'semantic_dynamic_f39_offset_counts':dict(sorted(machine.f39_offsets.items())),'native_call_count_or_timing_claim':False,'generated_output_executed':False,'original_source_or_vm_modified':False}
 write(a.out/'result.json',report);print(report['status'],a.fixture,machine.steps,machine.calls['f39'],sum(machine.calls.values()),flush=True)
def outer(a):
 sys.path.insert(0,str(a.root));from tools.hia_selfhost_process_owner import run_owned
 a.out.mkdir()
 command=[sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),'--root',str(a.root),'--fixture',a.fixture,'--out',str(a.out),'--inside']
 r=run_owned(command,cwd=str(a.out),env={'PATH':'/usr/bin:/bin','HOME':str(a.out),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'},stdout_path=a.out/'stdout.raw',stderr_path=a.out/'stderr.raw',receipt_path=a.out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
 assert r['returncode']==0 and r['cleanup']['complete'] and r['cleanup']['observed_echild']
 write(a.out/'terminal.json',{'owner_sha256':h((a.out/'owner.json').read_bytes()),'result_sha256':h((a.out/'result.json').read_bytes()),'owner_exit0_echild':True,'dynamic_count_is_semantic_vm_only':True})
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--fixture',choices=ORDER,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--inside',action='store_true');a=p.parse_args();a.root=a.root.resolve();a.out=a.out.resolve();inner(a) if a.inside else outer(a)
