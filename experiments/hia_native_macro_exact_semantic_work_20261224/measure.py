"""Exact stock VM ticks on same native compiler query sequence; not CPU time."""
from pathlib import Path
import ctypes,hashlib,json,os,sys
CORE,D,P,S,R=map(Path,sys.argv[1:6]);sys.path.insert(0,str(CORE.resolve()))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_program_runtime import execute_program
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(folder,source,object_name,so,arities):
 p=assemble_program((folder/source).read_bytes());assert emit_program_machine(p).object_bytes==(folder/object_name).read_bytes();raw=(folder/so).read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;lib=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);f={n:getattr(lib,n) for n in arities}
 for n,arity in arities.items():f[n].argtypes=[ctypes.c_uint64]*arity;f[n].restype=ctypes.c_uint64
 verify_loaded_symbols(fd,f);return p,fd,lib,f,raw
stack=load(S,'stream_dag.hepta','planner.o','planner.so',{'back_step':5,'emit_part':6});reg=load(R,'stream_register.hepta','planner.o','planner.so',{'frontier':4,'initial':0,'step':5,'finish':4})
names=json.loads((P/'FIXTURE.json').read_bytes())['names'];sm={x['name']:x for x in json.loads((S/'actual.json').read_bytes())['actual_graphs']};rm={x['name']:x for x in json.loads((R/'actual.json').read_bytes())['actual_cases']}
trace=[];out=[];actual=0
def ask(which,name,args,rows):
 global actual
 p,fd,lib,f,raw=which
 got=f[name](*args);observed=execute_program(p,name,args);assert observed['status']=='returned' and observed['result']==got,(name,args,got,observed)
 steps=observed['steps'];rows.append([name,list(args),got,steps]);actual+=1;return got
for idx,name in enumerate(names):
 s,r=sm[name],rm[name];assert s['core_sha256']==r['core_sha256'];n=len(s['ops']);ret=s['result'];desc=[op|(a<<3)|(b<<9) for op,a,b in s['ops']]
 sr=[];rr=[];mask=1<<ret
 for i in range(n,0,-1):mask=ask(stack,'back_step',(n,ret,i,desc[i-1],mask),sr)
 a=bytearray()
 for i in range(n+2):
  row=0 if i in (0,n+1) else desc[i-1];size=ask(stack,'emit_part',(n,ret,i,row,mask,0),sr);assert size<=28
  a.extend(ask(stack,'emit_part',(n,ret,i,row,mask,q),sr) for q in range(1,size+1))
 assert a.hex()==s['variants']['pruned']['hex']
 after={};need=1<<ret
 for i in range(n,0,-1):after[i]=need;need=ask(reg,'frontier',(n,i,desc[i-1],need),rr)
 m=ask(reg,'initial',(),rr);b=bytearray()
 for i in range(1,n+1):
  ctrl=n|(i<<6);row=desc[i-1];size=ask(reg,'step',(ctrl,row,m,after[i],0),rr);nextm=ask(reg,'step',(ctrl,row,m,after[i],256),rr);assert size<=7
  b.extend(ask(reg,'step',(ctrl,row,m,after[i],q),rr) for q in range(1,size+1));m=nextm
 size=ask(reg,'finish',(n,ret,m,0),rr);assert size in (1,4)
 b.extend(ask(reg,'finish',(n,ret,m,q),rr) for q in range(1,size+1));assert b.hex()==r['machine_hex']
 out.append({'name':name,'core_sha256':s['core_sha256'],'stock_vm_steps':[sum(x[3] for x in sr),sum(x[3] for x in rr)],'actual_native_queries':[len(sr),len(rr)],'code_sha256':[sha(a),sha(b)],'trace_sha256':[sha(json.dumps(sr,separators=(',',':')).encode()),sha(json.dumps(rr,separators=(',',':')).encode())]});trace.append({'name':name,'stack':sr,'register':rr})
 if (idx+1)%6==0:print(idx+1,actual,out[-1]['stock_vm_steps'],flush=True)
for p,fd,lib,f,raw in (stack,reg):verify_loaded_symbols(fd,f);assert os.pread(fd,len(raw)+1,0)==raw
data={'schema':'hepta.audit.native-macro-semantic-work-measure.v1','actual_stock_vm_native_query_result_pairs':actual,'actual_total_stock_vm_ticks':sum(sum(x['stock_vm_steps']) for x in out),'cases':out,'scope':'semantic instruction ticks measured by unchanged stock hosted VM with the same verified pure HIA program and actual native compiler query results; not machine instruction count or CPU time.'}
(D/'WORK.json').write_text(json.dumps(data,sort_keys=True,indent=2)+'\n');(D/'TRACE.json').write_text(json.dumps(trace,separators=(',',':'))+'\n')
