"""Independent original-data check; no project or proof/target execution."""
from pathlib import Path
import hashlib,json,re,stat,struct,time
R=Path(__file__).resolve().parent
D=Path("/workspace/scratch/38b49c2e4241/platform-private-offset-001")
def pin(b):return {"bytes":len(b),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest(),"sha256":hashlib.sha256(b).hexdigest()}
def stamp(p):
 s=p.lstat();assert stat.S_ISREG(s.st_mode)
 return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def match(b,r):return all(pin(b)[k]==r[k] for k in ("bytes","git_blob","sha256"))
start=time.monotonic_ns()
rb=(D/"attempt001/RESULT.json").read_bytes(); r=json.loads(rb)
cb=(D/"controls001/RESULT.json").read_bytes(); c=json.loads(cb)
assert r["status"]=="PASS" and r["read_inputs"]==24 and not r["errors"]
assert r["before"]==r["after"] and c["before"]==c["after"]
assert r["source_function_to_private_offset_checked_under_emitter_contract"]
assert not r["source_function_to_private_offset_proved"] and not r["unconditional_compiler_refinement_proved"]
assert c["status"]=="PASS" and c["tests"]==12 and c["skips"]==c["failures"]==c["errors"]==0
src=(D/"check_private_successor.py").read_bytes(); ctl=(D/"run_data_controls.py").read_bytes()
assert pin(src)["git_blob"]=="af55d21620585ac7136028e48c97b7ca1601925e"
assert pin(ctl)["git_blob"]=="fdc7af8b33f78312dc321d76838245de75163e87"
captured={}
for name,row in c["before"].items():
 b=(D/name).read_bytes();assert match(b,row) and stamp(D/name)==row["physical"]
 captured[name]=(b,stamp(D/name))
def body(name):return captured["recovered/actual/inline8724/"+name][0]
packet=body("02-frontend1/output.bin"); obj=body("04-object1/output.bin"); elf=body("06-inspect/linked-image.elf")
h=struct.unpack_from("<8Q",packet)
assert h[0]==int.from_bytes(b"HIACPC01","little") and h[1]==1 and h[3]==0 and h[6]==h[7]==0
at=64; module=packet[at:at+h[2]].decode();at+=h[2]; exports=[]
for _ in range(h[4]):
 a,b=struct.unpack_from("<2Q",packet,at);at+=16
 exports.append((packet[at:at+a].decode(),packet[at+a:at+a+b].decode()));at+=a+b
assembly=packet[at:];assert len(assembly)==h[5] and assembly==body("02-frontend1/packet-assembly.hepta")
defs=re.findall(rb"^fn (\w+)\(([^()]*)\) -> \((\w+)\) effects\(read,write,trap\) entry\((\w+)\)$",assembly,re.M)
names=[x[0].decode() for x in defs]
assert len(names)==len(set(names))==64 and names[-2:]==["f126","f127"]
assert len(exports)==52 and "f127" not in [x[0] for x in exports]
eh=struct.unpack_from("<16sHHIQQQIHHHHHH",obj)
sh=[struct.unpack_from("<IIQQQQIIQQ",obj,eh[6]+64*i) for i in range(eh[12])]
text=obj[sh[1][4]:sh[1][4]+sh[1][5]];strings=obj[sh[3][4]:sh[3][4]+sh[3][5]]
assert sh[6][5]==0 and len(text)==263382
symbols=[]
for i in range(sh[2][5]//24):
 n,info,other,section,value,size=struct.unpack_from("<IBBHQQ",obj,sh[2][4]+i*24)
 symbols.append((strings[n:strings.index(b"\0",n)],info,other,section,value,size))
codes={b"u64":1,b"usize":2,b"u32":3,b"u8":4,b"bool":5,b"readbuf":6,b"mutbuf":7}
typed={n.decode():([] if not ps else [codes[p.split(b":")[1]] for p in ps.split(b",")],codes[ret]) for n,ps,ret,e in defs}
starts={}
def set_start(n,v):
 assert 0<=v<len(text) and (n not in starts or starts[n]==v)
 starts[n]=v
for (local,alias),sym in zip(exports,symbols[2:],strict=True):
 ps,ret=typed[local]
 wanted=b".hia_budget_core_slots_v1."+f"m{len(module):04x}{module}f{len(alias):04x}{alias}p{len(ps):02x}".encode()+b"".join(f"{t:02x}".encode() for t in ps)+f"r{ret:02x}e0e".encode()
 assert sym[0]==wanted and sym[1:4]==(18,2,1) and sym[5]>0
 i=names.index(local);set_start(local,sym[4])
 if i+1<len(names):set_start(names[i+1],sym[4]+sym[5])
 else:assert sym[4]+sym[5]==len(text)
assert starts["f126"]==262898 and starts["f127"]==263155
assert len(starts)==60 and set(names)-set(starts)=={"f32","f33","f34","f116"}
ordered=[starts[n] for n in names if n in starts]
assert ordered[0]==0 and all(a<b for a,b in zip(ordered,ordered[1:]))
span=text[starts["f127"]:]
assert len(span)==227 and pin(span)["git_blob"]=="a1c23c521c0db4dfc2c2275d04a728d528c7c845"
assert elf.count(text)==1 and elf.index(text)==460192 and elf[723347:723574]==span
ph=struct.unpack_from("<16sHHIQQQIHHHHHH",elf)
assert any(t==1 and flags==5 and off<=723347 and 723574<=off+sz for t,flags,off,va,pa,sz,mem,align in [struct.unpack_from("<II6Q",elf,ph[5]+i*ph[9]) for i in range(ph[10])])
assert match(obj,r["object_pin"]) and match(elf,r["linked_elf_pin"]) and match(packet,r["packet_pin"])
assert r["actual_producer_source"]=="e3b71fa442da4b67fffe3ef33875f86c86098b13" and r["actual_packet_source"]=="00497314c77a1858587cfc55431694d509295824"
assert all((D/p).read_bytes()==b and stamp(D/p)==st for p,(b,st) in captured.items())
out={"schema":"hepta.root.private-offset-independent-readback.v1","passed":True,"elapsed_ns":time.monotonic_ns()-start,"reader_and_controls_sources_completely_reviewed":True,"reader_source":pin(src),"controls_source":pin(ctl),"original_result":pin(rb),"original_controls":pin(cb),"complete_current_inputs_checked":len(captured),"original_data_controls":12,"original_skips":0,"definitions":64,"typed_export_symbols":52,"known_starts":60,"unresolved":["f32","f33","f34","f116"],"f126_start":262898,"f126_size":257,"f127_start":263155,"f127_size":227,"helper_image_offset":460192,"image_range":[723347,723574],"proved_code":pin(span),"helper_relocations":0,"mapping_checked_under_pinned_emitter_contract":True,"full_emitter_semantics_formally_proved":False,"proof_premises_retained":True,"new_hia_or_lean_or_machine_code_calls":0,"new_original_data_controls_run":0,"normal_or_cold_qualification_granted":False,"remaining_trust":r["remaining_trust"]}
p=R/"PRIVATE_OFFSET_ROOT_REVIEW.json";assert not p.exists()
p.write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")
print(json.dumps(out))

