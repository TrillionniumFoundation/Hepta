from pathlib import Path,PurePosixPath
import fcntl,hashlib,io,json,os,signal,stat,struct,subprocess,sys,tarfile,time,traceback
base=Path("/home/qian-qi/HeptaRuntimeTasks/hia-worker-bootstrap-create-root-desktop-20261203-2c4ada-v2")
out=base/"native-build-v1";out.mkdir(mode=0o700,exist_ok=False);(out/"tmp").mkdir(mode=0o700)
os.environ["TMPDIR"]=str(out/"tmp")
donor=Path("/home/qian-qi/HeptaRuntimeTasks/hia-remote-agent-product-D6-R6-20261203-2c4ada-v1/hepta")
sys.path.insert(0,str(donor))
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def st(p):
 s=p.lstat();return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
captured={}
def capture(path,want=None):
 path=Path(path);before=st(path);assert stat.S_ISREG(before[2]) and before[5]==1
 raw=path.read_bytes();assert st(path)==before
 if want is not None:assert pin(raw)==want,(str(path),pin(raw),want)
 captured[str(path)]={"stat":before,**pin(raw)};return raw
archive=base/"selected-E-inputs-v1.tar";raw=capture(archive,{"bytes":10711040,"sha256":"4ebc8ba03c25bca5f5b2a074fa7fdd4abe896a42a9dc248a62806c037b7ca068"})
inputs=out/"original-inputs";inputs.mkdir(mode=0o700)
with tarfile.open(fileobj=io.BytesIO(raw),mode="r:") as tf:
 members=tf.getmembers();seen=set()
 for m in members:
  pp=PurePosixPath(m.name)
  assert m.isfile() and not m.issym() and not m.islnk() and not pp.is_absolute() and ".." not in pp.parts and m.name not in seen
  seen.add(m.name);data=tf.extractfile(m).read();assert len(data)==m.size
  p=inputs/m.name;p.parent.mkdir(parents=True,exist_ok=True)
  with p.open("xb") as f:f.write(data);f.flush();os.fsync(f.fileno())
  os.chmod(p,m.mode&0o777)
manifest_raw=capture(inputs/"REPORT.json",{"bytes":7342,"sha256":"a753a0773933ba163e56c32ca6d28ca7eceaca37bbc6f4dd31fcee2e3c9dd5d9"})
original=json.loads(manifest_raw)
assert set(seen)=={"REPORT.json","bootstrap-config.bin","bootstrap-documents.bin",*("files/"+p for p in original["selected"])}
for path,row in original["selected"].items():capture(inputs/"files"/path,{k:row[k] for k in ("bytes","sha256")})
from tools.generate_hia_worker_evaluate_launcher import inventory
roles=inventory();assert len(roles)==168
cap=capture(inputs/"files"/original["capsule"]);assert hashlib.sha256(cap).hexdigest()==original["capsule_bound_digest"]
for name in original["role_order"]:
 i=roles.index(name);ordinal,size=struct.unpack_from("<2Q",cap,56+48*i);digest=cap[72+48*i:104+48*i].hex()
 assert ordinal==i+1
 capture(inputs/"files"/original["release"]/name,{"bytes":size,"sha256":digest})
config=capture(inputs/"bootstrap-config.bin",original["configuration"]);docs=capture(inputs/"bootstrap-documents.bin",original["document_pack"])
package="bb15a06f34401464522278c360ec0bc15008e6b271d1a7671fbffb1ca9ed56ab"
builder_path=inputs/"files/acceptance/default-distribution/omitted/ordinary-depot"/package/"hia-source-build"
builder=capture(builder_path,{"bytes":814475,"sha256":"d3f6ad17b19c179fa799e80d0220e2c20cfe17af2a007b40dd04c16219818073"})
b3_path=inputs/"files/acceptance/default-distribution/omitted/work-0/cold.native-cold/cold/qualification/base/B3.flat"
b3=capture(b3_path,{"bytes":641344,"sha256":"acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9"})
assert subprocess.check_output(["git","rev-parse","HEAD"],cwd=donor,text=True).strip()=="c981ee2e9a51406803735c230177321c5cdf59b4"
assert not subprocess.check_output(["git","status","--porcelain=v1","--untracked-files=no"],cwd=donor)
source_pins={"old-policy":("examples/hia_bootstrap/worker_bootstrap_flow.hepta","c275d3ad503c3f65d7f1f10fdc9fd243418fa684"),
 "old-packer":("examples/hia_bootstrap/worker_bootstrap_flow_packer.hepta","f4d7229bc94e68ffa4c1191a9e013e7724294395")}
sources={}
for label,(rel,want) in source_pins.items():
 data=capture(donor/rel);assert hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==want
 sources[label]=data
for label,rel,want in [("new-policy","examples/hia_bootstrap/worker_bootstrap_flow.hepta",{"bytes":103522,"sha256":"d288f6409b588a9ddad10264bfe210ce98ac1e3905b908bdf0b0257f40a9b3ca"}),("new-packer","examples/hia_bootstrap/worker_bootstrap_flow_packer.hepta",{"bytes":125067,"sha256":"6fdf05686a50c807e799546e9cf6883511dea6263ff0beecdbf38bec81079d6c"})]:sources[label]=capture(base/rel,want)
sources["selfhost"]=capture(donor/"examples/hia_bootstrap/selfhost.hepta")
def sealed(data):
 fd=os.memfd_create("hia-bootstrap-original-image",os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING);at=0
 while at<len(data):at+=os.write(fd,data[at:])
 os.lseek(fd,0,os.SEEK_SET);fcntl.fcntl(fd,getattr(fcntl,"F_ADD_SEALS",1033),15)
 assert fcntl.fcntl(fd,getattr(fcntl,"F_GET_SEALS",1034))&15==15
 return fd
calls=[];images={}
r={"schema":"hepta.bootstrap-root-native-build-component.v1","scope":"cross-host component from immutable E product bytes; no old business key, no E or whole-candidate qualification","passed":False,"original_source_builder":pin(builder),"original_B3":pin(b3),"calls":calls,"packs":{},"pack_negative_controls":[]}
try:
 for label,data in sources.items():
  (out/(label+".source.hepta")).write_bytes(data);fd=sealed(builder);started=time.monotonic_ns();timed=False
  try:
   p=subprocess.Popen(["/proc/self/fd/"+str(fd),"compile"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,pass_fds=(fd,),env={"PATH":""},cwd=out,start_new_session=True)
   try:stdout,stderr=p.communicate(data,timeout=120)
   except subprocess.TimeoutExpired:
    timed=True;os.killpg(p.pid,signal.SIGKILL);stdout,stderr=p.communicate(timeout=3)
  finally:os.close(fd)
  row={"label":label,"source":pin(data),"stdout":pin(stdout),"stderr":pin(stderr),"returncode":p.returncode,"timed_out":timed,"elapsed_ns":time.monotonic_ns()-started}
  calls.append(row);(out/(label+".flat")).write_bytes(stdout);(out/(label+".stderr")).write_bytes(stderr)
  print(json.dumps(row,sort_keys=True),flush=True)
  assert p.returncode==0 and not timed and not stderr and 0<len(stdout)<1<<20
  if label=="selfhost":assert stdout==b3
  images[label]=stdout
 from tools.qualify_hia_selfhost import invoke
 from tools.build_hia_source_build import _check_pack_output
 for label in ("old","new"):
  flat=images[label+"-packer"];frame=struct.pack("<8sQ",b"HIADPK01",len(images[label+"-policy"]))+images[label+"-policy"]
  receipt,output=invoke(out,label+"-normal-packer",out/(label+"-packer.flat"),frame)
  executable=_check_pack_output(receipt,output,artifact=flat,source=frame)
  assert executable[:7]==b"\x7fELF\x02\x01\x01"
  path=out/(label+"-hia-agent-discovery-bootstrap-carrier");path.write_bytes(executable);path.chmod(0o500)
  r["packs"][label]={"path":str(path),**pin(executable),"receipt":receipt}
  if label=="old":
   expected=capture(inputs/"files"/original["release"]/"hia-agent-discovery-bootstrap-carrier")
   assert executable==expected
  else:
   for name,bad in [("wrong-magic",b"X"+frame[1:]),("truncated-policy",frame[:-1]),("wrong-extent",frame[:8]+struct.pack("<Q",len(images[label+"-policy"])+1)+frame[16:])]:
    badreceipt,badoutput=invoke(out,"new-packer-"+name,out/"new-packer.flat",bad)
    assert badreceipt["status"]=="returned" and badreceipt["abi_status"]==0 and badreceipt["core_u32"]==0xffffffff
    assert badreceipt["source_unchanged"] is True and badreceipt["output_unchanged"] is True
    r["pack_negative_controls"].append({"case":name,"receipt":badreceipt})
 assert r["packs"]["old"]["sha256"]!=r["packs"]["new"]["sha256"]
 for path,row in captured.items():assert st(Path(path))==row["stat"] and pin(Path(path).read_bytes())=={k:row[k] for k in ("bytes","sha256")}
 assert not subprocess.check_output(["git","status","--porcelain=v1","--untracked-files=no"],cwd=donor)
 r["old_carrier_reproduced_exactly"]=True;r["selfhost_output_matches_original_B3"]=True;r["inputs_unchanged"]=True;r["passed"]=True
except BaseException as e:r["error"]=repr(e);r["traceback"]=traceback.format_exc()
r["captured_inputs"]=captured
report_raw=(json.dumps(r,indent=2,sort_keys=True)+"\n").encode();(out/"REPORT.json").write_bytes(report_raw)
print(json.dumps({"report":str(out/"REPORT.json"),"report_pin":pin(report_raw),"passed":r["passed"],"error":r.get("error"),"packs":{k:{x:y for x,y in v.items() if x!="receipt"} for k,v in r["packs"].items()}},sort_keys=True),flush=True)
sys.exit(0 if r["passed"] else 1)
