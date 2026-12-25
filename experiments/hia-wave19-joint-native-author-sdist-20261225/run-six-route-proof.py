"""Run unchanged explicit package qualification routes against exact same sdist-derived wheel."""
import argparse,hashlib,json,os,pathlib,subprocess,sys
P=pathlib.Path; ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['source','installed']);a=ap.parse_args();mode=a.mode;W=P(__file__).resolve().parent;ROOT=W.parents[1];R=W/'source';I=W/'sdist-wheel/installed';wheel=next((W/'sdist-wheel/wheels').glob('*.whl'));PK=R if mode=='source' else I;OUT=W/'six-route-proof'/mode;OUT.mkdir(parents=True);H=OUT/'home';H.mkdir();T=OUT/'tmp';T.mkdir();src=ROOT/'hia-wave17-recovered';P312=P(os.environ['HIA_QUALIFICATION_PYTHON312']);P314=src/'pinned-runtime/runtime/python';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();pins=json.loads((W/'joint-source-tree.json').read_bytes());assert sha(R/'docs/HIA_SELFHOST_CORE_SUPPORT.json')==pins['source_support_sha256'];wheel_report=json.loads((W/'sdist-wheel/REPORT.json').read_bytes());assert sha(wheel)==wheel_report['wheel']['sha256'];S=ROOT/'hia-wave17-author-helper-selections';M=S/'selection-map.json';E=ROOT/'hia-wave17-expression-selection/manifest.json';J=ROOT/'hia-author-environment-join-package-2030/helper-recovery/manifest.json';C=ROOT/'hia-wave17-canonical-ast-profile-prep';D=ROOT/'hia-diagnostic-v3-recovered-2032';Pp=src/'joint-pointer-expression/pointer-proof-prior14';ME=ROOT/'hia-wave18-seven-author-experiment/actual-report.json.gz';manifest=json.loads(M.read_bytes());PRE=manifest['prior_expression_2033_report'];PREV=manifest['prior_wave16_source_report'];rec=[]
normal={'PATH':str(P312.parent)+':/usr/bin:/bin','HOME':str(H),'TMPDIR':str(T),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONPATH':str(R)};isolated={'PATH':'','HOME':str(H),'TMPDIR':str(T),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'};env=normal if mode=='source' else isolated
flags=['-B'] if mode=='source' else ['-I','-S','-B']
def run(label,argv,cwd=R,environment=env):
 proc=subprocess.run([str(x) for x in argv],cwd=cwd,env=environment,capture_output=True,timeout=360);logs={}
 for k,b in [('stdout',proc.stdout),('stderr',proc.stderr)]:
  p=OUT/(label+'.'+k);p.write_bytes(b);logs[k]={'bytes':len(b),'sha256':sha(p)}
 rec.append({'label':label,'exit':proc.returncode,'logs':logs});(OUT/'processes.json').write_text(json.dumps(rec,indent=2)+'\n');print(mode,label,proc.returncode,flush=True)
 assert proc.returncode==0,(label,proc.stderr[-2000:])
# Original owner uses a separate pinned executable and keeps ECHILD; no generic execution.
pe={**normal,'HIA_PINNED_PYTHON':str(P314),'HIA_POINTER_NATIVE_MANIFEST':str(ROOT/'hia-pointer-recovered-2035/exact-native-artifacts/manifest.json'),'HIA_POINTER_POSITION_MANIFEST':str(ROOT/'hia-recovered-common-cli-1225/positions/manifest.json'),'HIA_POINTER_PRIOR_REPORT':str(ROOT/'hia-pointer-recovered-2035/exact-native-artifacts/test-report.json'),'HIA_POINTER_FRESH_PRIOR_FIXTURES':str(ROOT/'hia-recovered-common-cli-1225/fresh-fixture-reproduction')}
run('pointer',[P312,'-B',Pp/'run_package_proof.py','--source',R,'--installed',I,'--wheel',wheel,'--output',OUT/'pointer','--support-sha256',pins['source_support_sha256'],'--wheel-sha256',wheel_report['wheel']['sha256'],'--source-tree',pins['tree'],'--source-commit','unpublished-wave19-exact-source-tree','--mode',mode],environment=pe)
# Legacy expression is intentionally CPython3.12 only; canonical is separately versioned dual-runtime.
run('expression',[P312,*flags,R/'tools/qualify_hia_author_expression_plan_api.py',R,PK,S/'totality/manifest.json',S/'memo/manifest.json',E,S/'liveness/manifest.json',S/'forward/manifest.json',S/'fold/manifest.json',PRE,PREV,OUT/'expression.json.gz'])
run('join',[P312,*flags,R/'tools/qualify_hia_author_environment_join_api.py',R,PK,J,OUT/'join.json.gz'])
# Explicit source-position fixtures/controls, no generated programs or default routing.
line_args=['--artifacts',D/'package/artifacts-local.json','--fixtures',D/'prior-1993/fixtures','--prior-report',D/'prior-1993/REPORT.json','--output',OUT/'line','--mode','all']
line_tool=R/'tools/qualify_hia_local_pure_preflight_v3_line02.py';runner=D/'package/installed-proof-run.py'
line_prefix=[P314,'-B',line_tool] if mode=='source' else [P314,'-I','-S','-B',runner,I,line_tool]
run('line',[*line_prefix,*line_args]);control=D/'package/qualify-version-controls.py';ctl_prefix=[P314,'-B',control] if mode=='source' else [P314,'-I','-S','-B',runner,I,control]
run('line-controls',[*ctl_prefix,D,OUT/'line-controls.json'])
for rt,p in [('312',P312),('314',P314)]:
 prior=C/('actual'+rt);run('canonical'+rt,[p,*flags,R/'tools/qualify_hia_author_canonical_ast_api.py',R,PK,M,prior/'canonical-receipt.json.gz',prior/'original-legacy-receipts.json.gz',OUT/('canonical'+rt)])
run('seven',[P312,*flags,R/'tools/qualify_hia_author_seven_owner_api.py',R,PK,S,E,J,ME,OUT/'seven.json.gz'])
print(mode,'ALL six selected route groups PASS',flush=True)
