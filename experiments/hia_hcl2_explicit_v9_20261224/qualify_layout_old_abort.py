"""Isolated original HCL2 failing-source fixtures; no target object execution."""
from pathlib import Path
import ctypes,hashlib,json,struct,sys
ROOT=Path(sys.argv[1]).resolve(strict=True);PRIOR=Path(sys.argv[2]).resolve(strict=True)
sys.path.insert(0,str(ROOT));HERE=Path(__file__).resolve().parent
from hepta.hia_agent_runner import _sealed_native_functions
from hepta.hia_native_byte_abi import PROFILE
from hepta.hia_core_loan_module_object_native import module_packet,LIMIT
def sha(b):return hashlib.sha256(b).hexdigest()
mode=sys.argv[3];d=json.loads((HERE/"derivation.json").read_bytes());old=json.loads((HERE/"producer-observation.json").read_bytes())
if mode=="max-export":
 slot=130;value=(1<<64)-1;name="literal_fixture";im=[];tail=f"  ret(v{slot})\\nend\\n"
elif mode=="import":
 slot=2;value=42;name="caller";im=[("remote","other","echo",[1],1,0)];tail=f'  v200:u64 = call(v{slot}) {{"function":"remote"}}\\n  ret(v200)\\nend\\n'
else:raise ValueError("exact fixture required")
text=f"hia-asm.v1 hepta.hia.program.v9 {name}\\nfn run() -> (u64) effects() entry(b0)\\nblock b0()\\n"
text+='  v0:u64 = const() {"value":1}\\n'
for i in range(1,slot):text+=f"  v{i}:u64 = int.add.wrap(v0,v0)\\n"
text+=f'  v{slot}:u64 = const() {{"value":{value}}}\\n'+tail
source=text.replace("\\n","\n").encode();wire=module_packet(name,source,im,[("run","run")]);wire=struct.pack("<QQ",d["new_frame_magic"],2)+wire[16:]
data=(PRIOR/"new-hcl2-producer.so").read_bytes();assert sha(data)==old["new"]["linked"]
sig={"f0":{"params":["readbuf","mutbuf","mutbuf"],"returns":["u32"],"abi":PROFILE,"max_buffer_bytes":LIMIT}}
with _sealed_native_functions(data,sig) as fs:
 guard=b"\x8d"*32;values=[wire,b"\xa5"*LIMIT,bytes(LIMIT)]
 buffers=[ctypes.create_string_buffer(guard+x+guard,len(x)+64) for x in values]
 args=[v for b,x in zip(buffers,values) for v in (ctypes.addressof(b)+32,len(x))]
 print(json.dumps({"mode":mode,"producer_linked_sha256":sha(data),"source_sha256":sha(source),"packet_sha256":sha(wire),"about_to_enter":True}),flush=True)
 raw=int(fs["f0"](*args))
 print(json.dumps({"mode":mode,"returned":raw,"output_sha256":sha(buffers[1].raw[32:-32])}),flush=True)
