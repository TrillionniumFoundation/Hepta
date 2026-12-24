"""Actual Direct-built distinct HCL2 native linker and linked callable targets.

The linker has the original 16MiB scratch contract, NOT the public Direct
borrowed-byte 1MiB wrapper. Expose only its real internal slot entry through
symbol visibility on a disposable object; never change the public ABI or code.
"""
from pathlib import Path
from contextlib import contextmanager
import ctypes,_ctypes,hashlib,json,os,random,struct,subprocess,sys
ROOT=Path(sys.argv[1]).resolve(strict=True); PRODUCER=Path(sys.argv[2]).resolve(strict=True)
OUT=Path(sys.argv[3]).resolve();OUT.mkdir(exist_ok=False)
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_core_loan_module_object_native import typed_symbol
from hepta.hia_core_loan_module_linker_native import linked_descriptor
LIMIT=8<<20;WORK=16<<20;INVALID=0xffffffff;SHORT=0xfffffffe
der=json.loads((HERE/"linker-derivation.json").read_bytes())
prior=json.loads((HERE/"producer-observation.json").read_bytes())
def sha(x):return hashlib.sha256(x).hexdigest()
def run(argv):
 a=subprocess.run(argv,capture_output=True,timeout=120,check=True)
 return {"argv":list(map(str,argv)),"stdout_sha256":sha(a.stdout),"stderr_sha256":sha(a.stderr)}
def inspect(raw):
 # Independent complete object text/symbol/relocation inventory by ELF sections.
 assert raw[:16]==b"\x7fELF\x02\x01\x01"+bytes(9)
 assert struct.unpack_from("<HHI",raw,16)==(1,62,1)
 shoff=struct.unpack_from("<Q",raw,40)[0]; shents,num,names=struct.unpack_from("<HHH",raw,58)
 assert shents==64
 secs=[struct.unpack_from("<II4QII2Q",raw,shoff+i*64) for i in range(num)]
 def payload(s):return raw[s[4]:s[4]+s[5]]
 strings=payload(secs[names])
 def name(st,at):return st[at:st.index(0,at)].decode("ascii")
 snames=[name(strings,s[0]) for s in secs];text=payload(secs[snames.index(".text")])
 symtab=secs[snames.index(".symtab")];strtab=payload(secs[symtab[6]])
 symbols=[]
 for at in range(symtab[4],symtab[4]+symtab[5],24):
  n,info,other,sec,value,size=struct.unpack_from("<IBBHQQ",raw,at)
  symbols.append((name(strtab,n),info,other,sec,value,size))
 rel=[]
 for i,s in enumerate(secs):
  if s[1]==4:
   for at in range(s[4],s[4]+s[5],24):
    off,inf,add=struct.unpack_from("<QQq",raw,at)
    rel.append((snames[s[7]],off,inf&0xffffffff,add,symbols[inf>>32][0]))
 return text,symbols,sorted(rel)
def build(raw,name):
 p=assemble_program(raw);img=emit_program_machine(p)
 a=OUT/(name+".o");a.write_bytes(img.object_bytes)
 b=OUT/(name+"-fixture-global.o")
 cmd1=run(["objcopy","--globalize-symbol=__hia_native_fn_0",str(a),str(b)])
 # GNU objcopy globalizes binding but retains STV_HIDDEN. In this
 # disposable input only expose the one already-globalized slot symbol.
 bb=bytearray(b.read_bytes());shoff=struct.unpack_from("<Q",bb,40)[0];shents,num=struct.unpack_from("<HH",bb,58)
 sec=[struct.unpack_from("<II4QII2Q",bb,shoff+i*shents) for i in range(num)]
 matches=[]
 for ss in sec:
  if ss[1]!=2:continue
  st=sec[ss[6]];names=bb[st[4]:st[4]+st[5]]
  for at in range(ss[4],ss[4]+ss[5],24):
   n,inf,other,ix,va,sz=struct.unpack_from("<IBBHQQ",bb,at)
   if names[n:names.index(0,n)]==b"__hia_native_fn_0":
    assert inf>>4==1 and other==2 and ix!=0;matches.append(at+5)
 assert len(matches)==1
 prior_bytes=bytes(bb);bb[matches[0]]=0
 assert len(bb)==len(prior_bytes) and sum(a!=b for a,b in zip(bb,prior_bytes))==1
 b.write_bytes(bb)
 text1,s1,r1=inspect(a.read_bytes());text2,s2,r2=inspect(b.read_bytes());assert text1==text2 and r1==r2
 e1=next(s for s in s1 if s[0]=="__hia_native_fn_0"); e2=next(s for s in s2 if s[0]==e1[0])
 assert e1[1]>>4==0 and e2[1]>>4==1 and e1[1]&15==e2[1]&15 and e1[2]==2 and e2[2]==0 and e1[3:]==e2[3:]
 assert {s[0]:s[2:] for s in s1 if s[0]!=e1[0]}=={s[0]:s[2:] for s in s2 if s[0]!=e1[0]}
 so=OUT/(name+".so")
 cmd2=run(["cc","-shared","-nostartfiles","-Wl,-z,defs,-z,noexecstack,-z,relro,-z,now","-o",str(so),str(b)])
 linked=so.read_bytes()
 return linked,{"source":sha(raw),"core":p.sha256,"direct_object":sha(img.object_bytes),"test_visibility_object":sha(b.read_bytes()),
                "text_sha256":sha(text1),"entry_offset":e1[4],"entry_bytes":e1[5],"normalized_relocations":len(r1),
                "linked_sha256":sha(linked),"symbol_visibility_only":True,"tool_stdout_stderr":[{k:v for k,v in x.items() if k!="argv"} for x in [cmd1,cmd2]]}
@contextmanager
def loaded_linker(data):
 fd,seals=_sealed_executable(data)
 try:
  assert os.pread(fd,len(data)+1,0)==data
  dll=ctypes.CDLL("/proc/self/fd/"+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW)
  try:
   f=getattr(dll,"__hia_native_fn_0");f.argtypes=[ctypes.c_void_p,ctypes.c_void_p];f.restype=None
   verify_loaded_symbols(fd,{"__hia_native_fn_0":f})
   yield f
  finally:
   _ctypes.dlclose(dll._handle)
 finally:os.close(fd)
def invoke(f,wire,cap=LIMIT,work=WORK):
 guard=b"\xbb"*32;inputs=[wire,b"\xa5"*cap,bytes(work)]
 buffers=[ctypes.create_string_buffer(guard+x+guard,len(x)+64) for x in inputs]
 slots=(ctypes.c_uint64*6)(*[v for b,x in zip(buffers,inputs) for v in (ctypes.addressof(b)+32,len(x))])
 result=(ctypes.c_uint64*2)(0xdeadbeef,0xabcdef)
 f(slots,result);assert result[1]==0xabcdef
 status=result[0];assert status<=0xffffffff
 for b in buffers:assert b.raw[:32]==guard and b.raw[-32:]==guard
 assert buffers[0].raw[32:-32]==wire
 output=buffers[1].raw[32:-32]
 if status in (INVALID,SHORT):
  assert output==inputs[1];return {"status":status,"input_unchanged":True,"output_unchanged":True},None
 assert 512<=status<=cap and output[status:]==inputs[1][status:]
 return {"status":status,"input_unchanged":True,"output_tail_unchanged":True,"payload_sha256":sha(output[:status])},output[:status]
def packet(objects,entry,magic=None,version=2):
 return struct.pack("<4Q",der["new_callable_magic"] if magic is None else magic,len(objects),len(entry),version)+entry+b"".join(struct.pack("<Q",len(o))+o for o in objects)
def sym(m,n,p,r,e):
 return typed_symbol(m,n,p,r,e).replace(b".hia_core_loan_v1.",b".hia_core_loan_v2.",1)
def descriptor(p,pars,res,effect):
 d=struct.unpack("<32Q",p[-256:])
 assert d[0]==der["new_callable_descriptor"] and d[1]==2 and d[2]==len(p)-256
 assert d[3]==232 and d[5]==13 and d[6]==256 and d[6]<=d[4]<=d[7]-13 and d[7]<=d[2]
 assert d[8]==len(pars) and d[9]==16 and d[10]==res and d[11]==effect and tuple(d[12:12+len(pars)])==tuple(pars)
 assert not any(d[12+len(pars):28]) and d[28]==der["new_elf_flags"] and d[29]<64 and d[30]==256 and d[31]<32768
 assert struct.unpack_from("<I",p,48)[0]==der["new_elf_flags"] and p[232:234]==b"\x0f\x0b"
 return {"entry":d[4],"image_bytes":d[2],"rx_start":d[6],"rx_end":d[7],"parameters":pars,"result":res,"effects":effect}
def call_target(payload,desc,case):
 img=payload[:desc["image_bytes"]];owner=NativeHiaJsonImage(img,sha(img))
 assert ctypes.string_at(owner._image_address,len(img))==img
 f=ctypes.CFUNCTYPE(ctypes.c_uint64,ctypes.c_void_p,ctypes.c_void_p)(owner._image_address+desc["entry"])
 counter=0;rng=random.Random(20161224)
 def call(words,expected):
  nonlocal counter
  slots=(ctypes.c_uint64*len(words))(*words);ret=(ctypes.c_uint64*2)(0xdeadbeef,0x9876)
  status=f(slots,ret);assert status==0 and ret[0]==expected and ret[1]==0x9876,(status,ret[0],expected)
  assert list(slots)==list(words);counter+=1
 if case=="signed":
  for v in [0,1,2**63-1,2**63,2**64-1]+[rng.getrandbits(64) for _ in range(1024)]: call([v],v)
 elif case=="alloc":
  # Original optional allocation must refuse impossible size without trapping and drop the empty owner.
  for size in [0,1,8,4095,4096,65536,1<<20,1<<63,(1<<64)-1]:
   call([size],int(size<1<<63))
 else:
  canary=b"\x3c"*32
  for i in range(512):
   n=8+(i%57);at=(i*11)%(n-7)
   raw=bytes(rng.randrange(256) for _ in range(n));initial=b"\xa5"*n
   inp=ctypes.create_string_buffer(canary+raw+canary,len(raw)+64);out=ctypes.create_string_buffer(canary+initial+canary,len(raw)+64)
   v=int.from_bytes(raw[at:at+8],"little")
   call([ctypes.addressof(inp)+32,n,ctypes.addressof(out)+32,n,at],v)
   expected=initial[:at]+v.to_bytes(8,"big")+initial[at+8:]
   assert inp.raw==canary+raw+canary and out.raw==canary+expected+canary
 assert ctypes.string_at(owner._image_address,len(img))==img
 owner._mapping.close()
 return counter
objects={}
for label in ["signed-i64","word64-le-be","optional-allocation","typed-import"]:
 data=(PRODUCER/(label+".o")).read_bytes()
 expected=next(x["object_sha256"] for x in prior["observations"] if x["label"]=="new-"+label)
 assert sha(data)==expected;objects[label]=data
old_raw=(ROOT/"examples/hia_bootstrap/core_loan_module_linker.hepta").read_bytes();new_raw=(HERE/"core_loan_module_v9_linker.hepta").read_bytes()
assert sha(old_raw)==der["old_source_sha256"] and sha(new_raw)==der["new_source_sha256"]
old_link,old_build=build(old_raw,"old-linker");new_link,new_build=build(new_raw,"new-linker")
rows=[];calls=0
cases=[("signed",["signed-i64"],sym("signed","identity",[11],11,0),[11],11,0),
       ("word",["word64-le-be"],sym("word","copy",[6,7,2],1,14),[6,7,2],1,14),
       ("alloc",["optional-allocation"],sym("alloc","choose",[2],3,9),[2],3,9),
       ("consumer",["word64-le-be","typed-import"],sym("consumer","run",[6,7,2],1,14),[6,7,2],1,14)]
with loaded_linker(old_link) as f:
 row,p=invoke(f,packet([objects["signed-i64"]],cases[0][2]))
 assert p is None;rows.append({"label":"old-rejects-new-frame",**row})
with loaded_linker(new_link) as f:
 for label,keys,entry,pars,res,eff in cases:
  wire=packet([objects[k] for k in keys],entry)
  row,p=invoke(f,wire);rows.append({"label":label,**row})
  if p is None:
   print(json.dumps({"partial":rows,"old":old_build,"new":new_build},sort_keys=True),flush=True)
   raise RuntimeError("link refusal "+label)
  desc=descriptor(p,pars,res,eff);target=OUT/(label+".linked");target.write_bytes(p)
  n=call_target(p,desc,label);calls+=n;row["target_calls"]=n;row["descriptor"]=desc
  rows[-1]=dict(label=label,**row)
  tiny,z=invoke(f,wire,cap=16);assert z is None and tiny["status"]==SHORT;rows.append({"label":label+"-short-output",**tiny})
  short,z=invoke(f,wire,work=WORK-1);assert z is None and short["status"]==SHORT;rows.append({"label":label+"-short-workspace",**short})
 signed=objects["signed-i64"];entry=cases[0][2]
 badflags=signed[:48]+struct.pack("<I",der["old_elf_flags"])+signed[52:]
 wrongsym=sym("signed","identity",[1],11,0)
 for label,wire in [("old-frame",packet([signed],entry,magic=der["old_magic"],version=1)),
                    ("wrong-version",packet([signed],entry,version=1)),
                    ("stdio-disabled",packet([signed],entry,magic=der["new_refused_stdio_magic"])),
                    ("old-object-flags",packet([badflags],entry)),
                    ("wrong-typed-entry",packet([signed],wrongsym)),
                    ("missing-provider",packet([objects["typed-import"]],cases[-1][2])),
                    ("duplicate-provider",packet([objects["word64-le-be"],objects["word64-le-be"],objects["typed-import"]],cases[-1][2]))]:
  row,p=invoke(f,wire);assert p is None and row["status"]==INVALID
  rows.append({"label":label,**row})
report={"schema":"hepta.audit.experimental.hcl2-v9-linker-target-observation.v1","actual_native_linker_calls":len(rows),
        "actual_linked_target_calls":calls,"new_complete_linked_targets":len(cases),"old":old_build,"new":new_build,
        "observations":rows,"cold_qualified":False,"installed":False,"production_activated":False}
(OUT/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
print(json.dumps(report,sort_keys=True))
