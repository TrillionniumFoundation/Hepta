"""Actual independent metadata-only spill planner; native raw descriptors from #1858, no target bytes."""
from pathlib import Path
import ctypes,hashlib,json,sys,gzip,os,collections,shutil
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import build_program_machine
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
from oracle import ordinary_descriptor
H=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();MASK=(1<<64)-1
REGS=(7,6,8,9,10,11)
def req(x,msg):
 if not x:raise ValueError(msg)
def fields(m):return [(m>>(6*i))&63 for i in range(6)]
def mask(s):return sum(1<<v for v in s)
def pack(m):return sum(v<<(6*i) for i,v in enumerate(m))
def before_model(ops,ret):
 needed={ret};trace=[]
 for slot in range(len(ops),0,-1):
  after=mask(needed);o=slot+3;op,a,b,c,d=ops[slot-1]
  if o in needed:needed.remove(o);needed.update((a,b));needed.update((c,d) if op>=7 else ())
  trace.append((slot,after,mask(needed)))
 return trace
def state_model(m,homes,slot,oprow,after):
 before=set(v for v in range(slot+3) if (after>>v)&1);out=slot+3;op,a,b,c,d=oprow
 if (after>>out)&1:before.update((a,b));before.update((c,d) if op>=7 else ())
 req(before<=set(m)|homes,'independent all live slots present as persistent reg or defined home')
 if not ((after>>out)&1):return m.copy(),set(homes),0,0,0,[],None
 free=[i for i,v in enumerate(m) if v==63 or not ((after>>v)&1)]
 backed=[i for i,v in enumerate(m) if v in homes]
 dest=(free or backed or [0])[0];victim=m[dest];spill=victim!=63 and ((after>>victim)&1)!=0 and victim not in homes
 loads=[v for v in ((a,b) if op<=6 else (a,b,d,c)) if v not in m]
 req(set(loads)<=homes,'independent load only from prior actual defined immutable homes')
 sz=(8 if a not in m else 3)+(8 if b not in m else 0)+(4 if op==3 else 3) if op<=6 else (8 if a not in m else 0)+(8 if b not in m else 0)+3+(8 if d not in m else 3)+(8 if c not in m else 0)+4
 nm=m.copy();nm[dest]=out;nh=set(homes)
 if spill:nh.add(victim)
 req(all(v in nm or v in nh for v in range(slot+4) if (after>>v)&1),'independent result live cover')
 return nm,nh,1+dest+8*spill,len(loads)+spill,sz+8*spill+3,loads,victim if spill else None
def sealed(path,names):
 raw=path.read_bytes();fd,_=_sealed_executable(raw);req(os.pread(fd,len(raw)+1,0)==raw,'exact sealed planner bytes');lib=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);syms={n:getattr(lib,n) for n in names};identity=verify_loaded_symbols(fd,syms)
 return fd,lib,syms,identity,raw
def main():
 out=Path(sys.argv[1]);src=Path(sys.argv[2]);prior=Path(sys.argv[3]);stack=Path(sys.argv[4]);req(shutil.disk_usage(H).free>=int(3.5*1024**3)+16*1024**2,'disk floor');out.mkdir()
 sr=json.loads((src/'report.json').read_bytes());req(h(src/'report.json')=='6e6215bd9576684dcd7f3e91497c7d3092ba08e5e52855a1e1698ff2dfb9a509' and h(src/'controls.json')==sr['controls_sha256'],'exact #1858 actual raw source controls')
 pr=json.loads((prior/'report.json').read_bytes());req(h(prior/'report.json')=='5ef5900d469884af2c60b871ddc54a0135059f18ee8ef149004998bf4b36b19c','exact #1862 preserved old no-spill actual target')
 stk=json.loads((stack/'REPORT.json').read_bytes());req(h(stack/'REPORT.json')=='825f7650f6a8157c5b9a7e0487b610767c5f599eff1d2b2c134e48f89b2788a2' and h(stack/'sysv_wide_stack.hepta')=='d4fecad3a980ea3a5131dc3bc4a10f6c8205c2ece60bb97ef67e69b57d428573','exact #1853 native all-stack actual source and report')
 sources=json.loads((src/'controls.json').read_bytes())['sources'];req(len(sources)==57,'exact raw native source descriptor roster')
 core=assemble_program((H/'spill.hepta').read_bytes());req(core.sha256=='abb4b8f8f66adfc22524860101dd43f59ad90803acc1f3ce4681adc9b1e48927','exact authored spill HIA Core')
 a=build_program_machine(core,out/'planner.o',kind='object');b=build_program_machine(core,out/'planner.so',kind='shared',linker='/usr/bin/ld');req(a['object_sha256']==b['object_sha256']==h(out/'planner.o') and b['artifact_sha256']==h(out/'planner.so'),'actual direct native HIA compiled spill planner')
 fd,lib,syms,identity,raw=sealed(out/'planner.so',['row_word','frontier','frame_size','initial','begin','step','finish'])
 counts=collections.Counter()
 for name,n in [('row_word',7),('frontier',4),('frame_size',1),('initial',2),('begin',2),('step',6),('finish',5)]:syms[name].argtypes=[ctypes.c_uint64]*n;syms[name].restype=ctypes.c_uint64
 def ask(name,*args):counts[name]+=1;return syms[name](*args)
 oldstack={z['source']:z for z in stk['actual_cases']};oldref={z['source'] for z in pr['actual_pressure_refusals'] if z['budget']==9};data={};controls=[]
 for z in sources:
  name=z['name'];desc=z['native_descriptor'];head=desc['actual_header'];n=head&63;ret=head>>6;rows=desc['native_rows'];req(9<=n<=32 and ret<n+4 and len(rows)==n,'exact native raw row/header')
  # Native source-derived header/words only; the independent source Core is an oracle, not a serializer.
  rawsrc=(src/(name+'.hepta')).read_bytes();core=assemble_program(rawsrc);orows,ops,oret=ordinary_descriptor(core)
  req(core.sha256==z['core_sha256'] and sha(rawsrc)==z['source_sha256'] and orows==rows and oret==ret and len(ops)==n,'ordinary source independent exact native row28 agreement')
  aft={};live=1<<ret;trace=[]
  for slot in range(n,0,-1):
   aft[slot]=live;b=ask('frontier',n,slot,rows[slot-1],live);req(b!=MASK,'actual native full backward metadata');trace.append({'slot':slot,'row':rows[slot-1],'after':live,'before':b});live=b
  req(trace==z['actual_native_planner_backward'] and [(t['slot'],t['after'],t['before']) for t in trace]==before_model(ops,ret),'actual exact prior native frontier and independent liveness')
  frame=ask('frame_size',n);req(frame==((n+5)//2)*16 and 8*(n+4)<=frame<=288,'exact unchanged #1853 original frame')
  m=ask('initial',n,0);home=ask('initial',n,1);req(fields(m)==[0,1,2,3,63,63] and home==0,'actual no initialized stack homes before native prologue')
  start=ask('begin',n,0);req(start==13,'native fixed frame plus two caller register moves')
  steps=[];actual_loads=0;actual_stores=0;actual_size=start
  for slot in range(1,n+1):
   ctrl=n|(slot<<6);row=rows[slot-1];after=aft[slot];size=ask('step',ctrl,row,m,home,after,0);nm=ask('step',ctrl,row,m,home,after,256);nh=ask('step',ctrl,row,m,home,after,257);strategy=ask('step',ctrl,row,m,home,after,258);mem=ask('step',ctrl,row,m,home,after,259)
   pm=fields(m);ph={i for i in range(n+4) if (home>>i)&1};em,eh,es,ec,ez,loads,store=state_model(pm,ph,slot,ops[slot-1],after)
   req((nm,nh,strategy,mem,size)==(pack(em),mask(eh),es,ec,ez),'actual native exact independent deterministic spill metadata policy '+name)
   req(all(v*8+8<=frame for v in loads+([] if store is None else [store])),'actual fixed frame spill/reload offsets')
   steps.append({'slot':slot,'row':row,'after':after,'before_map':pm,'before_homes':home,'after_map':em,'after_homes':nh,'strategy':strategy,'length':size,'stack_accesses':mem,'loads':loads,'store':store})
   m,home=nm,nh;actual_loads+=len(loads);actual_stores+=store is not None;actual_size+=size
  tail=ask('finish',n,ret,m,home,0);tm=ask('finish',n,ret,m,home,259);req(tail==(11 if ret in fields(m) else 16) and tm==(ret not in fields(m)) and (not tm or (home>>ret)&1),'actual complete native metadata return from known home/volatile register')
  actual_size+=tail;actual_loads+=tm
  old=oldstack.get(name)
  if old:req(old['frame']==frame and [list(x) for x in ops]==old['rows'] and old['ret']==ret and old['actual_ordinary_core']==core.sha256,'exact same #1853 source and original frame')
  if name in oldref:req(actual_loads>0 and actual_stores>0,'actual original full9-refused graph now explicit native spill metadata, no execution yet')
  data[name]={'source_sha256':sha(rawsrc),'ordinary_core_sha256':core.sha256,'native_header':head,'native_rows':rows,'ordinary_ops':ops,'ordinary_return':ret,'actual_backward_trace':trace,'actual_native_metadata':steps,'frame':frame,'begin_length':start,'finish_length':tail,'finish_home_read':tm,'native_text_length':actual_size,'native_stack_loads':actual_loads,'native_stack_stores':actual_stores,'all_stack_prior_text_length':len(bytes.fromhex(old['actual_code_hex'])) if old else None,'all_stack_prior_accesses':old['actual_stack_accesses'] if old else None,'old_full9_refusal_preserved':name in oldref,'no_target_bytes_queried':True}
 # Malformed explicit profile transport controls (not actual admission authority).
 n=9;slot=1;m=pack([0,1,2,3,63,63]);home=0;row=7|(1<<10)|(2<<16)|(3<<22);after=1<<4
 bad=[('frame_size',(8,),0),('frame_size',(33,),0),('initial',(8,0),MASK),('initial',(9,2),MASK),('begin',(33,0),MASK),('step',(n|(slot<<6)|(1<<12),row,m,0,after,0),MASK),('step',(n|(slot<<6),0,m,0,after,0),MASK),('step',(n|(slot<<6),row|(1<<28),m,0,after,256),MASK),('step',(n|(slot<<6),row,m|(1<<36),0,after,0),MASK),('step',(n|(slot<<6),row,pack([0,0,2,3,63,63]),0,after,0),MASK),('step',(n|(slot<<6),row,pack([0,1,2,4,63,63]),0,after,0),MASK),('step',(n|(slot<<6),row,pack([0,1,2,63,63,63]),0,after,0),MASK),('step',(n|(slot<<6),row,m,1<<4,after,257),MASK),('step',(n|(slot<<6),row,m,0,1<<5,0),MASK),('step',(n|(slot<<6),row,m,0,after,260),MASK),('finish',(n,13,m,0,0),MASK),('finish',(n,12,m,0,0),MASK),('finish',(n,1,m,1<<13,0),MASK)]
 for name,args,want in bad:
  got=ask(name,*args);req(got==want,'actual malformed explicit spill metadata query '+str((name,args,got)));controls.append({'name':name,'args':args,'actual':got})
 verify_loaded_symbols(fd,syms);req(os.pread(fd,len(raw)+1,0)==raw,'exact native planner bytes after all actual queries')
 common=[v for v in data.values() if v['all_stack_prior_text_length'] is not None]
 req(len(common)==55 and len(oldref)==5 and sum(v['old_full9_refusal_preserved'] for v in data.values())==5,'complete current old full9-refused corpus')
 total=lambda k,x:sum(z[k] for z in x)
 report={'status':'ACTUAL_NATIVE_SPILL_9_32_METADATA_ONLY','native_source_sha256':h(H/'spill.hepta'),'native_core_sha256':assemble_program((H/'spill.hepta').read_bytes()).sha256,'native_object_sha256':h(out/'planner.o'),'native_linked_sha256':h(out/'planner.so'),'exact_raw_receipt_sha256':h(src/'report.json'),'exact_no_spill_receipt_sha256':h(prior/'report.json'),'exact_full_stack_report_sha256':h(stack/'REPORT.json'),'actual_queries':dict(counts),'actual_source_descriptors':len(data),'actual_old_full9_pressure_graphs_now_metadata_complete':len(oldref),'actual_source_scope':data,'malformed_controls':controls,'same55_new_native_text_metadata':total('native_text_length',common),'same55_full_stack_text_bytes':total('all_stack_prior_text_length',common),'same55_new_native_stack_access_metadata':total('native_stack_loads',common)+total('native_stack_stores',common),'same55_full_stack_accesses':total('all_stack_prior_accesses',common),'actual_all57_metadata_loads':total('native_stack_loads',data.values()),'actual_all57_metadata_stores':total('native_stack_stores',data.values()),'source_native_descriptor_only':True,'no_target_bytes_queried':True,'no_automatic_fallback':True,'ordinary_default_changed':False,'native_B3':False,'production':False}
 (out/'report.json').write_bytes(wire(report));print(json.dumps({k:v for k,v in report.items() if k not in ('actual_source_scope','malformed_controls')},sort_keys=True))
if __name__=='__main__':main()
