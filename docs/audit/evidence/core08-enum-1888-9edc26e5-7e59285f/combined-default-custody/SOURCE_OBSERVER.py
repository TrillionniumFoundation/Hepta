from pathlib import Path
import hashlib,json,os,stat,subprocess,sys,time
BASE=Path("/home/qq/hia-audit-38b4-20261213/core08-enum-native-closed-1888-38b4")
SOURCE=BASE/"Hepta"
DEST=Path("/home/qq/hia-audit-38b4-20261213/core08-enum-default-custody-38b4")
ROOT=DEST/"Hepta"; OUT=DEST/"source-controls-v1"; TMP=DEST/"temporary"
HEAD="acc84f3822074ba2f614afdfe34809b7f218b47d"
TREE="bffb94b5e634c5e6ab15905637b23095794beafa"
PARENTS=["2002ef6839a78a69113bee0d075b61ab00721210","7e59285f92f4bb95f53f7fc2e26d3ed98dd2faf3"]
BASE_HEAD="9edc26e5e1af676d639a956b95bd8268ebc9b9cd"
EXPECTED_MAP="289c3076bd2a322763d90fba093c7c86abed154df48b5f758691d631fdb2a581"
EXPECTED={
"native/bootstrap/linux-x86_64/bin/hia-cold-build":("d399c65a8fcbd9d34836e2f9a9406d456cad8e90","463a38c117cc99a35d55438acce285d37184afba662800bedbbfef716cf9238f",387791,"100755"),
"native/bootstrap/linux-x86_64/manifest.json":("09106dd3f3236bffd68ceca5651e2f1b4a981255","d06f5eab004c6281346ebcd1df2b1ff497e40338dd7734d3d7c6f56679ab00b1",12872,"100644"),
"native/frontend/linux-x86_64/bin/hia-native-distribution":("a105bde1951cd0f588d91ed88c9cd15443f55755","95bee3641ae22a803fa6ed05aa4e835329e718054db6bb0420ac9599f0899593",703337,"100755"),
"native/frontend/linux-x86_64/manifest.json":("b0d516c6735ebdd7a6f8c840129c919dff9696d7","1820a4ca3a0785a79d4106b96650a4fb83fb17076d498b47fd4714e33a667d91",8223,"100644"),
"tools/build_hia_nominal_constructor.py":("bddda6f6959413f345447515d50fe346dd7c1bac","ef1e30c8b75d4d8d5ec0f00aecacdf88e7a123cb4363d46519b34d1b84421ed0",8108,"100644"),
"tests/test_hia_component_input_custody.py":("af43c274d777ec882cb5852f1c974d5ad55c1eb6","99123febc8be2d65e45d4a247d1474dc6818e03c012bc9d7849491da710c9fc1",16182,"100644"),
}
def encoded(v):return (json.dumps(v,sort_keys=True,indent=2)+"\n").encode()
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
os.umask(0o022);os.sched_setaffinity(0,{27})
assert not DEST.exists()
DEST.mkdir(mode=0o700);ROOT.mkdir();OUT.mkdir();TMP.mkdir(mode=0o700)
env=dict(os.environ,GIT_NO_LAZY_FETCH="1",GIT_OPTIONAL_LOCKS="0",PYTHONDONTWRITEBYTECODE="1",TMPDIR=str(TMP))
def run(args,cwd=None,timeout=120):
 return subprocess.check_output(args,cwd=cwd,env=env,text=True,stderr=subprocess.PIPE,timeout=timeout).strip()
def git(*args):return run(["/usr/bin/git","-C",str(ROOT),*args])
def original(*args):return run(["/usr/bin/git","-C",str(SOURCE),*args])
assert original("rev-parse","HEAD")==BASE_HEAD
assert original("status","--porcelain","--untracked-files=all")==""
seen=set();active=set();object_roots=[]
def visit(p):
 p=p.resolve(strict=True)
 assert p.name=="objects" and p.is_dir() and len(seen)<32
 if p in seen:return
 assert p not in active,"Git object alternate cycle"
 active.add(p)
 a=p/"info/alternates"
 if a.exists():
  for value in a.read_text().splitlines():
   assert value and "\n" not in value and "\0" not in value
   child=Path(value);child=child if child.is_absolute() else p/child
   visit(child)
 active.remove(p);seen.add(p);object_roots.append(p)
visit(SOURCE/".git/objects")
run(["/usr/bin/git","init","-q",str(ROOT)])
alternate=ROOT/".git/objects/info/alternates"
alternate.write_text("".join(str(p)+"\n" for p in object_roots))
git("update-ref","refs/heads/retained-source",BASE_HEAD)
git("remote","add","origin","https://github.com/TrillionniumFoundation/Hepta.git")
git("fetch","--no-tags","origin",HEAD)
assert git("rev-parse",HEAD+"^{tree}")==TREE
assert git("show","-s","--format=%P",HEAD).split()==PARENTS
instructions=git("ls-tree","-r","--name-only",HEAD,"--","AGENTS.md","*/AGENTS.md")
assert not instructions,"Read source instructions before use: "+instructions
git("checkout","--detach",HEAD)
assert git("status","--porcelain","--untracked-files=all")==""
tracked=sorted(git("ls-files").splitlines());assert len(tracked)==10992
before={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in tracked}
base_map={p:hashlib.sha256((SOURCE/p).read_bytes()).hexdigest() for p in tracked}
assert pin(encoded(base_map))=={"bytes":1391103,"sha256":EXPECTED_MAP}
assert sorted(p for p in before if before[p]!=base_map[p])==sorted(EXPECTED)
for name,(blob,digest,size,mode) in EXPECTED.items():
 raw=(ROOT/name).read_bytes()
 assert pin(raw)=={"bytes":size,"sha256":digest}
 assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==blob
 assert git("ls-tree",HEAD,"--",name).split()[0]==mode
 assert stat.S_IMODE((ROOT/name).stat().st_mode)==(0o755 if mode=="100755" else 0o644)
cold_raw=(BASE/"native-cold-storage-v1/cold/final-cold.json").read_bytes()
assert pin(cold_raw)=={"bytes":260435,"sha256":"c7498be0d5ae2244a675da80796b9e8a112578b64ff1f236b1b041e9e02f77de"}
native=json.loads(cold_raw)["source_manifest"]
assert len(native)==1888 and not any(p.endswith(".py") for p in native)
assert not set(EXPECTED)&set(native)
assert all(before[p]==base_map[p]==v for p,v in native.items())
(OUT/"SOURCE_BEFORE.json").write_bytes(encoded(before))
(OUT/"BASE_SOURCE_SHA256.json").write_bytes(encoded(base_map))
(OUT/"NATIVE_SOURCE_SHA256.json").write_bytes(encoded(native))
checks=[]
commands=[
["/usr/bin/python3","-I","-B","-c","import runpy,sys;sys.path.insert(0,"+repr(str(ROOT))+");sys.argv=['tools.hia_enum_workspace_native_profile','--current-contract'];runpy.run_module('tools.hia_enum_workspace_native_profile',run_name='__main__')"],
["/usr/bin/python3","-I","-B","-c","import sys,unittest;sys.path.insert(0,"+repr(str(ROOT))+");s=unittest.defaultTestLoader.loadTestsFromName('tests.test_hia_component_input_custody');r=unittest.TextTestRunner(verbosity=2).run(s);raise SystemExit(0 if r.wasSuccessful() and r.testsRun==18 and not r.skipped else 1)"],
]
for index,argv in enumerate(commands,1):
 start=time.monotonic()
 result=subprocess.run(argv,cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120)
 (OUT/(str(index)+".stdout")).write_bytes(result.stdout)
 (OUT/(str(index)+".stderr")).write_bytes(result.stderr)
 row={"argv":argv,"returncode":result.returncode,"elapsed_seconds":time.monotonic()-start,"stdout":pin(result.stdout),"stderr":pin(result.stderr)}
 checks.append(row)
 assert result.returncode==0,row
after={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in tracked}
assert after==before and git("status","--porcelain","--untracked-files=all")==""
assert original("rev-parse","HEAD")==BASE_HEAD and original("status","--porcelain","--untracked-files=all")==""
assert all(hashlib.sha256((SOURCE/p).read_bytes()).hexdigest()==base_map[p] for p in tracked)
(OUT/"SOURCE_AFTER.json").write_bytes(encoded(after))
report={"schema":"hepta.audit.enum-default-custody-source-controls.v1","passed":True,"head":HEAD,"tree":TREE,"parents":PARENTS,"source_files":len(tracked),"source_before":pin(encoded(before)),"source_after":pin(encoded(after)),"baseline_source":pin(encoded(base_map)),"changed_paths":sorted(EXPECTED),"native_source_files":len(native),"native_py_files":0,"native_source_manifest":pin(encoded(native)),"native_source_bytes_unchanged":True,"native_source_domain_intersection":[],"host_custody_blobs_match_reviewed_commit":PARENTS[1],"normal_assets_match_reviewed_commit":PARENTS[0],"commands":checks,"native_execution":False,"new_native_cold_executed":False,"previous_cold_source_head":BASE_HEAD,"default_public_pair_qualified":False,"whole_native_delivery_qualified":False,"production_activated":False,"private_git_alternates_flattened_only":True,"object_stores_modified":False,"object_store_count":len(object_roots),"original_2002_preparation_directory_modified":False}
(OUT/"RESULT.json").write_bytes(encoded(report))
print(json.dumps(report,sort_keys=True))
