"""Bounded actual source and installed package qualification, no cold retry."""
import argparse,ast,hashlib,json,os,subprocess,sys,zipfile
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def need(x,m):
    if not x:raise ValueError(m)
def jw(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+'\n')
def child(a):
    out=a.output/'candidate';out.mkdir();project=a.project
    records=[]
    def step(label,cmd,cwd=project):
        c=subprocess.run(cmd,cwd=cwd,capture_output=True)
        (out/(label+'.stdout.log')).write_bytes(c.stdout);(out/(label+'.stderr.log')).write_bytes(c.stderr)
        records.append({'stage':label,'returncode':c.returncode,'stdout_sha256':sha(c.stdout),'stderr_sha256':sha(c.stderr)});jw(out/'steps.json',records)
        need(c.returncode==0,('actual stage refused',label))
    py=sys.executable
    for label,args in [
        ('mcp-author-pins',['tools/qualify_hia_mcp_author_closure.py','--update-contract']),
        ('language-derived',['tools/generate_hia_language_registry.py']),
        ('coverage-derived',['tests/test_hia_selfhost_language_coverage.py','--generate-inventory']),
        ('support-derived',['tools/generate_hia_selfhost_contract.py']),
        ('mcp-author-check',['tools/qualify_hia_mcp_author_closure.py','--check-contract']),
        ('language-check',['tools/generate_hia_language_registry.py','--check']),
        ('support-check',['tools/generate_hia_selfhost_contract.py','--check'])]:
        step(label,[py,'-B',*args])
    selected=['tests.test_hia_author_liveness_native','tests.test_hia_authoring_cfg']
    for name in ['authoring_constant_wraps_match_independent_Core_integer_semantics','authoring_constants_preserve_parallel_edges_and_checked_effect_order','authoring_constant_pass_rejects_invalid_literals_before_elimination','authoring_forwarders_preserve_parallel_values_and_ordered_effects','authoring_forwarders_keep_resource_joins_return_origins_and_loops','authoring_forwarders_leave_entry_and_empty_cycles_intact','authoring_scalar_liveness_retains_unobserved_checked_operations','authoring_short_circuit_cfg_preserves_trap_order_and_join_values']:
        selected.append('tests.test_hia_selfhost.SelfhostSourceTests.test_'+name)
    step('original-author-controls',[py,'-B','-m','unittest','-v',*selected])
    q=project/'tools/qualify_hia_author_liveness_api.py';digest=sha(a.manifest.read_bytes())
    def qualify(label,package):
        step(label,[py,'-I','-S','-B',str(q),'--root',str(project),'--package-root',str(package),'--manifest',str(a.manifest),'--manifest-sha256',digest,'--output',str(out/(label+'.json'))])
    qualify('source-api',project)
    dist=out/'dist';dist.mkdir()
    step('wheel-build',[py,'-m','pip','wheel','--no-deps','--no-build-isolation','--no-index','--no-cache-dir','-w',str(dist),str(project)])
    wheels=list(dist.glob('*.whl'));need(len(wheels)==1,'one actual wheel');wheel=wheels[0];installed=out/'installed';installed.mkdir()
    with zipfile.ZipFile(wheel) as z:
        names=z.namelist();need(len(names)==len(set(names)),'unique wheel members')
        source_path='hepta/hia_author_liveness_worklist.hepta'
        for path in [source_path,'hepta/hia_author_liveness_frame.py','hepta/hia_author_liveness_native.py']:
            need(z.read(path)==(project/path).read_bytes(),'exact selected package member '+path)
        tree=ast.parse((project/'hepta/hia_agent_contract.py').read_text());syms=('DISCOVERY_FILES','NATIVE_SOURCE_FILES','SOURCE_BUILD_FILES','COMPILER_BUILD_FILES','SCALAR_LEAF_BUILD_FILES','PUBLICATION_BUILD_FILES','BACKEND_BUILD_FILES','EMITTER_BUILD_FILES','BYTE_WRAPPER_BUILD_FILES','MACHINE_OBJECT_BUILD_FILES','EXECUTION_OBSERVATION_BUILD_FILES','CONTINUATION_BUILD_FILES','OBJECT_VALIDATION_FILES')
        resources=[]
        for sym in syms:
            fields=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==sym for t in n.targets)];need(len(fields)==1,'exact original resource declarations')
            resources.extend(('docs/'+n if sym=='DISCOVERY_FILES' else n) for n in ast.literal_eval(fields[0].value))
        need(len(resources)==len(set(resources))==205,'unchanged exact original 205 Agent resources')
        for path in resources:need(z.read('hepta/_data/'+path)==(project/path).read_bytes(),'actual original package resource '+path)
        z.extractall(installed)
    jw(out/'wheel-custody.json',{'wheel_sha256':sha(wheel.read_bytes()),'wheel_bytes':wheel.stat().st_size,'members':len(names),'original_Agent_resource_count':len(resources),'selected_package_source_sha256':sha((project/source_path).read_bytes())})
    qualify('installed-api',installed)
    source=(out/'source-api.json').read_bytes();installed_result=(out/'installed-api.json').read_bytes()
    need(source==installed_result,'actual entire source/installed selected report differs')
    r=json.loads(source)
    need(r['status']=='SCOPED_EXPLICIT_NATIVE_AUTHOR_LIVENESS_API_PASS' and r['selected_hosted_fixed_point_calls']==0 and r['actual_selected_native_author_calls']==252 and r['actual_fixture_native_calls']==6 and r['default_native_calls']==0,'actual selected native inventory')
    jw(out/'qualification.json',{'status':'SCOPED_CURRENT_NATIVE_AUTHOR_LIVENESS_PACKAGE_PASS','source_api_sha256':sha(source),'installed_api_sha256':sha(installed_result),'source_installed_byte_equal':True,'native_author_calls_total':504,'actual_fixture_native_calls_total':12,'authority':'DENY_ALL','candidate_matching_cold_qualified':False,'steps':records})
def main():
    p=argparse.ArgumentParser()
    for k in ('original','project','manifest','output'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--child',action='store_true');a=p.parse_args()
    for k in ('original','project','manifest','output'):setattr(a,k,getattr(a,k).resolve())
    if a.child:child(a);return
    sys.path.insert(0,str(a.original))
    from tools.hia_selfhost_process_owner import run_owned
    a.output.mkdir();tmp=a.output/'tmp';tmp.mkdir()
    cmd=[sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),'--child']
    for k in ('original','project','manifest','output'):cmd.extend(['--'+k,str(getattr(a,k))])
    env={'PATH':'/usr/bin:/bin','HOME':str(tmp),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONDONTWRITEBYTECODE':'1','PIP_DISABLE_PIP_VERSION_CHECK':'1'}
    owner=run_owned(cmd,cwd=a.output,env=env,stdout_path=a.output/'stdout.log',stderr_path=a.output/'stderr.log',receipt_path=a.output/'owner.json',qualification_seconds=180,cleanup_seconds=3)
    r=a.output/'candidate/qualification.json';ok=owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0 and owner['cleanup']['complete'] and owner['cleanup']['observed_echild'] and r.is_file()
    jw(a.output/'qualification.json',{'status':'SCOPED_CURRENT_NATIVE_AUTHOR_LIVENESS_PACKAGE_PASS' if ok else 'REFUSED_OR_INCOMPLETE','owner':owner,'report_sha256':sha(r.read_bytes()) if r.is_file() else None,'authority':'DENY_ALL'})
    need(ok,'bounded selected source/installed qualification failed; preserve first original outcome')
if __name__=='__main__':main()
