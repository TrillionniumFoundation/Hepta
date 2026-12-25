"""Original-only finite semantic VM call-edge count, not native timing."""
import argparse,collections,hashlib,json,sys
from pathlib import Path
D=Path(__file__).resolve().parent;R=D.parent;W=R.parent.parent;S=W/'hia-wave21-native-ingress-layout-joint/source'
def h(b):return hashlib.sha256(b).hexdigest()
def j(p,v):p.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
def read(p):return json.loads(p.read_bytes())
def inner(out,fixture):
 sys.path.insert(0,str(S));from hepta.hia_agent_assembly import assemble_program;from hepta import hia_program_runtime as vm
 src=(S/'examples/hia_bootstrap/selfhost.hepta').read_bytes();assert h(src)=='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35'
 assert h(Path(vm.__file__).read_bytes())=='cca465ef3cad591fe1a41d0f51e7671b5b9417593e032273c0b2cbc87e9c94db'
 inp=R/'inputs'/fixture;prior=R/'actual'/fixture
 custody=next(x for x in read(R/'input-custody.json')['fixtures'] if x['name']==fixture)
 for name,p in custody['pins'].items():
  b=(inp/name).read_bytes();assert len(b)==p['bytes'] and h(b)==p['sha256']
 expected=read(prior/'result.json');assert expected['status']=='COMPLETE_EXACT_SEMANTIC_DYNAMIC_COUNT'
 receipt=read(inp/'receipt.json');q=read(inp/'request.json');source=(inp/'input.bin').read_bytes();initial=b'\xa5'*q['capacity'];assert h(initial)==q['output_initial_sha256']
 prog=assemble_program(src);roots=[vm._Owner(-1,bytearray(source)),vm._Owner(-2,bytearray(initial)),vm._Owner(-3,bytearray([q['workspace_fill']])*q['workspace_size'])]
 class Profile(vm._Machine):
  def __init__(self,*a):
   super().__init__(*a);self.edges=collections.Counter();self.callers=collections.Counter();self.calls=collections.Counter();self.sites={};self.offsets=collections.Counter();self.max_depth=0
   for f in self.functions.values():
    for b in f['blocks']:
     for index,ins in enumerate(b['ops']):
      if ins['op']=='call' and ins['attrs']['function']=='f37':
       self.sites[id(ins)]=(f['name'],b['id'],index)
  def operation(self,ins,env,depth):
   if id(ins) in self.sites:
    f,block,i=self.sites[id(ins)];self.edges[f'{f}/{block}/{i}']+=1;self.callers[f]+=1
    view=env[ins['args'][0]];at=env[ins['args'][1]];assert vm._underlying(view) is roots[2] and type(at) is int
    self.offsets[(at<=len(roots[2].data)) and 8<=len(roots[2].data)-at]+=1
   return super().operation(ins,env,depth)
  def invoke(self,fn,args,depth=0):
   self.calls[fn['name']]+=1;self.max_depth=max(self.max_depth,depth);return super().invoke(fn,args,depth)
 m=Profile(prog,10_000_000,16*1024**2,None,256)
 values=m.invoke(m.functions['f0'],[vm._View(roots[0],False),vm._View(roots[1],True),vm._View(roots[2],True)])
 actual=bytes(roots[1].data);work=bytes(roots[2].data);assert actual==(inp/'output.bin').read_bytes()==(prior/'actual-output.bin').read_bytes() and work==(prior/'actual-workspace.bin').read_bytes()
 assert values==expected['vm_values'] and m.steps==expected['vm_steps'] and dict(m.calls)==expected['semantic_dynamic_calls'] and bytes(roots[0].data)==source and sum(m.edges.values())==m.calls['f37']
 (out/'actual-output.bin').write_bytes(actual);(out/'actual-workspace.bin').write_bytes(work)
 result={'status':'PASS_EXACT_ORIGINAL_EDGE_COUNT','fixture':fixture,'source_sha256':h(src),'input_sha256':h(source),'full_output_sha256':h(actual),'full_workspace_sha256':h(work),'prior_semantic_result_sha256':h((prior/'result.json').read_bytes()),'prior_native_receipt_sha256':h((inp/'receipt.json').read_bytes()),'steps':m.steps,'values':values,'max_actual_call_depth_zero_based':m.max_depth,'f37_calls':m.calls['f37'],'f37_static_core_call_sites':len(m.sites),'caller_counts':dict(m.callers),'edge_counts':dict(m.edges),'complete_extent_count':m.offsets[True],'out_of_extent_count':m.offsets[False],'native_count_or_timing_claim':False}
 j(out/'result.json',result);print(result['status'],fixture,result['f37_calls'],m.steps)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--fixture',choices=('names-minimum','names-median','scalar-casts-minimum'),required=True);p.add_argument('--inside',action='store_true');a=p.parse_args();out=a.out.resolve()
 if a.inside:inner(out,a.fixture)
 else:
  out.mkdir();sys.path.insert(0,str(S));from tools.hia_selfhost_process_owner import run_owned
  r=run_owned([sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),'--out',str(out),'--fixture',a.fixture,'--inside'],cwd=str(out),env={'PATH':'/usr/bin:/bin','HOME':str(out),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'},stdout_path=out/'stdout.raw',stderr_path=out/'stderr.raw',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
  print(r['returncode'],r['cleanup'])
