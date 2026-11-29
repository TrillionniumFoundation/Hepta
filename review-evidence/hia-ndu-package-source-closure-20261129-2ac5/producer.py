from pathlib import Path
import ast,hashlib,json,os,stat,subprocess,sys,time
W=Path("/Users/qianqi/work/hia-ndu-release-member-names-20261128-2ac5");N=W/"native-package-source"
D=N/"review-evidence/hia-ndu-package-source-closure-20261129-2ac5";D.mkdir(mode=0o700)
CAS=D/"cas";CAS.mkdir(mode=0o700);CHUNK=64<<20
def sha(raw):return hashlib.sha256(raw).hexdigest()
def enc(v):return(json.dumps(v,sort_keys=True,indent=2)+"\n").encode()
def identity(s):return[s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
roots={
"runtime-originals":W/"ndu-package-source-members-all-originals-readback-v1",
"source-candidate-v1":W/"ndu-package-source-members-candidate-v1",
"source-controls-preparation-v1":W/"ndu-package-source-members-source-controls-preparation-v1",
"source-controls-v2":W/"ndu-package-source-members-source-controls-v2",
"component-source-v1":W/"ndu-package-source-members-component-source-v1",
"component-source-v3":W/"ndu-package-source-members-component-source-v3",
"host-candidate-v1":W/"ndu-package-host-self-source-candidate-v1",
"host-preparation-v1":W/"ndu-package-host-self-source-preparation-v1",
"host-preparation-v2":W/"ndu-package-host-self-source-preparation-v2",
"host-controls-v2":W/"ndu-package-host-self-source-controls-v2",
"component-preparation-v3":W/"ndu-package-source-members-component-preparation-v3",
"mac-originals-observer":W/"ndu-package-source-members-all-originals-mac-observer-v1"}
candidate_names=("tools/hia_ndu_package.py","tools/build_hia_default_release.py","tools/hia_selfhost_contract.py","MANIFEST.in","tests/test_hia_ndu_package_sources.py")
expected={"tools/hia_ndu_package.py":"f75a6a36de5a8813e314957dcfecb33b4c8d21a55d6297f83ba8d0f7eccd52bf","tools/build_hia_default_release.py":"b2a22ffd55cb1609e0f435762aca5d03f04c301b6f19e9228c70b4b2975c1cff","tests/test_hia_ndu_package_sources.py":"89eb07de02398c239b50d5768a2c8df529045d25ad153d5a506ab745cd0549e2"}
env={**os.environ,"GIT_NO_LAZY_FETCH":"1","GIT_OPTIONAL_LOCKS":"0"}
assert subprocess.check_output(["git","-C",str(N),"rev-parse","HEAD"],env=env).decode().strip()=="388ab2a578e7ed3be00bd3849ca22705edc9bfab"
for name in("tests/test_hia_native_package_custody.py","tests/test_hia_native_package_imports.py","tests/test_hia_ndu_package_members.py","tests/test_hia_package_resource_inventory.py","setup.py","hepta/hia_ndu_native_policy.py","examples/hia_bootstrap/ndu_package_members.hepta","docs/HIA_NATIVE_SOURCE_AUTHORITY.json","docs/HIA_NATIVE_NDU_EVALUATOR_BUILD.json","docs/HIA_NATIVE_NDU_RANK_BUILD.json"):
 assert(N/name).read_bytes()==subprocess.check_output(["git","-C",str(N),"show","HEAD:"+name],env=env),name
assert sha((N/"setup.py").read_bytes())=="c665df306dc9c673b566dd12ed639cb3c9fd37d12ecb6ffdb411d08ee58e05ca"
assert sha((N/"hepta/hia_program_runtime.py").read_bytes())=="76f184195ffc37dab2e327a2170e0999aa51349b9e1f62475084719d675686f4"
allpaths={}
directories={}
for prefix,root in roots.items():
 assert root.is_dir(),str(root)
 for p in[root,*sorted(root.rglob("*"))]:
  name=prefix if p==root else prefix+"/"+p.relative_to(root).as_posix()
  s=p.lstat()
  if stat.S_ISDIR(s.st_mode):directories[name]={"original_path":str(p),"mode":stat.S_IMODE(s.st_mode)}
  else:
   assert stat.S_ISREG(s.st_mode)and s.st_nlink==1,(name,s.st_mode,s.st_nlink)
   allpaths[name]=p
for name in candidate_names:
 raw=(N/name).read_bytes()
 if name in expected:assert sha(raw)==expected[name]
 allpaths["candidate-source/"+name]=N/name
allpaths["capture-producer.py"]=Path(__file__)
rows={};cas={};initial={};start=time.monotonic()
for name,p in sorted(allpaths.items()):
 s=p.lstat();initial[name]=identity(s);h=hashlib.sha256();parts=[];amount=0
 with p.open("rb")as f:
  while b:=f.read(CHUNK):
   key=sha(b);out=CAS/key
   if key not in cas:
    with out.open("xb")as of:of.write(b)
    out.chmod(0o644);cas[key]={"bytes":len(b),"sha256":key,"stored_mode":0o644}
   else:assert cas[key]["bytes"]==len(b)and out.read_bytes()==b
   h.update(b);amount+=len(b);parts.append({"bytes":len(b),"sha256":key})
 assert amount==s.st_size and identity(p.lstat())==initial[name],name
 rows[name]={"original_path":str(p),"bytes":amount,"sha256":h.hexdigest(),"original_mode":stat.S_IMODE(s.st_mode),"physical_identity":initial[name],"parts":parts}
candidate={name:{k:rows["candidate-source/"+name][k]for k in("bytes","sha256")}for name in candidate_names}
manifest={"schema":"hepta.ndu-source-closure-complete-evidence.v1","original_native_component_head":"388ab2a578e7ed3be00bd3849ca22705edc9bfab","candidate_sources":candidate,"files":rows,"directories":directories,"cas":cas,"total_files":len(rows),"total_raw_bytes":sum(r["bytes"]for r in rows.values()),"original_52_methods_unchanged":True,"original_source_8_methods_unchanged":True,"new_host_source_controls":5,"native_99_and_1488_unchanged":True,"whole_native_delivery_qualified":False,"machine112_qualified":False}
raw=enc(manifest);(D/"manifest.json").write_bytes(raw)
reader=json.loads("\"\\\"\\\"\\\"Read every exact source-staging original, including all archived members.\\\"\\\"\\\"\\nfrom pathlib import Path\\nimport argparse,hashlib,json,stat,tarfile,time\\nMANIFEST=\\\"@MANIFEST@\\\"\\ndef sha(raw):return hashlib.sha256(raw).hexdigest()\\ndef identity(s):return(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)\\ndef main():\\n p=argparse.ArgumentParser();p.add_argument(\\\"--packet\\\",type=Path,default=Path(__file__).resolve().parent);p.add_argument(\\\"--report\\\",type=Path,required=True);a=p.parse_args()\\n root=a.packet.resolve(strict=True);start=time.monotonic();mr=(root/\\\"manifest.json\\\").read_bytes()\\n assert sha(mr)==MANIFEST\\n m=json.loads(mr);cas=root/\\\"cas\\\";initial={}\\n assert set(v.name for v in cas.iterdir())==set(m[\\\"cas\\\"])\\n for key,row in m[\\\"cas\\\"].items():\\n  f=cas/key;s=f.lstat();assert stat.S_ISREG(s.st_mode)and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==0o644\\n  raw=f.read_bytes();assert len(raw)==row[\\\"bytes\\\"]and sha(raw)==key==row[\\\"sha256\\\"]\\n  assert identity(f.lstat())==identity(s);initial[key]=identity(s)\\n rows=m[\\\"files\\\"];used=set()\\n def record(name):\\n  row=rows[name];parts=[]\\n  for part in row[\\\"parts\\\"]:\\n   pin=m[\\\"cas\\\"][part[\\\"sha256\\\"]];assert part[\\\"bytes\\\"]==pin[\\\"bytes\\\"];used.add(part[\\\"sha256\\\"])\\n   parts.append((cas/part[\\\"sha256\\\"]).read_bytes())\\n  raw=b\\\"\\\".join(parts);assert len(raw)==row[\\\"bytes\\\"]and sha(raw)==row[\\\"sha256\\\"];return raw\\n for name,row in rows.items():\\n  assert not name.startswith(\\\"/\\\")and all(v not in(\\\"\\\",\\\"..\\\",\\\".\\\")for v in name.split(\\\"/\\\"))\\n  h=hashlib.sha256();total=0\\n  for part in row[\\\"parts\\\"]:\\n   assert part[\\\"bytes\\\"]==m[\\\"cas\\\"][part[\\\"sha256\\\"]][\\\"bytes\\\"];used.add(part[\\\"sha256\\\"])\\n   raw=(cas/part[\\\"sha256\\\"]).read_bytes();h.update(raw);total+=len(raw)\\n  assert total==row[\\\"bytes\\\"]and h.hexdigest()==row[\\\"sha256\\\"],name\\n assert used==set(m[\\\"cas\\\"])\\n indexraw=record(\\\"runtime-originals/manifest.json\\\")\\n assert sha(indexraw)==\\\"71862077c0ec9de3c7a57b1ac839e4a761efa4f41288fc2a327f4be2b631364f\\\"\\n index=json.loads(indexraw);expected={\\\"originals/\\\"+n:r for n,r in index[\\\"files\\\"].items()}\\n observer=record(\\\"runtime-originals/capture.py\\\")\\n assert sha(observer)==\\\"bb04040c4ff595c16b594826ee5fb06fc0dbae78c1f47a76c4c7cbb03ab2b9f5\\\"\\n expected[\\\"MANIFEST.json\\\"]={\\\"kind\\\":\\\"file\\\",\\\"bytes\\\":len(indexraw),\\\"sha256\\\":sha(indexraw),\\\"mode\\\":0o400}\\n expected[\\\"CAPTURE.py\\\"]={\\\"kind\\\":\\\"file\\\",\\\"bytes\\\":len(observer),\\\"sha256\\\":sha(observer),\\\"mode\\\":0o400}\\n class Parts:\\n  def __init__(self,parts):self.parts=iter(parts);self.file=None;self.h=hashlib.sha256();self.size=0\\n  def read(self,n=-1):\\n   if n<0:\\n    chunks=[]\\n    while b:=self.read(1<<20):chunks.append(b)\\n    return b\\\"\\\".join(chunks)\\n   chunks=[]\\n   while n:\\n    if self.file is None:\\n     try:part=next(self.parts)\\n     except StopIteration:break\\n     self.file=(cas/part[\\\"sha256\\\"]).open(\\\"rb\\\")\\n    b=self.file.read(n)\\n    if not b:self.file.close();self.file=None;continue\\n    chunks.append(b);n-=len(b);self.size+=len(b);self.h.update(b)\\n   return b\\\"\\\".join(chunks)\\n  def close(self):\\n   if self.file is not None:self.file.close();self.file=None\\n archive=rows[\\\"runtime-originals/originals.tar.gz\\\"];stream=Parts(archive[\\\"parts\\\"]);seen=set();count=0;total=0\\n try:\\n  with tarfile.open(fileobj=stream,mode=\\\"r|gz\\\")as tf:\\n   for v in tf:\\n    name=v.name.rstrip(\\\"/\\\")if v.isdir()else v.name\\n    assert name in expected and name not in seen;seen.add(name);row=expected[name];assert v.mode==row[\\\"mode\\\"]\\n    if row[\\\"kind\\\"]==\\\"directory\\\":assert v.isdir()\\n    elif row[\\\"kind\\\"]==\\\"symlink\\\":assert v.issym()and v.linkname==row[\\\"target\\\"]\\n    else:\\n     assert v.isfile()and v.size==row[\\\"bytes\\\"];h=hashlib.sha256();n=0;f=tf.extractfile(v)\\n     while b:=f.read(1<<20):h.update(b);n+=len(b)\\n     assert n==row[\\\"bytes\\\"]and h.hexdigest()==row[\\\"sha256\\\"],name\\n     count+=1;total+=n\\n  while stream.read(1<<20):pass\\n finally:stream.close()\\n assert seen==set(expected)and len(seen)==15222 and count==15061 and total==1293731678\\n assert stream.size==archive[\\\"bytes\\\"]==482181655 and stream.h.hexdigest()==archive[\\\"sha256\\\"]==\\\"e911b8dfde14320bba6cd851ff2f849996062301c39f03a8ec9a26bfbb890c2e\\\"\\n for name,pin in m[\\\"candidate_sources\\\"].items():\\n  raw=record(\\\"candidate-source/\\\"+name)\\n  assert len(raw)==pin[\\\"bytes\\\"]and sha(raw)==pin[\\\"sha256\\\"]\\n  q=index[\\\"files\\\"][\\\"component-v3/source/\\\"+name]\\n  assert len(raw)==q[\\\"bytes\\\"]and sha(raw)==q[\\\"sha256\\\"]\\n final=index[\\\"results\\\"][\\\"component-v3\\\"]\\n assert final[\\\"status\\\"]==\\\"PASS\\\"and final[\\\"physical_inputs_unchanged\\\"]is True\\n assert final[\\\"original_installed_methods\\\"]==17 and final[\\\"default_entries\\\"]==3 and final[\\\"rank_mutation_controls\\\"]==97\\n assert final[\\\"whole_native_delivery_qualified\\\"]is False and final[\\\"matching_current_cold\\\"]is False\\n assert index[\\\"results\\\"][\\\"component-v1\\\"][\\\"status\\\"]==\\\"FAIL\\\"and index[\\\"results\\\"][\\\"installed-v2\\\"][\\\"status\\\"]==\\\"FAIL\\\"\\n controls=json.loads(record(\\\"host-controls-v2/terminal.json\\\"))\\n assert controls[\\\"returncode\\\"]==0 and controls[\\\"source_unchanged\\\"]is True\\n for key,pin in initial.items():\\n  f=cas/key;assert identity(f.lstat())==pin and sha(f.read_bytes())==key\\n assert(root/\\\"manifest.json\\\").read_bytes()==mr\\n result={\\\"status\\\":\\\"COMPLETE_SOURCE_COMPONENT_ORIGINALS_READBACK_PASS\\\",\\\"manifest_sha256\\\":MANIFEST,\\\"logical_files\\\":len(rows),\\\"logical_bytes\\\":sum(r[\\\"bytes\\\"]for r in rows.values()),\\\"cas_objects\\\":len(initial),\\\"cas_bytes\\\":sum(r[\\\"bytes\\\"]for r in m[\\\"cas\\\"].values()),\\\"archive_entries\\\":len(seen),\\\"archive_regular_files\\\":count,\\\"archive_raw_bytes\\\":total,\\\"candidate_sources\\\":m[\\\"candidate_sources\\\"],\\\"source_controls\\\":65,\\\"component_methods\\\":17,\\\"default_entries\\\":3,\\\"mutation_controls\\\":97,\\\"whole_native_delivery_qualified\\\":False,\\\"machine112_qualified\\\":False,\\\"seconds\\\":time.monotonic()-start}\\n with a.report.open(\\\"x\\\")as f:json.dump(result,f,sort_keys=True,indent=2);f.write(\\\"\\\\n\\\")\\n print(json.dumps(result),flush=True)\\n return 0\\nif __name__==\\\"__main__\\\":raise SystemExit(main())\\n\"").replace("@MANIFEST@",sha(raw))
compile(reader,str(D/"verify_complete_originals.py"),"exec")
(D/"verify_complete_originals.py").write_text(reader);(D/"verify_complete_originals.py").chmod(0o644)
(D/"producer.py").write_bytes(Path(__file__).read_bytes());(D/"producer.py").chmod(0o644)
for name,p in allpaths.items():
 assert identity(p.lstat())==initial[name],name
 h=hashlib.sha256()
 with p.open("rb")as f:
  while b:=f.read(1<<20):h.update(b)
 assert h.hexdigest()==rows[name]["sha256"],name
for key,row in cas.items():
 p=CAS/key;s=p.lstat();assert stat.S_ISREG(s.st_mode)and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==0o644
 raw=p.read_bytes();assert len(raw)==row["bytes"]and sha(raw)==key
report={"status":"COMPLETE_PACKET_CAPTURE_PASS","packet":str(D),"logical_files":len(rows),"logical_bytes":sum(r["bytes"]for r in rows.values()),"cas_objects":len(cas),"cas_bytes":sum(r["bytes"]for r in cas.values()),"manifest_sha256":sha((D/"manifest.json").read_bytes()),"candidate_sources":candidate,"whole_native_delivery_qualified":False,"seconds":time.monotonic()-start}
(W/"ndu-package-source-complete-cas-producer-result.json").write_bytes(enc(report));print(json.dumps(report),flush=True)
argv=[sys.executable,"-I","-B",str(D/"verify_complete_originals.py"),"--packet",str(D),"--report",str(D/"portable-independent-readback.json")]
r=subprocess.run(argv,capture_output=True,timeout=180)
(W/"ndu-package-source-complete-cas-readback.stdout").write_bytes(r.stdout);(W/"ndu-package-source-complete-cas-readback.stderr").write_bytes(r.stderr)
print(r.stdout.decode(),flush=True);print(r.stderr.decode(),flush=True);r.check_returncode()
