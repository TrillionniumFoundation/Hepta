"""Unchanged external supplied-machine semantic proofs, then fresh exact native ABI execution."""
import ctypes,hashlib,json,random,struct,subprocess,sys
from pathlib import Path
from bind import bind,bind_linked,sha,req
from hepta.hia_agent_assembly import assemble_program
from generate import alpha
import verify_call,verify_tail
H=Path(__file__).resolve().parent;wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode();h=lambda p:sha(p.read_bytes());MASK=(1<<64)-1
def loaded(lib,text,binding):
 addr=ctypes.cast(lib.outer,ctypes.c_void_p).value-binding['spans']['outer']['offset'];req(ctypes.string_at(addr,len(text))==text,'exact complete loaded actual native range');perms=[]
 for line in Path('/proc/self/maps').read_text().splitlines():
  span,perm,*_=line.split(maxsplit=2);lo,hi=(int(v,16) for v in span.split('-'))
  if lo<=addr and addr+len(text)<=hi:perms.append(perm)
 req(perms==['r-xp'],'actual complete RX mapping')
 try:getattr(lib,'helper')
 except AttributeError:pass
 else:raise ValueError('private helper exposed')
 return sha(ctypes.string_at(addr,len(text)))
def main():
 out=Path(sys.argv[1]).resolve();prior=Path(sys.argv[2]).resolve();q=json.loads((out/'generate.json').read_bytes());old=json.loads((prior/'qualification.json').read_bytes());req(h(prior/'qualification.json')=='32c035336e37472392e0933bbf3139b348851cb8ef8c93c313f3f5c238806d41','exact previous #1647 independent checker receipts');req(h(H/'verify_call.py')==h(prior.parent/'verify_call.py') and h(H/'verify_tail.py')==h(prior.parent/'verify_tail.py') and h(H/'bind.py')==h(prior.parent/'bind.py'),'unchanged exact external source proof implementations and binder')
 observer=out/'observer.so';subprocess.run(['/usr/bin/g++','-shared','-fPIC',str(H/'abi3.S'),'-o',str(observer)],capture_output=True,check=True,timeout=15);abi=ctypes.CDLL(str(observer)).check_entry;abi.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64,ctypes.c_uint64,ctypes.POINTER(ctypes.c_uint64)];abi.restype=ctypes.c_int;rr=random.Random(20261224);edges=[0,1,2,17,127,128,1<<32,(1<<63)-1,1<<63,MASK];cases=[(a,b,n) for a in edges[:4] for b in edges for n in edges]+[(rr.getrandbits(64),rr.getrandbits(64),rr.getrandbits(64)) for _ in range(1648)];req(len(cases)==2048,'fixed exact ABI corpus');result={};calls=queries=0;actualrows={}
 for name,z in q['source_objects'].items():
  subject=z['prior_subject'];strategy,label=subject.split('-',1);family=verify_tail if strategy=='tail' else verify_call;oldproof=old['actual_native_objects'][subject]['proof'];src=(out/(name+'.hepta')).read_bytes();checked=assemble_program(src);projected=(out/(name+'.projected.hepta')).read_bytes();pc=assemble_program(projected);req(sha(src)==z['source_sha256'] and checked.sha256==z['renamed_core_sha256'] and sha(projected)==z['projected_source_sha256'] and pc.sha256==z['core_sha256'] and alpha(checked)==alpha(pc),'independent ordinary renamed source and explicit projected alpha Core exact semantics');req((out/(name+'.renamed.core.json')).read_bytes()==checked.canonical_bytes,'actual renamed original Core identity distinct');obj=(out/(name+'.o')).read_bytes();core=(out/(name+'.core.json')).read_bytes();req(sha(obj)==z['object_sha256']==oldproof['object_sha256'] and sha(core)==z['core_sha256']==oldproof['core_sha256'],'fresh actual native planner object/Core exact previously independently qualified subject');proof=family.proof(core,obj,out,name);req(wire(proof)==wire(oldproof),'unchanged actual independent supplied-machine proof exactly same result and solver query bytes');queries+=len(proof['queries']);result[name]={'proof':proof,'proof_exactly_reproduced':True}
  text,binding=bind(obj);so=out/(name+'.so');r=subprocess.run(['/usr/bin/ld','-shared','-z','defs','-z','noexecstack','-z','relro','-z','now',str(out/(name+'.o')),'-o',str(so)],check=True,capture_output=True,timeout=15);req(not r.stdout and not r.stderr,'pure ELF-only link');link=bind_linked(so.read_bytes(),text,binding);lib=ctypes.CDLL(str(so));before=loaded(lib,text,binding);fn=lib.outer;factor=z['factor'];actual=[]
  for a,b,n in cases:
   want=((a*factor+b)*factor+n)&MASK;got=ctypes.c_uint64();req(abi(ctypes.cast(fn,ctypes.c_void_p),a,b,n,ctypes.byref(got))==1 and got.value==want,'actual complete RAX + original six callee-save + RSP canary');actual.append((a,b,n,want,got.value))
  calls+=len(actual);actualrows[name]=actual;after=loaded(lib,text,binding);req(before==after==z['text_sha256'],'post native byte mapping exact');result[name].update(actual_abi_calls=len(actual),actual_abi_rows_sha256=sha(wire(actual)),linked_artifact=link,actual_loaded_before=before,actual_loaded_after=after)
 (out/'actual-abi.json').write_bytes(wire(actualrows));(out/'qualification.json').write_bytes(wire({'status':'ACTUAL_NATIVE_TOKEN_ASCII_TEXT_PARSE_EXACT_PRIOR_OBJECT_REPRODUCTION_AND_FRESH_ABI','generate_sha256':h(out/'generate.json'),'external_call_checker_sha256':h(H/'verify_call.py'),'external_tail_checker_sha256':h(H/'verify_tail.py'),'external_binder_sha256':h(H/'bind.py'),'prior_narrow_text_parser_qualification_sha256':h(prior/'qualification.json'),'actual_native_objects':result,'fresh_independent_proof_queries':queries,'actual_full_abi_calls':calls,'actual_abi_record_sha256':h(out/'actual-abi.json'),'observer_source_sha256':h(H/'abi3.S'),'observer_linked_sha256':h(observer),'native_B3':False,'production':False,'whole_ISA_proved':False}));print('objects',len(result),'fresh proof queries',queries,'actual ABI calls',calls,'qualification',h(out/'qualification.json'))
if __name__=='__main__':main()
