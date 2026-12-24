"""Original-style closed 205 Agent + 5 direct package-data wheel control
on exact #1925 code delta over immutable #1888 base, no full source clone."""
if not __debug__:raise SystemExit("qualification requires active assertions")
import sys,ast,json,hashlib,subprocess,shutil,os,zipfile,tomllib
from pathlib import Path
R,DELTA,D,OLD=map(lambda x:Path(x).resolve(),sys.argv[1:5]);PINNED=Path(sys.argv[5]).resolve()
HEAD="93b90a8ec31ecfa0c1a95a1e2ff2e584f5b00ede";TREE="4d6578c2aa6a3df253e675e6d3f53898c654e53b";NEW="24a43b56d989ab026511550b26c7f833cec02c83";NEWTREE="db798f6ace329e9e0e092b9d250dcbf41f35b40f"
sha=lambda b:hashlib.sha256(b).hexdigest()
def git(*args):return subprocess.check_output(["git","-C",str(R),*args])
assert git("rev-parse",HEAD+"^{tree}").decode().strip()==TREE
# Verify exact source-overlay complete Git tree from immutable base leaf IDs
# and actual compact #1925 delta. No clone or changes to base source.
leaves={}
for ent in git("ls-tree","-rz",HEAD).split(b"\0")[:-1]:
 meta,name=ent.split(b"\t",1);mode,kind,oid=meta.split();assert kind==b"blob";leaves[name]=(mode,bytes.fromhex(oid.decode()))
def tree(entries):
 buckets={}
 for path,val in entries.items():
  parts=path.split(b"/",1)
  if len(parts)==1:buckets[parts[0]]=val
  else:buckets.setdefault(parts[0],{})[parts[1]]=val
 roots=[]
 for name,val in buckets.items():
  if isinstance(val,dict):mode=b"40000";oid=tree(val);key=name+b"/"
  else:mode,oid=val;key=name
  roots.append((key,mode+b" "+name+b"\0"+oid))
 raw=b"".join(v for _,v in sorted(roots));return hashlib.sha1(b"tree "+str(len(raw)).encode()+b"\0"+raw).digest()
assert tree(leaves).hex()==TREE;changes={}
for x in json.loads((DELTA/"delta.json").read_bytes()):
 b=(DELTA/"publication"/x["path"]).read_bytes();oid=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest();assert oid==x["sha"] and len(b)==x["size"]
 changes[x["path"]]=b;leaves[x["path"].encode()]=(x["mode"].encode(),bytes.fromhex(oid))
assert tree(leaves).hex()==NEWTREE
def exact(name):
 if name in changes:return changes[name]
 return git("cat-file","blob",leaves[name.encode()][1].hex())
# Original closed Agent inventory unchanged from prior #1888 wheel.
assert exact("hepta/hia_agent_contract.py")== (OLD/"source/hepta/hia_agent_contract.py").read_bytes()
assert exact("setup.py")== (OLD/"source/setup.py").read_bytes()
assert exact("pyproject.toml")== (OLD/"source/pyproject.toml").read_bytes()
names=("DISCOVERY_FILES","NATIVE_SOURCE_FILES","SOURCE_BUILD_FILES","COMPILER_BUILD_FILES","SCALAR_LEAF_BUILD_FILES","PUBLICATION_BUILD_FILES","BACKEND_BUILD_FILES","EMITTER_BUILD_FILES","BYTE_WRAPPER_BUILD_FILES","MACHINE_OBJECT_BUILD_FILES","EXECUTION_OBSERVATION_BUILD_FILES","CONTINUATION_BUILD_FILES","OBJECT_VALIDATION_FILES")
a=ast.parse(exact("hepta/hia_agent_contract.py"));resources=[]
for n in names:
 decl=[v for v in a.body if isinstance(v,ast.Assign) and any(isinstance(x,ast.Name) and x.id==n for x in v.targets)];assert len(decl)==1
 v=ast.literal_eval(decl[0].value);resources.extend("docs/"+x if n=="DISCOVERY_FILES" else x for x in v)
assert len(resources)==len(set(resources))==205
data=tomllib.loads(exact("pyproject.toml").decode())["tool"]["setuptools"]["package-data"]["hepta"];assert len(data)==5
assert not D.exists();D.mkdir(mode=0o700);(D/"home").mkdir();(D/"tmp").mkdir();s=D/"source";s.mkdir();w=D/"wheels";w.mkdir();installed=D/"installed";installed.mkdir()
# Materialize only exact hepta files plus closed resource roster and original
# wheel build inputs. No full clone/tree, no experiment or executable image
# added to wheel as internal helper resource.
pkg=[os.fsdecode(n) for n in leaves if n.startswith(b"hepta/")]
wanted=sorted(set(pkg+resources+["setup.py","pyproject.toml","MANIFEST.in"]))
for n in wanted:
 target=s/n;target.parent.mkdir(parents=True,exist_ok=True);raw=exact(n);mode,_=leaves[n.encode()]
 assert mode in (b"100644",b"100755");target.write_bytes(raw);target.chmod(0o755 if mode==b"100755" else 0o644)
 assert target.read_bytes()==raw
records=[]
def run(args,label,env=None):
 p=subprocess.run(args,cwd=D,env=env,capture_output=True,timeout=120)
 (D/(label+".stdout")).write_bytes(p.stdout);(D/(label+".stderr")).write_bytes(p.stderr)
 records.append({"label":label,"returncode":p.returncode,"stdout_sha256":sha(p.stdout),"stderr_sha256":sha(p.stderr)});assert p.returncode==0,(label,p.stderr[-500:]);return p
pack=sys.executable;environment={**os.environ,"HOME":str(D/"home"),"TMPDIR":str(D/"tmp")}
run([pack,"-B","-m","pip","wheel","--no-cache-dir","--no-deps","--no-index","--no-build-isolation","--wheel-dir",str(w),str(s)],"wheel-build",environment)
wheel,=w.glob("*.whl")
with zipfile.ZipFile(wheel) as z:
 members=z.namelist();assert z.testzip() is None and len(members)==len(set(members)) and not any(n.startswith(("examples/","tools/")) for n in members)
 for n in resources:assert z.read("hepta/_data/"+n)==exact(n),n
 for n in data:assert z.read("hepta/"+n)==exact("hepta/"+n),n
 for name in ("hepta/hia_arm64_scalar_module.py","hepta/hia_arm64_scalar_module_flat_native.py","hepta/hia_arm64_scalar_module_native.py"):
  assert z.read(name)==exact(name)
 assert not any(n.endswith(("container_compact.hepta","lowering.flat.bin.gz","container.flat.bin.gz")) for n in members)
run([pack,"-B","-m","pip","install","--no-cache-dir","--no-deps","--no-index","--target",str(installed),str(wheel)],"wheel-install",environment)
script=D/"installed-pins.py";script.write_bytes((OLD/"installed-pins.py").read_bytes())
child=run([str(PINNED),"-I","-S","-B",str(script),str(installed),json.dumps(data)],"isolated-package-source-readback",env={"PATH":"","HOME":str(D/"home"),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC"})
actual=json.loads(child.stdout);assert actual["actual_package_pins"]=={n:sha(exact("hepta/"+n)) for n in data}
for name in ("hia_arm64_scalar_module.py","hia_arm64_scalar_module_flat_native.py","hia_arm64_scalar_module_native.py"):assert (installed/"hepta"/name).read_bytes()==exact("hepta/"+name)
report={"schema":"hepta.hia.dot.1925.closed-original-wheel-resource-control.v1","source_commit":NEW,"source_tree":NEWTREE,"base_commit":HEAD,"base_tree":TREE,"closed_agent_resources":205,"direct_package_data_resources":actual["actual_package_pins"],"source_resource_members":len(wanted),"wheel_bytes":wheel.stat().st_size,"wheel_sha256":sha(wheel.read_bytes()),"wheel_members_crc_verified":len(members),"processes":records,"installed_readback":actual,"native_current_admission":False,"current_original_cold_qualified":False,"whole_native_delivery_qualified":False,"external_development_helper_resources_not_packaged":True}
(D/"report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n");print(json.dumps(report,sort_keys=True))
