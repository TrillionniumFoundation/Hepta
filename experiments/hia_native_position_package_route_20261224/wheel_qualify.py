"""Original-style closed wheel resource projection, exact selected pure position API."""
if not __debug__:raise SystemExit("qualification requires active assertions")
from pathlib import Path
from hashlib import sha256
import argparse,ast,json,os,shutil,subprocess,sys,zipfile
H=Path(__file__).resolve().parent
def sha(b):return sha256(b).hexdigest()
def req(x,m):
    if not x:raise ValueError(m)
CHILD=r'''
import importlib.abc,importlib.util,io,json,os,sys,unittest,contextvars
from hashlib import sha256
from unittest.mock import patch
from pathlib import Path
installed=Path(sys.argv[1]).resolve();manifest=Path(sys.argv[2]).resolve();fixture=Path(sys.argv[3]).resolve();out=Path(sys.argv[4]).resolve()
sys.path.insert(0,str(installed))
blocked=[]
class NoTools(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname=="tools" or fullname.startswith("tools."):
   blocked.append(fullname);raise AssertionError("installed position route imported authoring tools")
sys.meta_path.insert(0,NoTools())
import hepta.hia_assembly_source_positions as pkg
import hepta.hia_assembly_position_projection as native
def req(v,m):
 if not v:raise ValueError(m)
def sha(b):return sha256(b).hexdigest()
req(Path(pkg.__file__).resolve().is_relative_to(installed) and Path(native.__file__).resolve().is_relative_to(installed),"installed-only package imports")
req(sys.flags.isolated and sys.flags.no_site and os.environ["PATH"]=="","original isolated child environment")
resources={n:native._package_resource(n) for n in (native.SOURCE_NAME,native.LABELS_NAME)}
req(all(p.resolve().is_relative_to(installed) for p in resources.values()),"both direct package resources installed")
req(sha(resources[native.SOURCE_NAME].read_bytes())==native.SOURCE_PIN and sha(resources[native.LABELS_NAME].read_bytes())==native.LABELS_PIN,"exact installed source/resource pins")
req(sha(manifest.read_bytes())=="b4dfded553ec987c6155359fbf63cbe8fcadd7c2766575826b9b436d3697d04d","exact actual manifest")
req(sha(fixture.read_bytes())=="750bf4e3493c7de6fcb8a58a2d2c99a752d2bc216e8fabe01cf3cbb1c63cb484","original fixture exact")
spec=importlib.util.spec_from_file_location("original_position_protocol_fixture",fixture);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
calls={}
actual=native._SelectedProjection._call
def observe(owner,name,*args):
 result=actual(owner,name,*args);calls[name]=calls.get(name,0)+1;return result
with patch.object(pkg,"_coordinates",wraps=pkg._coordinates) as orig:
 req(pkg.decode_positions(b"x",b"")==[] and orig.call_count==1,"original default retained installed")
pin=sha(manifest.read_bytes())
def forbidden(*_):raise AssertionError("original host coordinates entered selected installed route")
with patch.object(native._SelectedProjection,"_call",observe),patch.object(pkg,"_coordinates",forbidden):
 with native.native_position_projection_scope(manifest,pin):
  owner=pkg._POSITION_PROJECTION.get();req(owner is not None,"actual installed scope")
  suite=unittest.defaultTestLoader.loadTestsFromTestCase(m.AssemblySourcePositionsTests)
  stream=io.StringIO();res=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
  (out/"fixture.log").write_text(stream.getvalue());req(res.wasSuccessful() and not res.skipped,"17 original selected package fixture tests")
  context=contextvars.copy_context()
 req(pkg._POSITION_PROJECTION.get() is None,"explicit scope restored")
 try:context.run(pkg.decode_positions,b"x",b"")
 except ValueError as err:req("expired" in str(err),"expired copied selected scope refusal")
 else:raise AssertionError("expired selected scope silently fell back")
try:
 with native.native_position_projection_scope(manifest,"0"*64):raise AssertionError("wrong selected pin entered")
except ValueError:pass
else:raise AssertionError("wrong selected pin fell back")
req(not blocked and not any(n=="tools" or n.startswith("tools.") for n in sys.modules),"no authoring tools imported")
req(pkg.decode_positions(b"x",b"")==[] and pkg._POSITION_PROJECTION.get() is None,"final default restored")
result={"schema":"hepta.audit.installed-position-resource-closure.v1","fixture_tests":res.testsRun,"actual_native_calls":calls,"installed_resources":{n:sha(p.read_bytes()) for n,p in resources.items()},"manifest_sha256":pin,"exact_image_sha256":native.IMAGE_PIN,"isolated_no_site_empty_PATH":True,"authoring_tools_imported":False,"original_default_changed":False,"expired_scope_refused":True,"wrong_pin_refused":True,"actual_installed_position_route":True,"whole_native_delivery_qualified":False}
(out/"installed-report.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
print(json.dumps(result,sort_keys=True))
'''
def main():
    p=argparse.ArgumentParser()
    for n in ("candidate-root","source-root","manifest","output"):p.add_argument("--"+n,required=True,type=Path)
    a=p.parse_args();root=a.candidate_root.resolve();ref=a.source_root.resolve();out=a.output.resolve()
    original_test=ref/"tests/test_hia_cli_native.py";contract=ref/"hepta/hia_agent_contract.py";setup=ref/"setup.py"
    req(sha(original_test.read_bytes())=="60244dd3b324059bf620b11ff2d1bf32ceace100bd903ca7c44a520582c663be" and (root/"tests/test_hia_cli_native.py").read_bytes()==original_test.read_bytes(),"original wheel test unchanged")
    req((root/"hepta/hia_agent_contract.py").read_bytes()==contract.read_bytes() and (root/"setup.py").read_bytes()==setup.read_bytes(),"closed Agent resource list and original setup unchanged")
    # Derive the exact same roster as the original test without importing
    # unrelated runtime/Agent modules.
    tree=ast.parse(contract.read_text());keys=("DISCOVERY_FILES","NATIVE_SOURCE_FILES","SOURCE_BUILD_FILES","COMPILER_BUILD_FILES","SCALAR_LEAF_BUILD_FILES","PUBLICATION_BUILD_FILES","BACKEND_BUILD_FILES","EMITTER_BUILD_FILES","BYTE_WRAPPER_BUILD_FILES","MACHINE_OBJECT_BUILD_FILES","EXECUTION_OBSERVATION_BUILD_FILES","CONTINUATION_BUILD_FILES","OBJECT_VALIDATION_FILES")
    groups={}
    for k in keys:
        node,=[x for x in tree.body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id==k for t in x.targets)]
        groups[k]=ast.literal_eval(node.value)
    resources=tuple("docs/"+n for n in groups["DISCOVERY_FILES"])+tuple(n for k in keys[1:] for n in groups[k])
    req(len(resources)==len(set(resources))==205,"exact original closed resources")
    # Independently compare the original actual setup resource function.
    f,=[x for x in ast.parse(setup.read_text()).body if isinstance(x,ast.FunctionDef) and x.name=="agent_resources"]
    ns={"ROOT":root,"ast":ast,"Path":Path};exec(compile(ast.Module(body=[f],type_ignores=[]),"<exact setup resource function>","exec"),ns)
    req(ns["agent_resources"]()==resources,"exact original setup resource roster")
    out.mkdir(exist_ok=False,mode=0o700);source=out/"source";source.mkdir();wheels=out/"wheels";installed=out/"installed";bundle=out/"bundle";bundle.mkdir()
    # Use hardlinks only as compact immutable byte projection. Packaging
    # writes new build/egg-info outputs, never modifies projected inputs.
    shutil.copytree(root/"hepta",source/"hepta",ignore=shutil.ignore_patterns("__pycache__","*.pyc"),copy_function=os.link)
    inputs={}
    for name in (*resources,"setup.py","pyproject.toml","MANIFEST.in"):
        target=source/name;target.parent.mkdir(parents=True,exist_ok=True);os.link(root/name,target);inputs[name]=sha((root/name).read_bytes())
    for file in sorted((source/"hepta").rglob("*")):
        if file.is_file():inputs[file.relative_to(source).as_posix()]=sha(file.read_bytes())
    req(set(p.name for p in source.iterdir())=={"hepta","docs","examples","setup.py","pyproject.toml","MANIFEST.in","tools","tests"} or all(p.is_file() and p.relative_to(source).as_posix() in inputs for p in source.rglob("*") if p.is_file()),"projection contains only original closed inputs")
    req(not (source/"examples/hia_bootstrap/assembly_position_record.hepta").exists() and not (source/"examples/hia_bootstrap/assembly_position_record_labels.json").exists(),"new pure resources not added to original Agent projection")
    manifest=a.manifest.resolve();shutil.copyfile(manifest,bundle/"manifest.json");shutil.copyfile(manifest.parent/"position-projection.so",bundle/"position-projection.so")
    commands=[]
    def command(args,label,env=None):
        result=subprocess.run(args,cwd=out,env=env,capture_output=True,timeout=120)
        (out/(label+".stdout")).write_bytes(result.stdout);(out/(label+".stderr")).write_bytes(result.stderr)
        commands.append({"label":label,"returncode":result.returncode,"stdout_sha256":sha(result.stdout),"stderr_sha256":sha(result.stderr)})
        (out/"processes.json").write_text(json.dumps(commands,sort_keys=True,indent=2)+"\n")
        req(result.returncode==0,(label,result.stderr[-4000:]))
    py=sys.executable
    command([py,"-B","-m","pip","wheel","--no-cache-dir","--no-deps","--no-index","--no-build-isolation","--wheel-dir",str(wheels),str(source)],"wheel-build")
    wheel,=wheels.glob("*.whl")
    direct=("hepta/_position_projection/assembly_position_record.hepta","hepta/_position_projection/assembly_position_record_labels.json")
    with zipfile.ZipFile(wheel) as archive:
        members=archive.namelist();req(archive.testzip() is None,"whole wheel integrity")
        req(not any(n.startswith(("tools/","examples/")) for n in members),"wheel root excludes checkout tools/examples")
        data={n.removeprefix("hepta/_data/") for n in members if n.startswith("hepta/_data/") and not n.endswith("/")}
        req(data==set(resources),"closed original Agent resource inventory exact")
        req(all(archive.read(n)==(root/n).read_bytes() for n in direct),"exact direct position package data in wheel")
        req(all(archive.read("hepta/_data/"+n)==(root/n).read_bytes() for n in resources),"exact original Agent resource bytes in wheel")
    command([py,"-B","-m","pip","install","--no-cache-dir","--no-deps","--no-index","--target",str(installed),str(wheel)],"wheel-install")
    child=out/"installed-control.py";child.write_text(CHILD)
    env={"PATH":"","PYTHONPATH":"","HOME":str(out),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC"}
    command([py,"-I","-S","-B",str(child),str(installed),str(bundle/"manifest.json"),str(ref/"tests/test_hia_assembly_source_positions.py"),str(out)],"installed-position-execution",env)
    req(all(sha((source/n).read_bytes())==v and sha((root/n).read_bytes())==v for n,v in inputs.items()),"same immutable projected source inputs")
    result={"schema":"hepta.audit.original-style-position-wheel-resource-closure.v1","original_cli_test_sha256":sha(original_test.read_bytes()),"original_agent_roster_sha256":sha(json.dumps(resources,separators=(",",":")).encode()),"closed_agent_resources":len(resources),"projected_inputs":len(inputs),"wheel_sha256":sha(wheel.read_bytes()),"wheel_bytes":wheel.stat().st_size,"wheel_members":len(members),"direct_position_resources":{n:inputs[n] for n in direct},"exact_setup_restored":True,"actual_isolated_installed_position":json.loads((out/"installed-report.json").read_bytes()),"processes":commands,"added_tree_cold_qualified":False,"whole_native_delivery_qualified":False}
    (out/"report.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n");print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
