"""Closed-list real wheel build and isolated installed byte readback for merged source."""
from pathlib import Path
import argparse,ast,json,hashlib,subprocess,shutil,os,zipfile,tomllib,sys
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--pinned-python',type=Path,required=True);a=p.parse_args()
root=a.source.resolve();out=a.output.resolve();out.mkdir();(out/'home').mkdir();(out/'tmp').mkdir()
s=out/'source';s.mkdir();w=out/'wheels';w.mkdir();installed=out/'installed';installed.mkdir()
def sha(p):return hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
support=root/'docs/HIA_SELFHOST_CORE_SUPPORT.json';expected=json.load(support.open())['source_identity']['files'];assert len(expected)==5468 and all(sha(root/n)==v for n,v in expected.items())
names=('DISCOVERY_FILES','NATIVE_SOURCE_FILES','SOURCE_BUILD_FILES','COMPILER_BUILD_FILES','SCALAR_LEAF_BUILD_FILES','PUBLICATION_BUILD_FILES','BACKEND_BUILD_FILES','EMITTER_BUILD_FILES','BYTE_WRAPPER_BUILD_FILES','MACHINE_OBJECT_BUILD_FILES','EXECUTION_OBSERVATION_BUILD_FILES','CONTINUATION_BUILD_FILES','OBJECT_VALIDATION_FILES')
t=ast.parse((root/'hepta/hia_agent_contract.py').read_text());resources=[]
for n in names:
 d=[v for v in t.body if isinstance(v,ast.Assign) and any(isinstance(x,ast.Name) and x.id==n for x in v.targets)];assert len(d)==1
 resources.extend('docs/'+x if n=='DISCOVERY_FILES' else x for x in ast.literal_eval(d[0].value))
assert len(resources)==len(set(resources))==205
data=tomllib.loads((root/'pyproject.toml').read_text())['tool']['setuptools']['package-data']['hepta'];assert len(data)==23 and all((root/'hepta'/x).is_file() for x in data)
shutil.copytree(root/'hepta',s/'hepta',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
for n in [*resources,'setup.py','pyproject.toml','MANIFEST.in']:
 q=s/n;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(root/n,q)
records=[]
def run(args,label,env=None):
 q=subprocess.run(args,cwd=out,env=env,capture_output=True,timeout=120)
 (out/(label+'.stdout')).write_bytes(q.stdout);(out/(label+'.stderr')).write_bytes(q.stderr);records.append({'label':label,'returncode':q.returncode,'stdout_sha256':sha(out/(label+'.stdout')),'stderr_sha256':sha(out/(label+'.stderr'))});assert q.returncode==0,(label,q.stderr[-500:]);return q
run([sys.executable,'-B','-m','pip','wheel','--no-cache-dir','--no-deps','--no-index','--no-build-isolation','--wheel-dir',str(w),str(s)],'wheel-build')
wheel,=w.glob('*.whl')
with zipfile.ZipFile(wheel) as z:
 members=z.namelist();assert z.testzip() is None and len(members)==len(set(members))
 assert not any(n.startswith(('examples/','tools/')) for n in members)
 for n in resources:assert z.read('hepta/_data/'+n)==(root/n).read_bytes(),n
 for n in data:assert z.read('hepta/'+n)==(root/'hepta'/n).read_bytes(),n
 for n in ('hia_local_pure_graph_display_cli.py','hia_source_line_span_v2_explicit.py','hia_assembly_preflight_diagnostic_v3.py','hia_author_environment_join_native.py','hia_author_environment_join_frame.py','hia_json_pointer_span_native.py','hia_author_expression_plan_native.py','hia_author_expression_plan_frame.py','hia_local_pure_parser_ssa_v2.py','hia_local_pure_mapped_cli.py','hia_source_map.py','hia_author_liveness_native.py','hia_author_forwarding_native.py','hia_author_totality_native.py','hia_author_cache_native.py','hia_bare_return_reason_explicit.py'):assert z.read('hepta/'+n)==(root/'hepta'/n).read_bytes(),n
run([sys.executable,'-B','-m','pip','install','--no-cache-dir','--no-deps','--no-index','--target',str(installed),str(wheel)],'wheel-install')
script=out/'installed-pins.py';script.write_text("""import sys,json,hashlib,os,sqlite3
from pathlib import Path
installed=Path(sys.argv[1]);sys.path.insert(0,str(installed));import hepta
assert Path(hepta.__file__).is_relative_to(installed) and sys.flags.isolated and sys.flags.no_site and os.environ['PATH']=='' and sqlite3.sqlite_version=='3.46.1'
resources=json.loads(sys.argv[2]);actual={p:hashlib.sha256((installed/'hepta'/p).read_bytes()).hexdigest() for p in resources}
print(json.dumps({'python':sys.version,'sqlite':sqlite3.sqlite_version,'actual_package_pins':actual,'empty_PATH':True,'isolated_without_site':True,'no_native_admission':True,'default_selection_not_activated':True},sort_keys=True))
""")
child=run([str(a.pinned_python.resolve()),'-I','-S','-B',str(script),str(installed),json.dumps(data)],'isolated-package-source-readback',env={'PATH':'','HOME':str(out/'home'),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'})
actual=json.loads(child.stdout);assert actual['actual_package_pins']=={n:sha(root/'hepta'/n) for n in data}
assert all(sha(root/n)==v for n,v in expected.items())
report={'schema':'hepta.hia.wave18.joint-pointer-expression-line-join.closed-original-wheel-resource-control.v1','source_base_commit':'efc1b3748dae1f199dae75bde4f9e75aa12de377','candidate_contract_sha256':sha(support),'actual_original_agent_resource_files':205,'agent_resource_roster_unchanged':True,'all_original_agent_wheel_members_bytes_exact':True,'direct_package_data_resources_exact':actual['actual_package_pins'],'wheel_bytes':wheel.stat().st_size,'wheel_sha256':sha(wheel),'wheel_members_crc_verified':len(members),'processes':records,'installed_readback':actual,'current_original_cold_qualified':False,'native_current_admission':False,'whole_cli_qualified':False,'whole_native_delivery_qualified':False}
(out/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='direct_package_data_resources_exact' and k!='installed_readback'},sort_keys=True))
