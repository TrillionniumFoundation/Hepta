"""Qualify the private cold SHA compiler with the complete original native controls.

All original 475 independent numeric-slot cases, 13 refusals and five partial
write traps are retained. Ninety-six additional scalar cases exercise liveness,
cache invalidation, branches and calls. B1 comes from the original independent
v1 root and B2/B3 must match completely. The unchanged original SHA qualifier
then compares all input/output/state bytes, aliases and refusal guards.
This finite component gate does not qualify a complete cold replay.
"""
from pathlib import Path
import sys,ast,json,hashlib,struct,random,time,ctypes,os,signal,mmap,resource
from itertools import product
from collections import Counter
sys.dont_write_bytecode=True
import argparse
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--bootstrap",required=True,type=Path)
parser.add_argument("--output",required=True,type=Path)
args=parser.parse_args()
source=Path(__file__).resolve().parents[1]
out=args.output.resolve()
if out.is_relative_to(source):
 raise ValueError("qualification output must be outside source")
out.mkdir(mode=0o700)
sys.path.insert(0,str(source))
from tools.hia_native_cold_preseed import Builder as Seeds
seeds=Seeds(source,out/"construction",args.bootstrap)
sys.path.insert(0,str(source))
from tools.qualify_hia_seed_cold_backend import Wire,fixture,call,MASK
from hepta.hia_json_preflight_native import NativeHiaJsonImage
sha=lambda b:hashlib.sha256(b).hexdigest()
old=seeds.flat("seed_cold_endian_shift_backend","v1")
b1=seeds.flat("seed_cold_sha_backend","v1")
projected=list(seeds.calls.glob("*-seed_cold_sha_backend-project.stdout.bin"))
assert len(projected)==1
wire=projected[0].read_bytes()
def image(raw):return NativeHiaJsonImage(raw,sha(raw))
def compile_flat(native,packet):
 observed=call(native,packet,b"\xa5"*(1<<20),b"\x6d"*(1<<20))
 assert 0<observed[0]<=1<<20,observed[0]
 assert observed[2][observed[0]:]==b"\xa5"*((1<<20)-observed[0])
 return observed[2][:observed[0]]
original=image(old);first=image(b1)
b2=compile_flat(first,wire);second=image(b2);b3=compile_flat(second,wire);assert b2==b3
for label,raw in (("parent",old),("B1",b1),("B2",b2),("B3",b3)):(out/(label+".flat")).write_bytes(raw)
print("PRIVATE_BACKEND_NATIVE_FIXEDPOINT",json.dumps({"B1":sha(b1),"B2":sha(b2),"B3":sha(b3),"B1_bytes":len(b1),"B2_bytes":len(b2)}),flush=True)
qualifier=source/"tools/qualify_hia_seed_cold_backend.py";raw=qualifier.read_bytes();tree=ast.parse(raw)
main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="main");inside=next(n for n in main.body if isinstance(n,ast.Try)).body
start=next(i for i,n in enumerate(inside)if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=="rng")
end=next(i for i,n in enumerate(inside)if isinstance(n,ast.For) and ast.unparse(n.target)=="profile")
case_source=ast.Module(body=inside[start:end],type_ignores=[]);scope={"random":random,"product":product,"fixture":fixture,"MASK":MASK}
exec(compile(ast.fix_missing_locations(case_source),str(qualifier),"exec"),scope);cases=scope["cases"];original_count=len(cases)
# Added source-independent numeric-slot programs explicitly exercise scalar
# caching, later edge reads, aliasing definitions, calls, and conditional kills.
for truth in (0,1):
 for mode in ("same-block","edge-read","branch-read","call-read"):
  for seed in range(12):
   rng=random.Random(0xCACE1200+seed);a,b,c=[rng.getrandbits(64)for _ in range(3)]
   packet=Wire(16);packet.label("entry",function=True)
   for slot,val in ((3,a),(4,b),(5,c)):packet.constant(slot,val)
   packet.op(1,6,3,4,0,64,0,9);x=(a+b)&MASK
   packet.op(14,7,6,5,0,64,0,9);y=x^c
   packet.constant(9,7);packet.op(10,8,3,9,0,64,0,9)
   packet.constant(9,13);packet.op(9,10,3,9,0,64,0,9)
   packet.op(13,11,8,10,0,64,0,9);z=((a>>7)|(a<<13))&MASK
   if mode=="edge-read":packet.jump("after",[]);packet.label("after")
   elif mode=="branch-read":
    packet.constant(12,truth);packet.branch(12,"left","right",[],[]);packet.label("left");packet.jump("after",[]);packet.label("right");packet.jump("after",[]);packet.label("after")
   elif mode=="call-read":
    packet.call(1,list(range(12)),12);packet.returned(12);packet.label("callee",function=True)
   packet.snapshot([6,7,11],13);packet.constant(13,0xD57A);packet.returned(13)
   cases.append(("scalar-"+mode,(packet.pack(),struct.pack("<3Q",x,y,z),0xD57A)))
groups=Counter();started=time.monotonic();records=(out/"observations.jsonl").open("x")
for index,(group,(packet,expected,status)) in enumerate(cases):
 flats=[compile_flat(native,packet)for native in(original,first,second)]
 assert flats[1]==flats[2],(index,group,"B1/B2 mismatch")
 observed=[]
 for flat in(flats[0],flats[1]):
  exe=image(flat)
  got=call(exe,b"input-preserved",b"\xa5"*520,b"workspace-preserved"*32)
  wanted=(status,b"input-preserved",expected+b"\xa5"*(520-len(expected)),b"workspace-preserved"*32)
  assert got==wanted,(index,group,got[0],wanted[0])
  observed.append(got);exe._mapping.close()
 assert observed[0]==observed[1]
 groups[group]+=1;records.write(json.dumps({"index":index,"group":group,"input_sha256":sha(packet),"expected_sha256":sha(expected),"parent_flat_sha256":sha(flats[0]),"candidate_flat_sha256":sha(flats[1]),"whole_buffers_and_canaries_equal":True})+"\n")
 if index%100==0:print("PRIVATE_BACKEND_CASES",index,"/",len(cases),flush=True)
valid,_,_=fixture([11,22,33],[1,2,0]);start=struct.unpack_from("<Q",valid,64)[0]
edge=next(at for at in range(start,len(valid)-64,64)if struct.unpack_from("<Q",valid,at)[0]==36)
record=struct.unpack_from("<Q",valid,edge+8)[0];slots=struct.unpack_from("<Q",valid,record+8)[0]
changes=[(0,0),(8,2),(8,2049),(16,0),(16,65),(edge+8,1),(record,start+1),(record+8,1),(record+16,65),(slots,struct.unpack_from("<Q",valid,8)[0])]
refused=[valid[:79],valid[:-1],valid+b"\0"]
for offset,value in changes:
 bad=bytearray(valid);struct.pack_into("<Q",bad,offset,value);refused.append(bytes(bad))
for index,packet in enumerate(refused):
 observed=[call(native,packet,b"\xa5"*(1<<20),b"\x6d"*(1<<20))for native in(original,first,second)]
 assert observed[0]==observed[1]==observed[2],("refusal",index)
 assert observed[0][0]in(4294967293,4294967295) and observed[0][2]==b"\xa5"*(1<<20)
trap_wire,expected,status=fixture([11,MASK,0x123456789ABCDEF0],[2,1,0]);flats=[compile_flat(native,trap_wire)for native in(original,first)]
for extent in(0,1,7,8,23):
 for flat in flats:
  exe=image(flat);shared=mmap.mmap(-1,4096,flags=mmap.MAP_SHARED,prot=mmap.PROT_READ|mmap.PROT_WRITE);initial=random.Random(314+extent).randbytes(4096);shared[:]=initial
  buffer=(ctypes.c_char*4096).from_buffer(shared);child=os.fork()
  if child==0:
   resource.setrlimit(resource.RLIMIT_CORE,(0,0));signal.alarm(5)
   exe._entry(None,0,ctypes.byref(buffer,64),extent,None,0);os._exit(111)
  _,status=os.waitpid(child,0)
  assert os.WIFSIGNALED(status) and os.WTERMSIG(status)==signal.SIGILL
  assert shared[:]==initial[:64]+expected[:extent]+initial[64+extent:]
  del buffer;shared.close();exe._mapping.close()
records.close()
report={"passed":True,"scope":"private compiler profile with independent original full numeric-slot corpus and additional scalar liveness controls; not general public alias claim, not whole cold","original_corpus_sha256":sha(raw),"original_cases":original_count,"additional_scalar_cases":len(cases)-original_count,"cases":len(cases),"groups":dict(groups),"original_rejection_controls":len(refused),"original_trap_controls":5,"B1_from_original_v1":True,"B2_equals_B3":True,"B1_sha256":sha(b1),"B2_sha256":sha(b2),"B3_sha256":sha(b3),"source_unchanged":qualifier.read_bytes()==raw,"observations_sha256":sha((out/"observations.jsonl").read_bytes()),"elapsed_seconds":time.monotonic()-started}
(out/"qualification.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n");print("PRIVATE_BACKEND_FULL_CONTROLS_PASS",json.dumps(report),flush=True)

# The complete original SHA gate includes all retained foreign aliases, refusal
# mutations, noncanonical u64 state, padding, maximum input and concurrency.
from tools.qualify_hia_cold_sha256_stream import qualify
old_sha=seeds.flat("sha256_stream","word")
fallback=seeds.flat("cold_sha256_stream","word")
fast=seeds.flat("cold_sha256_nonalias_rolling","cold-sha")
combined=seeds.framed(seeds.tool("cold_sha256_alias_packer","word"),"qualified-private-cold-sha-alias",b"HIASHA01",[fallback,fast])
old_path=out/"original-sha.flat";new_path=out/"private-sha-dispatch.flat"
old_path.write_bytes(old_sha);new_path.write_bytes(combined)
qualify(old_path,new_path,out/"complete-original-sha")
seeds.save()
report["complete_original_sha_qualification"]="complete-original-sha/qualification.json"
report["whole_cold_qualified"]=False
report["source_and_product_inputs_unchanged"]=True
(out/"qualification.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
