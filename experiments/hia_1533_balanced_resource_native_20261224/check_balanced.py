"""Independent exact source interval proof for pure resource variants.

Proves only this descriptor query semantics by checking canonical Core shape.
No generic verifier, compiler or machine proof. Every branch partitions the
induced unsigned input interval; each leaf validates exact descriptor words.
"""
from pathlib import Path
from hashlib import sha256
import json,sys,time
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_program_runtime import execute_program
PIN='985e18331e9cbf836fdda4872fc88c7f1dca25077be874b1b85d51509b16e4c8'
class Refusal(RuntimeError):pass
def require(v,msg):
 if not v:raise Refusal(msg)
def sha(x):return sha256(x).hexdigest()

def shape(src,raw):
 require(sha(raw)==PIN and len(raw)==8559,'exact original descriptor bytes')
 words=[int.from_bytes(raw[i:i+8].ljust(8,b'\0'),'little') for i in range(0,len(raw),8)]
 core=assemble_program(src);d=core.as_dict();fn={x['name']:x for x in d['functions']};exports=['source_plan_byte_length','source_plan_word_count','source_plan_word']
 require(d['schema']=='hepta.hia.program.v8' and d['exports']==exports and len(fn)==len(d['functions']) and all(x['effects']==[] and x['returns']==['u64'] for x in fn.values()),'same exact pure scalar ABI')
 require(assemble_program(render_assembly(core)).canonical_bytes==core.canonical_bytes,'canonical source roundtrip')
 def literal(op,value):
  require(op['op']=='const' and op['args']==[] and op['attrs']=={'value':value} and len(op['out'])==1 and op['out'][0]['type']=='u64','exact literal');return op['out'][0]['name']
 def op(x,name,args,t,attrs={}):
  require(x['op']==name and x['args']==args and x['attrs']==attrs and len(x['out'])==1 and x['out'][0]['type']==t,'exact typed operation');return x['out'][0]['name']
 def returned(b,v):require(b['term']=={'op':'ret','values':[v]},'exact return')
 for n,v in zip(exports[:2],[len(raw),len(words)]):
  f=fn[n];require(f['params']==[] and len(f['blocks'])==1,'exact length function');b=f['blocks'][0];require(b['id']==f['entry'] and b['params']==[] and len(b['ops'])==1,'exact length block');returned(b,literal(b['ops'][0],v))
 checked_groups=set();leaf_ranges=[];path_comparisons=[];path_ops=[]
 top=fn[exports[2]];require(len(top['params'])==1 and top['params'][0]['type']=='u64','one input')
 tb={b['id']:b for b in top['blocks']};entry=tb[top['entry']];seen={entry['id']};require(entry['params']==top['params'] and len(entry['ops'])==2,'exact range guard')
 ix=entry['params'][0]['name'];n=literal(entry['ops'][0],len(words));valid=op(entry['ops'][1],'compare.lt',[ix,n],'bool');t=entry['term']
 require(t['op']=='branch' and t['cond']==valid and t['then']['args']==[ix] and not t['else']['args'],'exact out-of-range routing')
 inv=tb[t['else']['target']];seen.add(inv['id']);require(not inv['params'] and len(inv['ops'])==1,'out-of-range branch');returned(inv,literal(inv['ops'][0],0))
 def branch(b,ix,lo,hi):
  z=b['ops'];require(len(z)==2 and z[0]['op']=='const','binary split');mid=z[0]['attrs']['value'];require(type(mid)is int and lo<mid<hi,'strict partition pivot');p=literal(z[0],mid);pred=op(z[1],'compare.lt',[ix,p],'bool');term=b['term'];require(term['op']=='branch' and term['cond']==pred and term['then']['args']==term['else']['args']==[ix],'exact branch transport');return mid,term['then']['target'],term['else']['target']
 def group(n,lo,hi,comps,ops):
  require(n in fn and n not in checked_groups and n not in exports,'independent private group');checked_groups.add(n);f=fn[n];require(len(f['params'])==1 and f['params'][0]['type']=='u64','group u64 signature');blocks={b['id']:b for b in f['blocks']};visited=set();require(blocks[f['entry']]['params']==f['params'],'group entry params')
  def visit(name,a,b,c,o):
   require(name not in visited and 0<=a<b<=len(words),'partition no overlap');visited.add(name);x=blocks[name];require(len(x['params'])==1 and x['params'][0]['type']=='u64','group block one argument');index=x['params'][0]['name']
   if x['term']['op']=='branch':
    mid,left,right=branch(x,index,a,b);visit(left,a,mid,c+1,o+2);visit(right,mid,b,c+1,o+2);return
   z=x['ops'];require(len(z)==1+4*(b-a),'leaf exact operation count');acc=literal(z[0],0)
   for j in range(a,b):
    off=1+4*(j-a);k=literal(z[off],j);w=literal(z[off+1],words[j]);p=op(z[off+2],'compare.eq',[index,k],'bool');acc=op(z[off+3],'select',[p,w,acc],'u64')
   returned(x,acc);leaf_ranges.append((a,b));path_comparisons.append(c+b-a);path_ops.append(o+len(z))
  visit(f['entry'],lo,hi,comps,ops);require(visited==set(blocks),'group complete blocks')
 def traverse(name,lo,hi,c,o):
  require(name not in seen and 0<=lo<hi<=len(words),'top partition');seen.add(name);b=tb[name];require(len(b['params'])==1 and b['params'][0]['type']=='u64','top block input');ix=b['params'][0]['name']
  if b['term']['op']=='branch':
   mid,left,right=branch(b,ix,lo,hi);traverse(left,lo,mid,c+1,o+2);traverse(right,mid,hi,c+1,o+2);return
  z=b['ops'];require(len(z)==1 and z[0]['op']=='call','exact group call');g=z[0]['attrs']['function'];ret=op(z[0],'call',[ix],'u64',{'function':g});returned(b,ret);group(g,lo,hi,c,o+1)
 traverse(t['then']['target'],0,len(words),1,2)
 require(seen==set(tb) and checked_groups|set(exports)==set(fn) and leaf_ranges[0][0]==0 and leaf_ranges[-1][1]==len(words) and all(a[1]==b[0] for a,b in zip(leaf_ranges,leaf_ranges[1:])),'complete partition of every valid unsigned input')
 fs=len(fn);bs=sum(len(f['blocks']) for f in fn.values());os=sum(len(b['ops']) for f in fn.values() for b in f['blocks']);max_b=max(len(x['blocks']) for x in fn.values());max_o=max(sum(len(b['ops']) for b in x['blocks']) for x in fn.values());require(fs<=128 and bs<=1536 and os<=8192 and max_b<=256,'advertised native capacity')
 return core,words,{'source_sha256':sha(src),'canonical_sha256':core.sha256,'source_bytes':len(src),'functions':fs,'blocks':bs,'ops':os,'max_function_blocks':max_b,'max_function_ops':max_o,'leaf_ranges':leaf_ranges,'max_leaf_words':max(b-a for a,b in leaf_ranges),'valid_domain':[0,len(words)-1],'invalid_u64_domain':[str(len(words)),str((1<<64)-1)],'all_valid_words_literal_exact':True,'all_u64_invalid_return_zero':True,'max_source_comparisons_per_valid_query':max(path_comparisons),'max_source_operations_per_valid_query':max(path_ops),'source_effects_empty':True,'actual_native_compilation':False}

def main():
 raw=Path(sys.argv[1]).read_bytes();out=Path(sys.argv[2]);reports={}
 for p in [Path(sys.argv[3]),*sorted(Path(sys.argv[4]).glob('*.hepta'))]:
  src=p.read_bytes();core,words,report=shape(src,raw)
  # The incumbent has separately actual1077 native calls and all-u64 model.
  # Every alternate gets all actual VM valid/boundary/length cases.
  cases=range(len(words)) if 'balanced-leaf' in p.name else (0,1,127,128,1023,1024,1069)
  start=time.monotonic_ns();require(execute_program(core,'source_plan_byte_length',[])['result']==len(raw) and execute_program(core,'source_plan_word_count',[])['result']==len(words),'actual VM lengths')
  for idx in cases:require(execute_program(core,'source_plan_word',[idx])['result']==words[idx],('VM word',idx))
  for idx in (1070,1071,1<<32,1<<63,(1<<64)-1):require(execute_program(core,'source_plan_word',[idx])['result']==0,'actual VM invalid')
  report['actual_vm_calls']=len(cases)+7;report['actual_vm_elapsed_ns']=time.monotonic_ns()-start;reports[p.name]=report
  print(json.dumps({k:v for k,v in report.items() if k!='leaf_ranges'},sort_keys=True),flush=True)
 # Adversarial valid source changes that retain parser legality but fail shape.
 src=Path(sys.argv[4],'balanced-leaf4.hepta').read_bytes();controls=[]
 for name,bad in [('wrong_word',src.replace(b'{"value":8386092979359582843}',b'{"value":8386092979359582842}',1)),('outside_range_result',src.replace(b'zero:u64 = const() {"value":0}',b'zero:u64 = const() {"value":1}',1)),('bad_partition',src.replace(b'{"value":512}',b'{"value":513}',1))]:
  require(bad!=src,'negative mutation changed source')
  try:shape(bad,raw)
  except Refusal as e:controls.append({'case':name,'rejected':True,'diagnostic':str(e)})
  else:raise Refusal(('negative source unexpectedly accepted',name))
 final={'schema':'hepta.audit.balanced-pure-scalar-resource-source.v1','descriptor_sha256':sha(raw),'scope':'exact finite source interval semantics and capacity; no native compilation, machine proof, actual performance or installed route claim','source_variants':reports,'source_negative_controls':controls,'production_activated':False}
 out.write_text(json.dumps(final,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':main()
