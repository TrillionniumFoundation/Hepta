"""Exact actual raw-source native descriptor receipt -> unchanged native source planner -> machine proof/ABI."""
from pathlib import Path
import ctypes,hashlib,json,sys,struct,random,subprocess,gzip,copy,importlib.util
from hepta.hia_agent_assembly import assemble_program_with_map,assemble_program
from bind import bind,bind_linked,sha,req
import verify_call,verify_tail
H=Path(__file__).resolve().parent;wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();h=lambda p:sha(p.read_bytes());MASK=(1<<64)-1
def alpha(c):
 d=copy.deepcopy(c.as_dict())
 for f in d['functions']:
  req(len(f['blocks'])==1,'finite one-block alpha');b=f['blocks'][0];req(f['params']==b['params'],'same formal/entry')
  slots={}
  for i,p in enumerate(f['params']):n=p['name'];slots[n]=f'v{i}';p['name']=slots[n]
  for i,p in enumerate(b['params']):p['name']=f'v{i}'
  for op in b['ops']:
   op['args']=[slots[x] for x in op['args']];req(len(op['out'])==1,'one result');p=op['out'][0];n=p['name'];req(n not in slots,'unique definition');slots[n]=f'v{len(slots)}';p['name']=slots[n]
  b['term']['values']=[slots[x] for x in b['term']['values']]
 return wire(d)
def loaded(lib,text,binding):
 addr=ctypes.cast(lib.outer,ctypes.c_void_p).value-binding['spans']['outer']['offset'];req(ctypes.string_at(addr,len(text))==text,'exact complete actual native RX loaded text');perms=[]
 for line in Path('/proc/self/maps').read_text().splitlines():
  span,perm,*_=line.split(maxsplit=2);lo,hi=(int(v,16) for v in span.split('-'))
  if lo<=addr and addr+len(text)<=hi:perms.append(perm)
 req(perms==['r-xp'],'actual complete single RX mapping')
 try:getattr(lib,'helper')
 except AttributeError:pass
 else:raise ValueError('private helper exposed')
 return sha(ctypes.string_at(addr,len(text)))
def main():
 out=Path(sys.argv[1]).resolve();source=Path(sys.argv[2]).resolve();packed=Path(sys.argv[3]).resolve();prior=Path(sys.argv[4]).resolve();out.mkdir()
 r=json.loads((source/'report.json').read_bytes());req(h(source/'report.json')=='8df26040ee454166e04d72e4bbf47a64ab065dee423635c6cb014e3cf99f6fe0' and h(source/'controls.json')==r['controls_sha256'] and h(source/'all-traces.json.gz')==r['raw_trace_gzip_sha256'],'exact prior #1726 actual native raw source descriptor receipts')
 rawtr=gzip.decompress((source/'all-traces.json.gz').read_bytes());req(sha(rawtr)==r['raw_trace_sha256']=='69623122036c682bb4650c5ef597b33d9aeb22f3165979a80f35eb4a652e8894','exact actual prior raw trace bytes');tr=json.loads(rawtr);controls=json.loads((source/'controls.json').read_bytes())
 req(len(controls['source_rows'])==12 and len(controls['semantic_controls'])==5,'exact actual source descriptor roster')
 pack=json.loads((packed/'generate.json').read_bytes());req(h(packed/'generate.json')=='2ae5fac9cd55ccfc912dd411e12f46884014b90ef1fc9e81c404e28d24ac2848' and h(packed/'source-parser.so')==pack['source_parser_linked_sha256'],'exact original unchanged native #1650 source parser/encoder executable')
 old=json.loads((prior/'generate.json').read_bytes());oldproof=json.loads((prior/'qualification.json').read_bytes());req(h(prior/'generate.json')=='bfd3ecc98a1c91f47c693eab3b80779292effc8a4ad5bacc6bc0b0733127222a' and h(prior/'qualification.json')=='32c035336e37472392e0933bbf3139b348851cb8ef8c93c313f3f5c238806d41','exact previous original 8 object subjects')
 req(all(h(H/name)==h(prior.parent/name) for name in ('verify_call.py','verify_tail.py','bind.py','abi3.S')),'unchanged independent decoder/evaluator/binder and ABI observer')
 spec=importlib.util.spec_from_file_location('codec',packed.parent/'generate.py');codec=importlib.util.module_from_spec(spec);spec.loader.exec_module(codec);lib=ctypes.CDLL(str(packed/'source-parser.so'));f=lib.native_source_plan;f.argtypes=[ctypes.c_uint64]*6;f.restype=ctypes.c_uint64;calls=0
 def native(*args):
  nonlocal calls;calls+=1;return f(*args)
 # Negative actual distinct valid descriptors from prior native raw source; only metadata query, no machine emission.
 negative=[]
 for z in controls['semantic_controls']:
  if z['actual_descriptor'] is None:continue
  desc=tuple(z['actual_descriptor']['actual_words']);val=native(*desc,32);req(val==0 and z['prior_profile_metadata_only']==0,'unchanged native original profile actual metadata refusal no code selectors')
  negative.append({'case':z['case'],'actual_native_descriptor':desc,'actual_metadata_refusal':val,'source_ordinary_accepted':z['ordinary']['accepted'],'no_machine_output_or_execution':True})
 req(len(negative)==2,'exact changed positional source refusals')
 q={};qualified={};abirows={};queries=0;abicalls=0
 observer=out/'observer.so';subprocess.run(['/usr/bin/g++','-shared','-fPIC',str(H/'abi3.S'),'-o',str(observer)],capture_output=True,check=True,timeout=15);abi=ctypes.CDLL(str(observer)).check_entry;abi.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64,ctypes.c_uint64,ctypes.POINTER(ctypes.c_uint64)];abi.restype=ctypes.c_int
 rr=random.Random(20261224);edges=[0,1,2,17,127,128,1<<32,(1<<63)-1,1<<63,MASK];cases=[(a,b,n) for a in edges[:4] for b in edges for n in edges]+[(rr.getrandbits(64),rr.getrandbits(64),rr.getrandbits(64)) for _ in range(1648)];req(len(cases)==2048,'exact ABI corpus')
 for z in controls['source_rows']:
  raw=(source/(z['case']+'.hepta')).read_bytes();native_receipt=z['actual_descriptor'];desc=tuple(native_receipt['actual_words']);rrr=tr['raw'][z['native_raw_id']]
  req(sha(raw)==z['source_sha256'] and bytes.fromhex(rrr['raw_hex'])==raw and rrr['actual_finish']==1 and native_receipt['actual_raw_terminal_state']==rrr['actual_terminal_state'] and native_receipt['actual_factor_end_event']==rrr['actual_factor_event']['end_word'] and desc[4]==rrr['actual_factor_event']['actual_value'],'actual raw-native descriptor custody; no host serializer supplies words')
  for order in (0,1):
   for strategy in (0,1):
    words,meta,text,obj,bi=codec.actual(native,desc,order,strategy)
    stem=z['case']+('tail-' if strategy else 'call-')+('backward' if order else 'forward');factor=desc[4]
    # Independent raw ordinary source and Core validation AFTER actual native machine output. Prove directly on exact RENAMED Core.
    c,mp=assemble_program_with_map(raw);req(c.sha256==z['renamed_core_sha256']==h(source/(z['case']+'.core.json')) and c.canonical_bytes==(source/(z['case']+'.core.json')).read_bytes() and mp==z['source_map'],'exact independently ordinary checked actual raw source/Core')
    projected=assemble_program((H/'internal.hepta').read_bytes().replace(b'17}',(str(factor)+'}').encode()));req(projected.sha256==z['projected_core_sha256'] and alpha(c)==alpha(projected) and sha(alpha(c))==z['alpha_core_sha256'],'exact independent original alpha relation (not proof input substitution)')
    req(tuple(codec.source_words(c))==desc,'ordinary serializer independent comparison only')
    for ext,data in (('.hepta',raw),('.core.json',c.canonical_bytes),('.o',obj),('.text',text)):(out/(stem+ext)).write_bytes(data)
    family=verify_tail if strategy else verify_call;pr=family.proof(c.canonical_bytes,obj,out,stem);req(pr['core_sha256']==c.sha256,'proof actual exact renamed Core input');queries+=len(pr['queries'])
    old_match=False
    if factor in (17,128):
     subject=('tail-' if strategy else 'call-')+f'factor{factor}-'+('backward' if order else 'forward');p=old['source_objects'][subject];req(obj==(prior/(subject+'.o')).read_bytes() and words==p['native_words'] and meta==p['native_metadata'],'actual exact original prior machine bytes');old_match=True
     ref=oldproof['actual_native_objects'][subject]['proof'];req(pr['queries']==ref['queries'],'unchanged decoder fresh original exact query bytes even distinct variable spelling')
    # Only proof-accepted actual full object linked/executed; complete loaded bytes and full ABI.
    so=out/(stem+'.so');proc=subprocess.run(['/usr/bin/ld','-shared','-z','defs','-z','noexecstack','-z','relro','-z','now',str(out/(stem+'.o')),'-o',str(so)],check=True,capture_output=True,timeout=15);req(not proc.stdout and not proc.stderr,'exact pure ELF-only link')
    link=bind_linked(so.read_bytes(),text,bi);target=ctypes.CDLL(str(so));before=loaded(target,text,bi);fun=target.outer;rows=[]
    for aa,bb,nn in cases:
     expected=((aa*factor+bb)*factor+nn)&MASK;got=ctypes.c_uint64();req(abi(ctypes.cast(fun,ctypes.c_void_p),aa,bb,nn,ctypes.byref(got))==1 and got.value==expected,'actual full RAX/callee-save/RSP ABI and result')
     rows.append((aa,bb,nn,expected,got.value))
    after=loaded(target,text,bi);req(before==after==sha(text),'actual machine loaded RX before/after exact');abicalls+=len(rows);abirows[stem]=rows
    q[stem]={'source_case':z['case'],'source_sha256':sha(raw),'actual_renamed_core_sha256':c.sha256,'original_projected_core_sha256':projected.sha256,'factor':factor,'actual_native_descriptor':desc,'descriptor_source_receipt_sha256':h(source/'report.json'),'actual_raw_source_id':z['native_raw_id'],'layout_order':order,'strategy':strategy,'native_words':words,'native_metadata':meta,'actual_native_text_hex':text.hex(),'text_sha256':sha(text),'object_sha256':sha(obj),'binding':bi,'exact_previous_machine_subject':old_match}
    qualified[stem]={'proof':pr,'actual_full_abi_calls':len(rows),'actual_abi_rows_sha256':sha(wire(rows)),'linked_artifact':link,'actual_loaded_before':before,'actual_loaded_after':after}
 # Fresh negative semantic and malformed machine mutations on actual original factor17 case; never execute.
 mutants=[];name='factor17-originalcall-forward';z=q[name];obj=(out/(name+'.o')).read_bytes();core=(out/(name+'.core.json')).read_bytes();text,b=bind(obj);off=b['text_offset'];at=text.index(bytes.fromhex('486bc711'))+3
 for label,value in [('wrong_factor',18),('zero_factor',0)]:
  m=bytearray(obj);m[off+at]=value;p=verify_call.proof(core,bytes(m),out,'mut-'+label,(2,3,5));mutants.append({'case':label,'proof':p,'not_executed':True})
 pc=qualified[name]['proof']['stack_model']['rel32'][0]['pc'];m=bytearray(obj);disp=int.from_bytes(m[off+pc+1:off+pc+5],'little',signed=True);struct.pack_into('<i',m,off+pc+1,disp+1)
 try:verify_call.proof(core,bytes(m),out,'mut-invalid-rel32')
 except ValueError as e:mutants.append({'case':'call_inside_helper','actual_refusal':str(e),'not_executed':True})
 else:raise ValueError('invalid call displacement unexpectedly accepted')
 req(len(q)==48 and len(qualified)==48,'exact 12 source x4 layout native target roster')
 (out/'generate.json').write_bytes(wire({'status':'ACTUAL_RAW_NATIVE_DESCRIPTOR_TO_UNCHANGED_NATIVE_X64_MACHINE','source_receipt_sha256':h(source/'report.json'),'source_raw_trace_sha256':sha(rawtr),'native_planner_receipt_sha256':h(packed/'generate.json'),'native_planner_linked_sha256':h(packed/'source-parser.so'),'actual_native_planner_queries':calls,'actual_source_cases':len(controls['source_rows']),'actual_machine_objects':len(q),'changed_descriptor_metadata_refusals':negative,'source_objects':q,'host_no_machine_op_selection':True,'ordinary_validation_required':True,'native_B3':False,'production':False}))
 rawabi=wire(abirows);(out/'actual-abi.json.gz').write_bytes(gzip.compress(rawabi,mtime=0,compresslevel=9));req(gzip.decompress((out/'actual-abi.json.gz').read_bytes())==rawabi,'exact raw ABI compression')
 (out/'qualification.json').write_bytes(wire({'status':'ACTUAL_EXACT_RENAMED_CORE_WHOLE_FINITE_MACHINE_PROOF_AND_FULL_ABI','generate_sha256':h(out/'generate.json'),'actual_native_objects':qualified,'fresh_independent_proof_queries':queries,'actual_full_abi_calls':abicalls,'actual_abi_raw_sha256':sha(rawabi),'actual_abi_gzip_sha256':h(out/'actual-abi.json.gz'),'negative_machine_controls':mutants,'external_call_checker_sha256':h(H/'verify_call.py'),'external_tail_checker_sha256':h(H/'verify_tail.py'),'external_binder_sha256':h(H/'bind.py'),'observer_source_sha256':h(H/'abi3.S'),'observer_linked_sha256':h(observer),'proof_actual_renamed_core_not_projected':True,'whole_ISA_proved':False,'native_B3':False,'production':False}))
 print('native objects',len(q),'actual native planner queries',calls,'fresh proof',queries,'actual full ABI',abicalls,'gen',h(out/'generate.json'),'qual',h(out/'qualification.json'))
if __name__=='__main__':main()
