"""Independent actual observation of pre-round quotient/root digits and remainders."""
import argparse,ctypes,gzip,hashlib,json,math,random,shutil,struct,sys
from pathlib import Path
from raw import construct,sha,require
from numeric import CORE,TREE,git
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--base',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();core=a.hepta.resolve();out=a.output.resolve();require(not out.exists() and not out.is_relative_to(core) and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)),'fresh disk floor');require(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'clean exact stock');sys.path.insert(0,str(core));out.mkdir(mode=0o700)
 from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_native import emit_program_machine,compile_program_machine
 from hepta.hia_program_runtime import execute_program
 from tools.check_hia_agent_schema_sources import _require_source_scope
 _require_source_scope();raw,prior=construct(a.base.read_bytes());require(raw==(HERE/'binary32_full.hepta').read_bytes(),'exact raw module');lines=raw.decode().splitlines();names=[]
 for op,fields,fn in [('div',('q','rem','adjust'),'quotient32_digits'),('sqrt',('q','rem','exp'),'sqrt32_digits')]:
  for field in fields:
   name='inspect_'+op+'_'+field;names.append(name);lines.extend([f'fn {name}(a:u64,b:u64) -> (u64) effects(trap) entry(start)','block start(a:u64,b:u64)',f'  q:u64,rem:u64,{fields[-1]}:u64 = call(a,b) {{"function":"{fn}"}}',f'ret({field})'.join(['  ','']),'end'])
 lines[1]='exports('+','.join(names)+')';generated=('\n'.join(lines)+'\n').encode();checked=assemble_program(generated);old={f['name']:f for f in prior.as_dict()['functions']};now={f['name']:f for f in checked.as_dict()['functions']};require(len(old)==23 and all(now.get(k)==v for k,v in old.items()) and set(now)-set(old)==set(names),'exact prior full arithmetic functions');im=emit_program_machine(checked);obj=out/'digits.o';so=out/'digits.so';log=[];r=compile_program_machine(im,program=checked,output=obj,kind='object',linker='/missing/no-linker',command_log=log,timeout_seconds=20);require(not log and r['claims']['direct_machine_code'] and not r['claims']['assembler_used'],'stock direct object');compile_program_machine(im,program=checked,output=so,kind='shared',linker='ld',command_log=[],timeout_seconds=20);dll=ctypes.CDLL(str(so));funcs={}
 for n in names:
  f=getattr(dll,n);f.argtypes=[ctypes.c_uint64]*2;f.restype=ctypes.c_uint64;funcs[n]=f
 rng=random.Random(0x44494749543332);edge=[1<<23,(1<<23)+1,(1<<23)+2,(1<<24)-3,(1<<24)-2,(1<<24)-1];div=[(a,b) for a in edge for b in edge]+[(rng.randrange(1<<23,1<<24),rng.randrange(1<<23,1<<24)) for _ in range(4096)];sqrt=[(m,e) for m in edge for e in range(10,287)]+[(rng.randrange(1<<23,1<<24),rng.randrange(10,287)) for _ in range(4096)];reports={}
 for op,fields,inputs in [('div',('q','rem','adjust'),div),('sqrt',('q','rem','exp'),sqrt)]:
  trace=hashlib.sha256();vm=0
  for i,(x,y) in enumerate(inputs):
   if op=='div':
    adjust=int(x<y);n=(x<<adjust)<<26;v,r=divmod(n,y);want=(v,r,adjust);require(1<<26<=v<1<<27 and r<y and v*y+r==n,'exact integer quotient relation')
   else:
    rad=x<<(29+((y&1)^1));v=math.isqrt(rad);r=rad-v*v;want=(v,r,(y-1)//2+48);require(1<<26<=v<1<<27 and 0<=r<2*v+1,'exact integer sqrt relation')
   got=tuple(funcs['inspect_'+op+'_'+k](x,y) for k in fields);require(got==want,'actual direct exact digit/remainder '+op);trace.update(struct.pack('<5Q',x,y,*want))
   if i<8 or i%997==0:
    rr=[execute_program(checked,'inspect_'+op+'_'+k,[x,y]) for k in fields];require(all(v['status']=='returned' for v in rr) and tuple(v['result'] for v in rr)==want,'actual VM digit/remainder');vm+=3
  reports[op]={'rows':len(inputs),'actual_native_field_calls':len(inputs)*3,'actual_VM_field_calls':vm,'trace_sha256':trace.hexdigest()}
 _require_source_scope();require(not git(core,'status','--short'),'stock unchanged');report={'status':'ACTUAL_BINARY32_INTEGER_DIGIT_AND_REMAINDER_OBSERVATION_PASS','core':CORE,'tree':TREE,'raw_source_sha256':sha(raw),'raw_core_sha256':sha(prior.canonical_bytes),'source_sha256':sha(generated),'verified_core_sha256':sha(checked.canonical_bytes),'x64_object_sha256':sha(obj.read_bytes()),'x64_shared_sha256':sha(so.read_bytes()),'reports':reports,'scope':'Independent six single-field private observation wrappers, normalized inputs only. No ordinary admission or all-input proof.'};data=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode();(out/'PUBLIC_REPORT.json.gz').write_bytes(gzip.compress(data,mtime=0));print('PASS',reports,sha(data),flush=True)
if __name__=='__main__':main()
