"""Finite native Direct-only paired effect producer diagnostic. No G3 selector."""
from pathlib import Path
from hashlib import sha256
import argparse,copy,ctypes,json,os,resource,struct,sys
LIMIT=1<<20
INVALID=0xffffffff
def digest(r):return sha256(r).hexdigest()
def req(ok,m):
 if not ok:raise ValueError(m)
def wire(v):return json.dumps(v,sort_keys=True,separators=(",",":")).encode()
def save(p,r):
 with p.open("xb") as f:f.write(r)
def child(out):
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));libc=ctypes.CDLL(None,use_errno=True)
 libc.prctl.argtypes=[ctypes.c_int,*([ctypes.c_ulong]*4)];libc.prctl.restype=ctypes.c_int
 req(libc.prctl(4,0,0,0,0)==0 and libc.prctl(3,0,0,0,0)==0,"disable diagnostic dumps")
 resource.setrlimit(resource.RLIMIT_CPU,(10,10));resource.setrlimit(resource.RLIMIT_AS,(256<<20,256<<20));resource.setrlimit(resource.RLIMIT_STACK,(8<<20,8<<20))
 manifest=json.loads((out/"request.json").read_bytes())
 roles={};rows=[];products={}
 for name,pin in manifest["artifacts"].items():
  path=out/(name+".so");encoded=path.read_bytes();req(digest(encoded)==pin,"exact complete Direct owner artifact")
  dll=ctypes.CDLL(str(path),mode=os.RTLD_LOCAL|os.RTLD_NOW);entry=dll.f0;entry.argtypes=[ctypes.c_void_p,ctypes.c_uint64]*3;entry.restype=ctypes.c_uint64
  roles[name]=(dll,entry)
 req(not [n for n in sys.modules if n=="hepta" or n.startswith("hepta.")],"child no compiler Python")
 def invoke(label,role,raw,o_initial,w_initial,accept,expected=None):
  s=ctypes.create_string_buffer(b"\xa7"*16+raw+b"\x7a"*16);o=ctypes.create_string_buffer(b"\xa7"*16+o_initial+b"\x7a"*16);w=ctypes.create_string_buffer(b"\xa7"*16+w_initial+b"\x7a"*16)
  sr=s.raw;ow=o.raw;ww=w.raw
  result=roles[role][1](ctypes.addressof(s)+16,len(raw),ctypes.addressof(o)+16,len(o_initial),ctypes.addressof(w)+16,len(w_initial))
  req(s.raw==sr and o.raw[:16]==ow[:16] and o.raw[-17:]==ow[-17:] and w.raw[:16]==ww[:16] and w.raw[-17:]==ww[-17:],"read-only source/guard invariance "+label)
  payload=o.raw[16:16+len(o_initial)];scratch=w.raw[16:16+len(w_initial)]
  is_frontend=role.endswith("frontend")
  if accept:
   req(64<=result<=len(o_initial) and (is_frontend or payload[result:]==o_initial[result:]),"positive return/tail "+label+" "+str(result))
   if expected is not None:req(payload[:result]==expected,"actual frontend differs from independent packet "+label)
   products[label]=payload[:result]
   save(out/(label+".product.bin"),payload[:result])
  else:
   req((result==0xfffffffb if is_frontend else result==INVALID and payload==o_initial),"original frontend metadata or atomic object INVALID refusal "+label+" "+str(result))
  rows.append({"case":label,"role":role,"status":result,"input_sha256":digest(raw),"output_sha256":digest(payload[:result] if accept else payload),"scratch_sha256":digest(scratch),"source_and_guards_unchanged":True,"result_tail_or_refusal_output_unchanged":payload[result:]==o_initial[result:] if accept else payload==o_initial,"original_frontend_work_output_not_a_publication":is_frontend})
  return products.get(label)
 def f(label,role,case,accept=True):
  item=manifest["fixtures"][case];wire_raw=(out/(case+".wire.json")).read_bytes();req(digest(wire_raw)==item["wire_sha256"],"wire pin")
  w=bytearray(item["work"]);struct.pack_into("<3Q",w,40,item["public"],manifest["nodes"],manifest["depth"])
  expected=(out/(case+".packet")).read_bytes() if accept else None
  return invoke(label,role,wire_raw,bytes(item["output"]),bytes(w),accept,expected)
 def o(label,role,packet,accept=True):
  return invoke(label,role,packet,b"\xa5"*LIMIT,bytes(LIMIT),accept)
 # Original retained Word64 get case: native v1 object refused actual status INVALID
 p=f("old_front_retained","old_frontend","retained");req(p==(out/"retained.packet").read_bytes(),"original exact actual source/packet")
 req(f("new_front_retained","frontend","retained")==p,"same original packet unchanged")
 o("old_obj_retained","old_object",p,False)
 get=o("new_obj_retained","object",p)
 # Exact all-effect old/new output parity.
 old=f("old_front_full","old_frontend","full")
 req(f("new_front_full","frontend","full")==old,"full effects frontend exact old parity")
 req(o("old_obj_full","old_object",old)==o("new_obj_full","object",old),"full effects object exact old parity")
 # Cross-module narrow effect imports, exact required effects per operation and call.
 f("old_front_import10","old_frontend","caller",False)
 caller=f("new_front_import10","frontend","caller")
 o("old_obj_import10","old_object",caller,False)
 call_obj=o("new_obj_import10","object",caller)
 for case in ("no_read","no_trap","caller_missing_effect","public_narrow","bad_import_bit"):
  item=manifest["fixtures"][case]
  raw=(out/(case+".packet")).read_bytes()
  o("new_obj_"+case,"object",raw,False)
 for case in ("import_unknown","import_duplicate"):
  f("new_front_"+case,"frontend",case,False)
 # A type/effect forged import can emit but exact original linker must refuse mismatch.
 mismatch=f("new_front_import14","frontend","caller_import14")
 bad=o("new_obj_import14","object",mismatch)
 def symbols(obj):
  table=struct.unpack_from("<Q",obj,40)[0]
  sym=strings=None
  for i in (2,3):
   row=struct.unpack_from("<IIQQQQIIQQ",obj,table+i*64)
   if i==2:sym=obj[row[4]:row[4]+row[5]]
   else:strings=obj[row[4]:row[4]+row[5]]
  rows=[]
  for at in range(0,len(sym),24):
   name,info,vis,section,value,size=struct.unpack_from("<IBBHQQ",sym,at)
   n=strings[name:strings.index(b"\0",name)]
   rows.append((n.hex(),section))
  return rows
 gs,cs,bs=map(symbols,(get,call_obj,bad))
 defined={n for n,section in gs if section==1 and b"e0a" in bytes.fromhex(n)}
 imported={n for n,section in cs if section==0 and b"e0a" in bytes.fromhex(n)}
 forged={n for n,section in bs if section==0 and b"e0e" in bytes.fromhex(n)}
 req(len(defined)==len(imported)==len(forged)==1 and defined==imported and not defined&forged,"exact complete ELF effect namespace binding")
 rows.append({"case":"effect_typed_symbol_exact","definition":next(iter(defined)),"import":next(iter(imported)),"forged_import":next(iter(forged)),"unchanged_linker_source_compares_full_name":True,"native_linker_execution":False})
 print(json.dumps({"status":"PRIVATE_DIRECT_EFFECT_PAIR_DIAGNOSTIC_PASS","rows":rows,"artifacts":manifest["artifacts"],"target_execution":False,"G3_execution":False},sort_keys=True))
def parent(root,auth,out):
 root=root.resolve(strict=True);auth=auth.resolve(strict=True);out=out.resolve();out.mkdir(mode=0o700)
 sys.path.insert(0,str(root));sys.path.insert(0,str(root/"experiments/hia_compiler_modules_v5"))
 from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_native import emit_program_machine,compile_program_machine
 from hepta.hia_json_preflight_native import MAX_NODES,MAX_DEPTH
 from hepta.hia_json_decode_native import arena_sizes
 from tools.hia_selfhost_process_owner import run_owned
 from experiments.hia_word64_consumers.word64_pipeline import expected_packet
 import native_transport_v5 as transport
 meta=json.loads((auth/"sources.json").read_bytes());pins={}
 for role in ("old_frontend","frontend","old_object","object"):
  src=(auth/(role+".hepta")) if role!="linker" else root/"experiments/hia_compiler_modules_v5/sources/compiler_module_v5_linker.hepta"
  raw=src.read_bytes()
  if role!="linker":req(digest(raw)==meta["original_sources" if role.startswith("old_") else "candidate_sources"][role.removeprefix("old_")],"exact complete source pin")
  prog=assemble_program(raw)
  cap=LIMIT
  image=emit_program_machine(prog,foreign_buffer_exports=(("f0",cap),))
  save(out/(role+".o"),image.object_bytes)
  path=out/(role+".so");compile_program_machine(image,program=prog,output=path,kind="shared",linker="ld",timeout_seconds=60)
  pins[role]=digest(path.read_bytes());print(json.dumps({"phase":"DIRECT_OWNER_BUILT","role":role,"source_sha256":digest(raw),"artifact_sha256":pins[role]}),flush=True)
 fixtures={}
 here=Path(__file__).resolve().parent
 retained=json.loads((here/"observed-word64-first.wire.json").read_bytes())
 req(digest(wire(retained))=="e420c687b7f0610c07b449c34ae2a25d1c070cf2e848654fadd324a31d33fcfb","exact original observed source wire")
 def add(name,value,public=False,make_packet=True,raw_packet=None):
  raw=wire(value);save(out/(name+".wire.json"),raw)
  work,key=arena_sizes(len(raw),MAX_NODES,MAX_DEPTH)
  packet=raw_packet if raw_packet is not None else expected_packet(raw,transport.MAGIC) if make_packet else None
  if packet is not None:save(out/(name+".packet"),packet)
  fixtures[name]={"wire_sha256":digest(raw),"packet_sha256":digest(packet) if packet else None,"work":work,"output":max(key,LIMIT),"public":int(public)}
 add("retained",retained)
 req((out/"retained.packet").read_bytes()==(here/"observed-word64-first.packet").read_bytes(),"exact original actual packet")
 full=copy.deepcopy(retained);full["core"]["functions"][0]["effects"]=["read","write","trap"];add("full",full)
 for name,effects in (("no_read",["trap"]),("no_trap",["read"])):
  case=copy.deepcopy(retained);case["core"]["functions"][0]["effects"]=effects;add(name,case)
 def param(name,typ):return {"name":name,"type":typ}
 caller={"schema":retained["schema"],"core":{"schema":retained["core"]["schema"],"module":"effect_pair_caller","exports":["f0"],"functions":[{"name":"f0","params":[param("input","readbuf"),param("out","mutbuf"),param("work","mutbuf")],"returns":["u32"],"effects":["read","write","trap"],"entry":"entry","blocks":[{"id":"entry","params":[param("input","readbuf"),param("out","mutbuf"),param("work","mutbuf")],"ops":[{"op":"const","args":[],"out":[param("begin","usize")],"attrs":{"value":0}},{"op":"call","args":["input","begin"],"out":[param("got","u64")],"attrs":{"function":"get"}},{"op":"int.cast","args":["got"],"out":[param("result","u32")],"attrs":{"mode":"wrap"}}],"term":{"op":"ret","values":["result"]}}]}]},"imports":[{"alias":"get","module":retained["core"]["module"],"symbol":"get","params":["readbuf","usize"],"returns":["u64"],"effects":["read","trap"]}],"exports":[{"local":"f0","symbol":"f0"}]}
 add("caller",caller,True)
 bad=copy.deepcopy(caller);bad["core"]["functions"][0]["effects"]=["write","trap"];add("caller_missing_effect",bad,True)
 bad=copy.deepcopy(caller);bad["core"]["functions"][0]["effects"]=["read","trap"];add("public_narrow",bad,True)
 bad=copy.deepcopy(caller);bad["imports"][0]["effects"]=["read","write","trap"];add("caller_import14",bad,True)
 raw=bytearray((out/"caller.packet").read_bytes());struct.pack_into("<Q",raw,64+len(caller["core"]["module"])+168,11);add("bad_import_bit",caller,True,raw_packet=bytes(raw))
 for name,effects in (("import_unknown",["read","alloc"]),("import_duplicate",["read","read"])):
  bad=copy.deepcopy(caller);bad["imports"][0]["effects"]=effects;add(name,bad,True,False)
 manifest={"fixtures":fixtures,"artifacts":pins,"nodes":MAX_NODES,"depth":MAX_DEPTH,"entry_symbol":transport.public_entry_symbol("f0").hex(),"link_magic":transport.LINK_MAGIC}
 save(out/"request.json",wire(manifest))
 owner=run_owned([sys.executable,"-I","-B",str(Path(__file__).resolve()),"--child",str(out)],cwd=out,env={"PATH":os.defpath,"PYTHONDONTWRITEBYTECODE":"1"},stdout_path=out/"native.stdout",stderr_path=out/"native.stderr",receipt_path=out/"native-owner.json",qualification_seconds=20,cleanup_seconds=3)
 req(owner["status"]=="OWNED_PROCESS_COMPLETED" and owner["returncode"]==0 and not owner["timed_out"] and owner["cleanup"]["complete"],"actual finite Direct producer observation failed; see retained child")
 report=json.loads((out/"native.stdout").read_bytes());req(report["status"]=="PRIVATE_DIRECT_EFFECT_PAIR_DIAGNOSTIC_PASS","actual full child report")
 report["owner_sha256"]=digest((out/"native-owner.json").read_bytes());report["author_metadata"]=meta
 # Original full byte-level linker descriptor independently admitted.
 report["native_linker_execution"]=False
 save(out/"report.json",wire(report)+b"\n");print(json.dumps({"status":report["status"],"actual_native_calls":sum("role" in r for r in report["rows"]),"report_sha256":digest((out/"report.json").read_bytes()),"native_linker_execution":False},sort_keys=True))
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--compiler-root",type=Path);p.add_argument("--authored",type=Path);p.add_argument("--output",type=Path);p.add_argument("--child",type=Path);a=p.parse_args()
 if a.child:child(a.child)
 else:parent(a.compiler_root,a.authored,a.output)
