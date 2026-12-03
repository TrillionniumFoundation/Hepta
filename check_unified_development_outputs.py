"""Physical refusal controls for the isolated author's development-output handoff."""
from pathlib import Path
import importlib.util,json,os,subprocess,sys,tempfile,time
spec=importlib.util.spec_from_file_location("author",sys.argv[1]);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
rows=[];started=time.monotonic_ns()
for case in ("positive","unknown-path","before-existing","authority-member","tracked-member","wrong-pin","symlink","hardlink"):
 with tempfile.TemporaryDirectory(prefix="unified-output-control-",dir="/tmp") as d:
  root=Path(d);source=root/"source";out=root/"out";prep=root/"preparation"
  for p in (source,out,prep):p.mkdir()
  subprocess.run(["git","init","-q",str(source)],check=True)
  (source/"anchor").write_bytes(b"retained source\n")
  subprocess.run(["git","-C",str(source),"add","anchor"],check=True)
  expected={};before={};after={}
  for n in m.DEVELOPMENT_OUTPUTS:
   p=source/n;p.parent.mkdir(parents=True,exist_ok=True);data=(n+"\noriginal developer metadata\n").encode();p.write_bytes(data)
   expected[n]=data;before[n]=None;after[n]={k:m.pin(data)[k] for k in ("bytes","sha256")}
  authority={"anchor":"unused"};tracked={"anchor":{}}
  first=m.DEVELOPMENT_OUTPUTS[0]
  if case=="unknown-path":(source/"unreviewed").write_bytes(b"must remain\n")
  if case=="before-existing":before[first]=after[first]
  if case=="authority-member":authority[first]="unexpected"
  if case=="tracked-member":tracked[first]={}
  if case=="wrong-pin":after[first]["sha256"]="0"*64
  if case=="symlink":
   target=root/"outside";target.write_bytes(expected[first]);(source/first).unlink();(source/first).symlink_to(target)
  if case=="hardlink":os.link(source/first,root/"outside")
  for name,value in (("before-source-pins.json",before),("after-source-pins.json",after),("source-manifest.json",authority),("report.json",{"passed":True,"changed_development_artifacts":list(m.DEVELOPMENT_OUTPUTS)})):
   (prep/name).write_text(json.dumps(value)+"\n")
  def git(*args):return subprocess.check_output(["git","-C",str(source),*args])
  report={};error=None
  try:result=m.preserve_development_outputs(source,out,prep,"control",tracked,git,report)
  except ValueError as exc:error=str(exc)
  if case=="positive":
   assert error is None,error
   assert set(result)==set(expected)
   for n,data in expected.items():
    assert not os.path.lexists(source/n)
    assert (out/"development-artifacts"/"control"/n).read_bytes()==data
    assert result[n]==m.pin(data)
   assert not git("ls-files","--others","--exclude-standard","-z")
  else:
   assert error is not None,case
   for n,data in expected.items():assert os.path.lexists(source/n) and (source/n).read_bytes()==data
   if case=="unknown-path":assert (source/"unreviewed").read_bytes()==b"must remain\n"
  assert (source/"anchor").read_bytes()==b"retained source\n"
  rows.append({"case":case,"passed":True,"actual_refusal":error})
print(json.dumps({"schema":"hepta.unified-author.development-output-physical-controls.v1","passed":True,"cases":rows,"elapsed_nanoseconds":str(time.monotonic_ns()-started),"native_qualification":False},indent=2,sort_keys=True))
