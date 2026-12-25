"""Actual historical HCL2 fixed pure compiler-tool link, source/leaf scope only."""
import argparse,ctypes,gzip,hashlib,json,runpy,struct
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
B3='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
COLD='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
OBS='830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30'
ENV='07ae55ad5944987c51ab35ffce3b0b356afe816bb8109b1ddd8b6739b5c52f62'
OP='ccf5b64b20d6a6deee8c2217be776ee8f7da4439d46cd3bbef2c2c462155532c'
INVALID=0xffffffff;GUARD=bytes(range(32))
def need(ok,m):
 if not ok:raise AssertionError(m)
def linked_call(fn,p,cap,work,expected,rc):
 init=(p,b'\xa5'*cap,b'\x6b'*work);buf=[ctypes.create_string_buffer(GUARD+x+GUARD) for x in init];words=[v for b,x in zip(buf,init) for v in (ctypes.addressof(b)+32,len(x))]
 slots=(ctypes.c_uint64*6)(*words);ret=(ctypes.c_uint64*2)(0xdeadbeef,0xabcdef)
 abi=int(fn(slots,ret));status=int(ret[0])
 actual=[b.raw[:-1] for b in buf];need(all(x[:32]==GUARD and x[-32:]==GUARD for x in actual),'outer guard')
 s,o,w=(x[32:-32] for x in actual);need(abi==0 and list(slots)==words and ret[1]==0xabcdef,'exact linked slot ABI')
 need(s==p and w==init[2],'unchanged input/workspace')
 need(status==rc and o==expected+b'\xa5'*(cap-len(expected)),('exact linked output/status',status,rc,len(expected),o[:80].hex()))
 return {'packet_sha256':H(p),'native_return':status,'actual_output_sha256':H(o[:len(expected)]),'output_bytes':len(expected),'output_cap':cap,'workspace_bytes':work}
def main():
 p=argparse.ArgumentParser()
 for n in ('compiler','cold','observer','plan','env-report','op-report','op-harness','memo-capture','memo-replay','envelope-oracle','memo-harness','output'):p.add_argument('--'+n,type=lambda x:Path(x).resolve(),required=True)
 a=p.parse_args();D=a.output;D.mkdir();progress=[]
 def log(phase,**row):
  progress.append({'phase':phase,**row});(D/'PROGRESS.json').write_text(json.dumps(progress,sort_keys=True,indent=2)+'\n')
 from tools import qualify_hia_selfhost as build
 from tools.build_hia_json_preflight import admit_cold_build
 from tools.qualify_hia_hcl2_experimental import SOURCE,DEFINITION,cold_target
 from experiments.hia_hcl2_finite_self_emission_20261224.self_emit import invoke,link_packet,payload_descriptor,native_target,LIMIT,LINK_LIMIT,LINK_WORK,object_rows
 for f,pin in ((a.compiler,B3),(a.cold,COLD),(a.observer,OBS)):need(H(f.read_bytes())==pin,'exact historical build input')
 admitted=admit_cold_build(a.compiler.read_bytes(),a.cold.read_bytes());need(len(admitted)==5418,'original historical source admission')
 der_path=Path('experiments/hia_hcl2_explicit_v9_20261224/linker-derivation.json');der_raw=der_path.read_bytes();need(H(der_raw)==admitted[str(der_path)],'historical exact HCL2 derivation');der=json.loads(der_raw)
 build.NATIVE_OBSERVER=a.observer;images={}
 for role in ('producer','linker'):
  raw=Path(SOURCE[role]).read_bytes();need(H(raw)==admitted[SOURCE[role]]==DEFINITION[role][1],'historical exact HCL2 source')
  x,_=build.compile_stage(D,role+'-first',a.compiler,raw);y,_=build.compile_stage(D,role+'-second',a.compiler,raw,workspace_fill=255)
  b=x.read_bytes();need(b==y.read_bytes(),'two exact historical images');images[role]=(b,H(b));log('historical-build',role=role,source_sha256=H(raw),image_sha256=H(b),two_builds_exact=True)
 plan=json.loads((a.plan/'PLAN.json').read_bytes());need(plan['closed_verified_core_sha256']=='552715b9e224408d4003b18eca9c0ca3720f7b18235f4c20d0af8c2554c44230','exact independently closed source plan')
 objs=[];entry=plan['entry_typed_symbol'].encode()
 with cold_target(*images['producer']) as producer,cold_target(*images['linker']) as linker:
  for m in plan['modules']:
   name=m['module'];packet=(a.plan/(name+'.packet')).read_bytes();source=(a.plan/(name+'.hepta')).read_bytes();need(H(packet)==m['packet_sha256'] and H(source)==m['source_sha256'] and packet.endswith(source),'exact fixed source object transport')
   r,x=invoke(producer,packet,LIMIT,LIMIT,c_abi=True);log('native-object-first',module=name,**r)
   s,y=invoke(producer,packet,LIMIT,LIMIT,c_abi=True);log('native-object-second',module=name,**s)
   need(x is not None and x==y and r['scratch_sha256']==s['scratch_sha256'],'exact repeat object/scratch')
   need(struct.unpack_from('<I',x,48)[0]==der['new_elf_flags'],'exact HCL2 ELF flags')
   text,syms,relocs=object_rows(x);defs=[q['name'].decode() for q in syms if q['info']==18 and q['section']==1];undef=[q['name'].decode() for q in syms if q['info']==18 and q['section']==0]
   need(defs==[q['typed_symbol'] for q in m['exports']] and set(undef)=={q['typed_symbol'] for q in m['imports']},'exact typed module boundaries')
   reloc_targets=[]
   for off,info,addend in relocs:
    sym=info>>32;typ=info&0xffffffff;need(typ==4 and addend==-4 and 1<=off<=len(text)-4 and text[off-1]==0xe8 and sym<len(syms),'exact call relocation geometry');reloc_targets.append(syms[sym]['name'].decode())
   need(sorted(reloc_targets)==sorted(undef) and len(relocs)==len(undef),'exact two entry import relocations or closed leaf none')
   (D/(name+'.o')).write_bytes(x);objs.append(x);log('object-readback',module=name,object_sha256=H(x),object_bytes=len(x),exports=defs,imports=undef,relocation_targets=reloc_targets)
  good=link_packet(objs,entry,der)
  r,payload=invoke(linker,good,LINK_LIMIT,LINK_WORK,c_abi=True);log('native-link-first',**r)
  s,second=invoke(linker,good,LINK_LIMIT,LINK_WORK,c_abi=True);log('native-link-second',**s)
  need(payload is not None and payload==second and r['scratch_sha256']==s['scratch_sha256'],'exact repeated native linked payload')
  desc=payload_descriptor(payload,der);(D/'LINKED.payload').write_bytes(payload);(D/'LINKED.elf').write_bytes(payload[:desc['image_bytes']]);log('linked-descriptor',**desc,payload_sha256=H(payload))
  for name,bad,cap in [('missing-env-import',link_packet(objs[1:],entry,der),LINK_LIMIT),('missing-op-import',link_packet([objs[0],objs[2]],entry,der),LINK_LIMIT),('duplicate-provider',link_packet([objs[0],objs[0],*objs[1:]],entry,der),LINK_LIMIT),('wrong-entry',link_packet(objs,entry+b'x',der),LINK_LIMIT),('wrong-version',good[:24]+struct.pack('<Q',1)+good[32:],LINK_LIMIT),('short-output',good,64)]:
   r,x=invoke(linker,bad,cap,LINK_WORK,c_abi=True);log('native-link-refusal',case=name,**r);need(x is None and r['output_unchanged'],'refused link no caller output')
 # Only the known fixed compiler leaves are executed, never negative object
 # bytes, OS entry or compiled/generated user programs.
 envraw=gzip.decompress(a.env_report.read_bytes());need(H(envraw)==ENV,'exact prior native envelope proof');env=json.loads(envraw);parts=env['actual_packet_or_untouched_op_parts_hex_by_sha256']
 def reconstruct(partrows):
  chunks=[]
  for q in partrows:
   b=bytes.fromhex(parts[q['sha256']]);need(H(b)==q['sha256'] and len(b)==q['bytes'],'exact prior packet part');chunks.append(b)
  return b''.join(chunks)
 opraw=gzip.decompress(a.op_report.read_bytes());need(H(opraw)==OP,'exact prior native op JSON proof')
 op_rows=json.loads(opraw);op=runpy.run_path(str(a.op_harness));memo=runpy.run_path(str(a.memo_harness))
 capture=json.loads(gzip.decompress(a.memo_capture.read_bytes()));replay=json.loads(gzip.decompress(a.memo_replay.read_bytes()));envelope=json.loads(gzip.decompress(a.envelope_oracle.read_bytes()))
 rows=[];ctrl=[]
 def call(fn,label,p,cap,work,e,rc,prior_sha=None):
  try:return dict(linked_call(fn,p,cap,work,e,rc),label=label,prior_output_sha256=prior_sha)
  except BaseException as err:
   (D/'first-failed-packet.bin.gz').write_bytes(gzip.compress(p,mtime=0));(D/'FIRST-FAILURE.json').write_text(json.dumps({'label':label,'expected_hex':e.hex(),'expected_status':rc,'error':repr(err)},indent=2)+'\n');raise
 with native_target(payload,desc) as fn:
  for row in env['actual_native_records']:
   p=reconstruct(row['packet_parts']);e=bytes.fromhex(row['actual_fragment_hex']);need(H(p)==row['packet_sha256'] and H(e)==row['actual_fragment_sha256'],'exact original envelope native rows')
   q=call(fn,'env:'+row['label'],p,1024,16,e,row['native_return'],row['actual_fragment_sha256']);rows.append(q)
  for (r,x,p,e),old in zip(op['frames'](capture,replay,envelope,memo),op_rows,strict=True):
   need(H(p)==old['packet_sha256'] and H(e)==old['actual_output_sha256'] and r['coordinate']==old['coordinate'],'exact prior op native record')
   rows.append(call(fn,'op:'+str(r['coordinate']),p,513,32,e,old['native_return'],old['actual_output_sha256']))
  need(len(rows)==5584+9052,'complete original linked leaf corpus')
  for r in env['actual_positive_controls']:
   p=reconstruct(r['packet_parts']);e=bytes.fromhex(r['actual_fragment_hex']);ctrl.append(call(fn,'env-control:'+r['label'],p,1024,16,e,r['native_return'],H(e)))
  for r in env['actual_raw_transactional_refusals']:
   p=reconstruct(r['packet_parts']);rc=r['return'] if p[:8]==b'HIAENV01' else INVALID
   ctrl.append(call(fn,'env-refusal:'+r['label'],p,r['cap'],r['workspace'],b'',rc,H(b'')))
  for label,p,rc,e,cap in op['controls']():
   rc=rc if p[:8]==b'HIAOPJ01' else INVALID
   ctrl.append(call(fn,'op-control:'+label,p,cap,32,e,rc,H(e)))
  for p in (b'',b'HIAENV0',b'HIAOPJ0',b'UNKNOWN!',bytes(8)):
   ctrl.append(call(fn,'entry-unknown:'+p.hex(),p,64,16,b'',INVALID,H(b'')))
 b=json.dumps(rows,sort_keys=True,separators=(',',':')).encode();(D/'ROWS.json.gz').write_bytes(gzip.compress(b,mtime=0))
 report={'status':'PASS_HISTORICAL_HCL2_FIXED_COMPILER_TOOL_STATIC_LINK','actual_original_env_fragments':5584,'actual_original_op_records':9052,'actual_original_op_emit_rows':8227,'actual_reuse_no_row':825,'actual_leaf_rows':len(rows),'rows_raw_sha256':H(b),'controls':ctrl,'linked_payload_sha256':H(payload),'linked_elf_sha256':H(payload[:desc['image_bytes']]),'descriptor':desc,'historical_admitted_sources':len(admitted),'build_and_link_observations':progress,'exact_original_leaf_sources':True,'all_actual_leaf_output_status_and_canaries_exact':True,'unknown_packet_magic_explicit_wrapper_refusal':True,'native_producer_and_linker_repeat_exact':True,'current_cold_admission':False,'full_HCL2_post_cold_qualification':False,'default_changed':False,'generated_program_execution':False}
 (D/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps({**{k:v for k,v in report.items() if k not in ('controls','build_and_link_observations')},'controls':len(ctrl)},sort_keys=True))
if __name__=='__main__':main()
