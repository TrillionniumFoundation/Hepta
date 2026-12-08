"""Actual Darwin HIA executable packing and successor bootstrap observation."""
from pathlib import Path
import hashlib,importlib.util,json,os,platform,struct,subprocess,tarfile,time
BASE=Path("/Users/qianqi/hia-aarch64-compact-24a982-20261207")
OUT=BASE/"native-executable-v1"
ARCHIVE=BASE/"native-executable-source-v1.tar.gz"
OLD=BASE/"native-v1"
OWNER=Path("/Users/qianqi/hia-aarch64-fixedpoint-24a982-20261207/current-macho-b3ec/native-v1")
CAP=1048576
pin=lambda raw:{"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def put(path,value):
 raw=(json.dumps(value,sort_keys=True,indent=2)+"\n").encode()
 with path.open("xb") as stream:stream.write(raw)
 return pin(raw)
def expected_object(code):
 aligned=(len(code)+7)&~7
 return (struct.pack("<8I",0xfeedfacf,0x0100000c,0,1,2,176,0,0)
 +struct.pack("<II16sQQQQiiII",25,152,b"",0,len(code),208,len(code),7,7,1,0)
 +struct.pack("<16s16sQQ8I",b"__text",b"__TEXT",0,len(code),208,4,0,0,0x80000400,0,0,0)
 +struct.pack("<6I",2,24,208+aligned,1,224+aligned,16)+code+bytes(aligned-len(code))
 +struct.pack("<IBBHQ",1,15,1,0,0)+b"\0_hia_entry\0"+bytes(4))
assert platform.system()=="Darwin" and platform.machine()=="arm64"
assert pin(ARCHIVE.read_bytes())=={"bytes":72624,"sha256":"0bb355e49f84bbb7c509acf45db5084851716d6972c6d253cf3a32eb7b25844c"}
os.umask(0o022);OUT.mkdir();INPUTS=OUT/"inputs";INPUTS.mkdir()
with tarfile.open(ARCHIVE,"r:gz") as tar:
 members=tar.getmembers();assert len(members)==10 and len({m.name for m in members})==10
 assert sum(m.size for m in members)<4<<20
 for member in members:
  assert member.isfile() and Path(member.name).name==member.name and member.size<2<<20
  raw=tar.extractfile(member).read();assert len(raw)==member.size
  with (INPUTS/member.name).open("xb") as stream:stream.write(raw)
source_json=(INPUTS/"SOURCE.json").read_bytes();source=json.loads(source_json)
assert source["head"]=="3e9fd3dc483d198d430cccd18eaf4f9e70ef7d28" and source["tree"]=="11ab96056420e27a106f28c8aa3b61e67daea638"
complete={}
for name,row in source["files"].items():
 raw=(INPUTS/row["filename"]).read_bytes();assert pin(raw)=={k:row[k] for k in ("bytes","sha256")};complete[name]=raw
author=json.loads(complete["authoring/aarch64_darwin_executable/author.json"])
hia=complete["examples/hia_bootstrap/darwin_compact_executable.hepta"]
assert pin(hia)==author["source"]=={"bytes":65189,"sha256":"9c75fec77deb17d2fd0d6d2c23be6d2b13294d2300a4557cd1d2f056c1e11947"}
assert author["counts"]=={"functions":10,"blocks":95,"operations":1304}
assert author["relation"]["cli"]["whole_original_function_inverse_exact"] and author["relation"]["sha"]["complete_original_ast_inverse_exact"]
ns={"struct":struct,"WIRE_LIMIT":CAP+32,"OUTPUT_OFFSET":CAP+32+4096,"IMAGE_BYTES":CAP,"ARENA_OFFSET":2*CAP+32+4096,"WORKSPACE_BYTES":CAP,"MAPPING_BYTES":3*CAP+32+4096}
exec(compile(author["relation"]["cli"]["derived_function"],"<captured-complete-cli-oracle>","exec"),ns)
stub,holes,assembly=ns["darwin_template"]();assert assembly==author["relation"]["assembly"]
stub=bytearray(stub);struct.pack_into("<I",stub,holes["image"],0x94000000|((len(stub)-holes["image"])//4));stub=bytes(stub)
assert pin(stub)==author["relation"]["template"]==author["relation"]["cli"]["patched_code"]
reference_path=INPUTS/source["files"]["authoring/aarch64_darwin_executable/reference.py"]["filename"]
spec=importlib.util.spec_from_file_location("independent_darwin_reference",reference_path);reference=importlib.util.module_from_spec(spec);spec.loader.exec_module(reference)
old_raw=(OLD/"OBSERVATION.json").read_bytes()
assert pin(old_raw)=={"bytes":67473,"sha256":"bfb3b736fa40ba74020e405e28649e6297376e4286cd99d2fee31528e9e60401"}
old=json.loads(old_raw);assert old["status"]=="PASS" and old["original_one_mib_profile_qualified"]
compiler=OLD/"B1/compiler";assert pin(compiler.read_bytes())==old["B1"]["executable"]
csource=(OLD/"inputs/compact-source.hepta").read_bytes()
assert pin(csource)=={"bytes":475855,"sha256":"4926f9b3b2648c591e24264b6ab5359e8c2c5b45ee62ab13f6e78bc947d3fffe"}
cflat=(OLD/"B2.flat").read_bytes();assert pin(cflat)==old["three_generation_image"]
observer=OLD/"inputs/darwin_compact_compiler_observer.c";assert pin(observer.read_bytes())==old["compiler_observer"]
owner=OWNER/"darwin-hia-observer";assert pin(owner.read_bytes())==old["external_macho_executable"]
owner_report=(OWNER/"QUALIFICATION.json").read_bytes();assert pin(owner_report)==old["external_macho_component_report"]
old_link=(OWNER/"link.stderr").read_bytes();old_object=str(OWNER/"inputs/macho-owner.o").encode()
assert old_link==b"ld: warning: no platform load command found in '"+old_object+b"', assuming: macOS\n"
report={"schema":"hepta.hia.darwin-native-executable-bootstrap.v1","status":"running","source_head":source["head"],"source_tree":source["tree"],"source_inputs":source["files"],"source_archive":pin(ARCHIVE.read_bytes()),"qualified_compact_report":pin(old_raw),"seed_compiler":pin(compiler.read_bytes()),"seed_object_owner":pin(owner.read_bytes()),"rows":[],"native_executable_linker_qualified":False,"darwin_cold_qualified":False,"public_export_abi_qualified":False,"installation_qualified":False,"whole_delivery_qualified":False}
start=time.monotonic()
def save():(OUT/"OBSERVATION.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
def invoke(label,argv,*,input=None,timeout=20,code=0,stderr=b""):
 folder=OUT/label;folder.mkdir()
 if input is not None:
  with (folder/"stdin").open("xb") as stream:stream.write(input)
 started=time.monotonic()
 try:r=subprocess.run(argv,input=input,capture_output=True,timeout=timeout)
 except subprocess.TimeoutExpired as exc:
  (folder/"stdout").write_bytes(exc.stdout or b"");(folder/"stderr").write_bytes(exc.stderr or b"")
  put(folder/"process.json",{"argv":argv,"timeout_seconds":timeout,"status":"timed_out"});raise
 (folder/"stdout").write_bytes(r.stdout);(folder/"stderr").write_bytes(r.stderr)
 row={"label":label,"argv":argv,"timeout_seconds":timeout,"returncode":r.returncode,"elapsed_seconds":time.monotonic()-started,"stdout":pin(r.stdout),"stderr":pin(r.stderr)}
 if input is not None:row["stdin"]=pin(input)
 put(folder/"process.json",row);report["rows"].append(row);save()
 assert r.returncode==code and r.stderr==stderr,row
 return r
def entry(label,exe,raw,capacity=CAP,worksize=CAP):
 folder=OUT/(label+"-buffers");folder.mkdir();src=folder/"input";src.write_bytes(raw)
 dst=folder/"output";work=folder/"workspace";before=exe.read_bytes()
 r=invoke(label,[str(exe),str(src),str(dst),str(capacity),str(worksize),str(work)])
 receipt=json.loads(r.stdout)
 assert receipt["profile"]=="hepta.hia.aarch64-darwin-compact-compiler-observer.v1"
 assert receipt["source_unchanged"] and receipt["boundary_canaries_unchanged"]
 assert receipt["cpu_seconds"]==10 and receipt["file_bytes"]==16777216 and receipt["descriptors"]==32 and receipt["core_bytes"]==0
 assert receipt["darwin_address_limit_claimed"] is False
 output=dst.read_bytes();workspace=work.read_bytes()
 assert len(output)==capacity and len(workspace)==worksize and src.read_bytes()==raw and exe.read_bytes()==before
 put(folder/"RECEIPT.json",{"receipt":receipt,"source":pin(raw),"complete_output":pin(output),"complete_workspace":pin(workspace),"executable":pin(before)})
 return receipt["return_u64"],output,workspace
def pack_frame(code):return struct.pack("<4Q",int.from_bytes(b"HMACH1M1","little"),len(code),0,3)+code
def oracle(code):return reference.envelope(stub+code)[0]
def executable(name,raw):
 path=OUT/name
 with path.open("xb") as stream:stream.write(raw)
 path.chmod(0o500)
 invoke(name+"-codesign",["/usr/bin/codesign","--verify","--strict",str(path)],timeout=30)
 assert path.read_bytes()==raw
 return path
def standalone(label,exe,raw,expected):
 before=exe.read_bytes();r=invoke(label,[str(exe)],input=raw)
 assert r.stdout==expected and exe.read_bytes()==before,(label,pin(r.stdout),pin(expected))
 return r.stdout
save()
try:
 size,pfull,pwork=entry("qualified-compiler-build-P1",compiler,hia)
 assert 0<size<CAP and size%4==0 and pfull[size:]==b"\xa5"*(CAP-size)
 pflat=pfull[:size];(OUT/"P1.flat").write_bytes(pflat)
 folder=OUT/"seed-link";folder.mkdir();request=folder/"input.bin";request.write_bytes(struct.pack("<4Q",int.from_bytes(b"HIAMAC01","little"),len(pflat),0,1)+pflat)
 obj=folder/"packer.o";expected=expected_object(pflat)
 r=invoke("seed-object-owner",[str(owner),str(request),str(obj),str(len(expected)),"0"])
 receipt=json.loads(r.stdout)
 assert receipt["return_u64"]==len(expected) and receipt["source_unchanged"] and receipt["workspace_unchanged"] and receipt["boundary_canaries_unchanged"] and obj.read_bytes()==expected
 pexe=folder/"packer";link_stderr=old_link.replace(old_object,str(obj).encode())
 invoke("seed-system-link",["/usr/bin/xcrun","clang","-std=c11","-O2","-Wall","-Wextra","-Werror",str(observer),str(obj),"-o",str(pexe)],timeout=30,stderr=link_stderr)
 invoke("seed-codesign-verify",["/usr/bin/codesign","--verify","--strict",str(pexe)],timeout=30)
 report["seed_link"]={"flat":pin(pflat),"object":pin(expected),"executable":pin(pexe.read_bytes()),"only_seed_uses_system_linker":True};save()
 for label,code in (("minimal",struct.pack("<I",0xd65f03c0)),("compiler",cflat),("packer",pflat)):
  expected=oracle(code);returned,full,work=entry("native-pack-"+label,pexe,pack_frame(code))
  (OUT/(label+".expected")).write_bytes(expected)
  assert returned==len(expected) and full==expected+b"\xa5"*(CAP-len(expected)),(label,returned,len(expected),pin(full),pin(expected))
  (OUT/(label+".native")).write_bytes(full[:returned])
 c1=executable("compiler-C1",(OUT/"compiler.native").read_bytes())
 p1=executable("packer-P1",(OUT/"packer.native").read_bytes())
 c2=standalone("C1-compile-C2",c1,csource,cflat)
 p2=standalone("C1-compile-P2",c1,hia,pflat)
 c2exe=standalone("P1-link-C2",p1,pack_frame(c2),oracle(c2))
 p2exe=standalone("P1-link-P2",p1,pack_frame(p2),oracle(p2))
 c2path=executable("compiler-C2",c2exe);p2path=executable("packer-P2",p2exe)
 standalone("C2-compile-C3",c2path,csource,cflat)
 standalone("C2-compile-P3",c2path,hia,pflat)
 c3exe=standalone("P2-link-C3",p2path,pack_frame(cflat),c2exe)
 p3exe=standalone("P2-link-P3",p2path,pack_frame(pflat),p2exe)
 assert c1.read_bytes()==c2exe==c3exe and p1.read_bytes()==p2exe==p3exe
 negative=[]
 good=pack_frame(struct.pack("<I",0xd65f03c0))
 cases=[("empty",b"",CAP,CAP,4294967295),("short-header",good[:31],CAP,CAP,4294967295),("wrong-magic",b"X"+good[1:],CAP,CAP,4294967295),("extra-input",good+b"X",CAP,CAP,4294967295),("bad-entry",good[:16]+struct.pack("<Q",1)+good[24:],CAP,CAP,4294967295),("bad-profile",good[:24]+struct.pack("<Q",2)+good[32:],CAP,CAP,4294967295),("zero-output",good,0,CAP,4294967294),("short-output",good,32768,CAP,4294967294),("zero-workspace",good,CAP,0,4294967293),("short-workspace",good,CAP,1087,4294967293)]
 for label,raw,cap,worksize,code in cases:
  result,full,work=entry("reject-"+label,pexe,raw,cap,worksize)
  assert result==code and full==b"\xa5"*cap,(label,result,code)
  negative.append({"name":label,"return_u64":result,"complete_output_unchanged":True})
 for label,exe,raw,code,args in (("compiler-empty",c2path,b"",2,[]),("compiler-usage",c2path,b"",64,["extra"]),("packer-empty",p2path,b"",2,[]),("packer-usage",p2path,b"",64,["extra"]),("compiler-wire-overflow",c2path,b"X"*(CAP+33),3,[]),("packer-wire-overflow",p2path,b"X"*(CAP+33),3,[])):
  r=invoke("standalone-reject-"+label,[str(exe),*args],input=raw,code=code)
  assert r.stdout==b""
 assert pin(compiler.read_bytes())==old["B1"]["executable"] and pin(owner.read_bytes())==old["external_macho_executable"]
 for name,raw in complete.items():assert (INPUTS/source["files"][name]["filename"]).read_bytes()==raw
 report.update(status="PASS",native_executable_linker_qualified=True,native_executable_linker_scope="import-free flat borrowed-buffer code and original one-MiB compact stdin/stdout compiler/packer; all successor executable bytes and page signatures produced by HIA",compiler_flat=pin(cflat),packer_flat=pin(pflat),compiler_executable=pin(c2exe),packer_executable=pin(p2exe),compiler_three_generation_bytes_equal=True,packer_three_generation_bytes_equal=True,all_successor_bytes_produced_by_HIA=True,external_codesign_used_for_validation_only=True,external_linker_used_for_seed_only=True,negative_cases=negative,elapsed_seconds=time.monotonic()-start)
except BaseException as exc:
 report.update(status="FAIL",error=repr(exc),elapsed_seconds=time.monotonic()-start);save();raise
save()
print(json.dumps({"status":report["status"],"compiler":report["compiler_executable"],"packer":report["packer_executable"],"rows":len(report["rows"]),"elapsed_seconds":report["elapsed_seconds"],"report":pin((OUT/"OBSERVATION.json").read_bytes()),"whole_delivery_qualified":False}),flush=True)
