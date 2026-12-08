"""Run every original checked ABI call against fresh native Darwin HIA code."""
from pathlib import Path
import argparse,hashlib,json,os,platform,struct,subprocess,tarfile,time,traceback
BASE=Path("/Users/qianqi/hia-aarch64-compact-24a982-20261207")
CAP=1048576
pin=lambda raw:{"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def jraw(value):return (json.dumps(value,sort_keys=True,indent=2)+"\n").encode()
def macho_text(raw,images):
 assert len(raw)>=32
 h=struct.unpack_from("<8I",raw);assert h[:4]==(0xfeedfacf,0x100000c,0,2),h
 at=32;text=None;sym=None;ordinal=0;text_ordinal=None
 for _ in range(h[4]):
  cmd,size=struct.unpack_from("<II",raw,at);assert size>=8 and size%8==0 and at+size<=32+h[5]
  if cmd==0x19:
   segment=struct.unpack_from("<II16sQQQQiiII",raw,at);assert size==72+80*segment[9]
   for i in range(segment[9]):
    ordinal+=1
    row=struct.unpack_from("<16s16sQQ8I",raw,at+72+80*i)
    if row[0].rstrip(b"\0")==b"__text" and row[1].rstrip(b"\0")==b"__TEXT":
     assert text is None and row[4]+row[3]<=len(raw) and row[3]%4==0 and row[7]==0
     text=(raw[row[4]:row[4]+row[3]],row[2],row[4]);text_ordinal=ordinal
  if cmd==2:assert sym is None;sym=struct.unpack_from("<6I",raw,at)
  at+=size
 assert at==32+h[5] and text and sym
 _,_,off,count,stroff,strsize=sym
 assert off+count*16<=len(raw) and stroff+strsize<=len(raw)
 strings=raw[stroff:stroff+strsize];symbols={}
 for i in range(count):
  index,typ,section,desc,value=struct.unpack_from("<IBBHQ",raw,off+16*i)
  assert index<len(strings)
  end=strings.find(b"\0",index);assert end>=index
  name=strings[index:end].decode("ascii")
  if name in ("actual_original","actual_changed","_main"):
   assert name not in symbols and typ&0xe==0xe and section==text_ordinal
   relative=value-text[1];assert 0<=relative<len(text[0]);symbols[name]=relative
 assert set(symbols)=={"_main","actual_original","actual_changed"}
 for name,image in zip(("actual_original","actual_changed"),images):
  assert text[0][symbols[name]:symbols[name]+len(image)]==image
 return text[0],symbols
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--archive",type=Path,required=True);p.add_argument("--archive-sha256",required=True);p.add_argument("--source-head",required=True);p.add_argument("--source-tree",required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 assert platform.system()=="Darwin" and platform.machine()=="arm64"
 archive=a.archive.read_bytes();assert pin(archive)["sha256"]==a.archive_sha256 and len(archive)<1<<20
 out=a.output;out.mkdir();inputs=out/"inputs";inputs.mkdir();os.umask(0o022)
 with tarfile.open(a.archive,"r:gz") as tar:
  members=tar.getmembers();assert len(members)==len({m.name for m in members})
  assert sum(m.size for m in members)<4<<20
  for m in members:
   assert m.isfile() and Path(m.name).name==m.name and m.size<=1<<20
   raw=tar.extractfile(m).read();assert len(raw)==m.size
   with (inputs/m.name).open("xb") as f:f.write(raw)
 source=json.loads((inputs/"SOURCE.json").read_bytes());assert (source["head"],source["tree"])==(a.source_head,a.source_tree)
 captured={}
 for name,row in source["files"].items():
  raw=(inputs/row["filename"]).read_bytes();assert pin(raw)=={k:row[k] for k in ("bytes","sha256")};captured[name]=raw
 assert captured["authoring/aarch64_darwin_abi/qualify_native.py"]==Path(__file__).read_bytes()
 relation=json.loads(captured["authoring/aarch64_darwin_abi/relation.json"])
 caller=captured["authoring/aarch64_darwin_abi/caller.S"]
 assert caller.decode()==relation["complete_derived_source"] and pin(caller)==relation["derived"]
 original=captured["tests/hia_aarch64_codegen_abi_caller.S"];assert original.decode()==relation["complete_original_source"] and pin(original)==relation["original"]
 replay=original.decode();positions=[]
 for change in relation["changes"]:
  assert replay.count(change["before"])==1;at=replay.index(change["before"]);positions.append(at);replay=replay[:at]+change["after"]+replay[at+len(change["before"]):]
 assert replay.encode()==caller
 for change,at in reversed(list(zip(relation["changes"],positions))):
  assert replay[at:at+len(change["after"])]==change["after"]
  replay=replay[:at]+change["before"]+replay[at+len(change["after"]):]
 assert replay.encode()==original
 assert relation["calls"]==2048 and relation["calls_per_image"]==1024 and relation["corruption_modes"]=={"1":10,"2":12}
 body=relation["unchanged_complete_test_body"].encode();assert pin(body)==relation["unchanged_test_body"] and original.count(body)==1 and caller.count(body)==1
 transform=captured["authoring/aarch64_darwin_abi/transform.hepta"];assert pin(transform)==relation["fixture_hia"]
 assert pin(captured["tools/build_hia_aarch64_compact_selfbootstrap.py"])==relation["fixture_builder"]
 prior_raw=(BASE/"native-executable-v1/OBSERVATION.json").read_bytes();assert pin(prior_raw)=={"bytes":32514,"sha256":"e44b3208110206e29af16e323a958815deaeec687ff9393d2b8745a16873d400"}
 prior=json.loads(prior_raw);assert prior["status"]=="PASS" and prior["native_executable_linker_qualified"]
 compiler=BASE/"native-executable-v1/compiler-C2";packer=BASE/"native-executable-v1/packer-P2"
 compiler_bytes=compiler.read_bytes();packer_bytes=packer.read_bytes()
 assert pin(compiler_bytes)==prior["compiler_executable"] and pin(packer_bytes)==prior["packer_executable"]
 compact_raw=(BASE/"native-v1/OBSERVATION.json").read_bytes();assert pin(compact_raw)=={"bytes":67473,"sha256":"bfb3b736fa40ba74020e405e28649e6297376e4286cd99d2fee31528e9e60401"}
 compact=json.loads(compact_raw);assert compact["status"]=="PASS"
 csource=(BASE/"native-v1/inputs/compact-source.hepta").read_bytes();changed=(BASE/"native-v1/inputs/encoder-D1.input.bin").read_bytes()
 change=compact["changed_encoder"]["complete_source_inverse"]
 assert pin(csource)==change["source"] and pin(changed)==change["changed_source"]
 begin=csource.index(b"\nfn "+change["wrapper"].encode()+b"(");end=csource.index(b"\nend\n",begin);section=csource[begin:end]
 assert section.count(change["before"].encode())==1
 assert changed==csource[:begin]+section.replace(change["before"].encode(),change["after"].encode())+csource[end:]
 cflat=(BASE/"native-v1/B2.flat").read_bytes();assert pin(cflat)==prior["compiler_flat"]
 profile=json.loads(captured["authoring/aarch64_darwin_executable/profile.json"])
 for sdk in profile["sdk"]:assert pin(Path(sdk["path"]).read_bytes())=={k:sdk[k] for k in ("bytes","sha256")}
 report={"schema":"hepta.hia.darwin-original-2048-abi-observation.v1","status":"running","source_head":a.source_head,"source_tree":a.source_tree,"source_files":source["files"],"archive":pin(archive),"caller_relation":pin(captured["authoring/aarch64_darwin_abi/relation.json"]),"whole_original_caller_inverse_exact":True,"original_functional_body_unchanged":True,"qualified_native_predecessor":pin(prior_raw),"original_compact_predecessor":pin(compact_raw),"processes":[],"original_2048_abi_native_calls_passed":False,"complete_literal_decode_passed":False,"general_public_export_abi_qualified":False,"full_darwin_cold_qualified":False,"installation_qualified":False,"whole_delivery_qualified":False,"darwin_limits":relation["darwin_limits"],"darwin_address_limit_claimed":False}
 start=time.monotonic()
 def save():(out/"OBSERVATION.json").write_bytes(jraw(report))
 def invoke(label,argv,raw=None,code=0,timeout=20):
  folder=out/label;folder.mkdir()
  if raw is not None:(folder/"stdin").write_bytes(raw)
  began=time.monotonic()
  try:r=subprocess.run(argv,input=raw,capture_output=True,timeout=timeout)
  except subprocess.TimeoutExpired as e:
   (folder/"stdout").write_bytes(e.stdout or b"");(folder/"stderr").write_bytes(e.stderr or b"");(folder/"process.json").write_bytes(jraw({"argv":argv,"timeout":True,"timeout_seconds":timeout}));raise
  (folder/"stdout").write_bytes(r.stdout);(folder/"stderr").write_bytes(r.stderr)
  row={"label":label,"argv":argv,"returncode":r.returncode,"expected_returncode":code,"stdout":pin(r.stdout),"stderr":pin(r.stderr),"wall_seconds":timeout,"seconds":time.monotonic()-began}
  if raw is not None:row["stdin"]=pin(raw)
  (folder/"process.json").write_bytes(jraw(row));report["processes"].append(row);save()
  assert r.returncode==code and not r.stderr,row
  return r.stdout
 def compile(label,exe,src):
  raw=invoke(label,[str(exe)],src);assert 0<len(raw)<=CAP and len(raw)%4==0
  (out/(label+".flat")).write_bytes(raw);return raw
 def pack(label,image):
  packet=struct.pack("<4Q",int.from_bytes(b"HMACH1M1","little"),len(image),0,3)+image
  raw=invoke(label+"-pack",[str(packer)],packet)
  assert 0<len(raw)<=CAP
  path=out/(label+".exe");path.write_bytes(raw);path.chmod(0o500)
  invoke(label+"-verify",["/usr/bin/codesign","--verify","--strict",str(path)],timeout=30)
  assert path.read_bytes()==raw;return path,raw
 save()
 try:
  d1=compile("D1",compiler,changed);d1exe,d1full=pack("D1",d1)
  d2=compile("D2",d1exe,changed);d2exe,d2full=pack("D2",d2)
  d3=compile("D3",d2exe,changed);assert d1!=d2==d3
  assert pin(d2)==compact["changed_encoder"]["D2"]
  r1=compile("R1",d2exe,csource);r1exe,r1full=pack("R1",r1)
  r2=compile("R2",r1exe,csource);assert r1!=cflat==r2
  ordinary=compile("original-transform",compiler,transform)
  altered=compile("changed-transform",d2exe,transform)
  comparison=bytearray(ordinary);assert struct.unpack_from("<I",comparison,8)[0]==0xD10103FF
  struct.pack_into("<I",comparison,8,0xD10143FF);assert bytes(comparison)==altered
  images=(ordinary,altered)
  for label,image in zip(("original-transform","changed-transform"),images):
   exe,raw=pack(label,image)
   assert invoke(label+"-execute",[str(exe)],bytes((0,1,254,255)))==bytes((90,91,164,165))
  report["fresh_changed_generations"]={"D1":pin(d1),"D2":pin(d2),"D3":pin(d3),"D1_differs_D2":True,"D2_equals_D3":True,"R1":pin(r1),"R2":pin(r2),"R1_differs_base":True,"R2_equals_base":True}
  report["actual_images"]={"original":pin(ordinary),"changed":pin(altered)};save()
  clang=Path(subprocess.check_output(["/usr/bin/xcrun","--find","clang"],text=True).strip())
  clang_before=pin(clang.read_bytes());report["clang"]={"path":str(clang),**clang_before}
  invoke("clang-version",[str(clang),"--version"])
  template=caller
  for label,image in zip(("original-transform","changed-transform"),images):
   path=out/(label+".flat");assert path.read_bytes()==image
   before=('"'+label+'.flat"').encode();after=('"'+str(path)+'"').encode()
   assert template.count(before)==1;template=template.replace(before,after,1)
  modes=[]
  for mode,code in ((0,0),(1,10),(2,12)):
   assembly=out/("abi%d.S"%mode);raw=("#define ABI_MODE "+str(mode)+"\n").encode()+template;assembly.write_bytes(raw)
   exe=out/("abi%d"%mode)
   invoke("assemble-link-independent-caller-%d"%mode,[str(clang),"-x","assembler-with-cpp",str(assembly),"-o",str(exe)],timeout=30)
   executable=exe.read_bytes();text,symbols=macho_text(executable,images)
   (out/("abi%d.text.bin"%mode)).write_bytes(text)
   invoke("verify-independent-caller-%d"%mode,["/usr/bin/codesign","--verify","--strict",str(exe)],timeout=30)
   observed=invoke("actual-2048-abi-%d"%mode,[str(exe)],b"",code=code)
   assert observed==(b"A64ABI1\n"+struct.pack("<Q",2048) if mode==0 else b"")
   assert exe.read_bytes()==executable and assembly.read_bytes()==raw
   modes.append({"mode":mode,"expected_returncode":code,"assembly":pin(raw),"executable":pin(executable),"complete_text":pin(text),"text_path":str(out/("abi%d.text.bin"%mode)),"embedded_images_unchanged":True,"symbols":symbols,"observed_stdout":pin(observed)})
  assert pin(clang.read_bytes())==clang_before
  assert compiler.read_bytes()==compiler_bytes and packer.read_bytes()==packer_bytes
  for name,raw in captured.items():assert (inputs/source["files"][name]["filename"]).read_bytes()==raw
  report.update(status="PASS",original_2048_abi_native_calls_passed=True,original_checked_calls=2048,original_negative_controls=2,modes=modes,retained_checked_state=relation["checked_state"],target_hia_images_never_changed_by_host=True,host_assembler_and_linker_scope="independent ABI test caller only",elapsed_seconds=time.monotonic()-start)
 except BaseException:
  report.update(status="FAIL",error=traceback.format_exc(),elapsed_seconds=time.monotonic()-start);save();raise
 save()
 print(json.dumps({"status":"PASS","calls":2048,"negative_controls":2,"processes":len(report["processes"]),"elapsed_seconds":report["elapsed_seconds"],"report":pin((out/"OBSERVATION.json").read_bytes()),"complete_literal_decode_passed":False,"general_public_export_abi_qualified":False}),flush=True)
if __name__=="__main__":main()
