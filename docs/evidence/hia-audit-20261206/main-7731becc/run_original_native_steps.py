import argparse, hashlib, json, os, pathlib, subprocess, sys, time
ROOT=pathlib.Path('/tmp/hepta-hia-audit-main-7731becc')
REPO=ROOT/'Hepta'
HEAD='7731beccacec3d9b0b5c8bb8b6fc5196bef3e49e'
parser=argparse.ArgumentParser()
parser.add_argument('job',choices=['source','native'])
parser.add_argument('--first',type=int,default=1)
parser.add_argument('--last',type=int,default=10000)
args=parser.parse_args()
manifest=json.loads((ROOT/'inputs/workflow-steps.json').read_text())
if hashlib.sha256((REPO/'.github/workflows/hia-core.yml').read_bytes()).hexdigest()!=manifest['workflow_sha256']:
    raise SystemExit('workflow drift')
if subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()!=HEAD:
    raise SystemExit('source HEAD mismatch')
environment=dict(os.environ)
environment['PATH']=str(ROOT/'venv/bin')+':'+str(ROOT/'clang20-complete-2/usr/bin')+':'+str(pathlib.Path.home()/'.cargo/bin')+':/usr/bin:/bin'
environment['RUNNER_TEMP']=str(ROOT/'runner-temp')
environment['GITHUB_WORKSPACE']=str(REPO)
environment['GITHUB_ENV']=str(ROOT/'runner-temp/github-env')
environment['CARGO_HOME']=str(ROOT/'cargo-home')
environment['CARGO_TARGET_DIR']=str(ROOT/'cargo-target')
if (ROOT/'inputs/clang20-complete-2-preparation.json').is_file():
    clang=json.loads((ROOT/'inputs/clang20-complete-2-preparation.json').read_text())
    if 'clang_path' in clang:
        environment['CLANG']=clang['clang_path']
        environment['HEPTA_CLANG']=clang['clang_path']
        environment['LD_LIBRARY_PATH']=clang['ld_library_path']
output=ROOT/'logs'/f'{args.job}-{args.first}-{args.last}'
output.mkdir(exist_ok=False)
results=[]
try:
    for step in manifest['steps']:
        if step['job']!=args.job or not args.first<=step['step']<=args.last or 'script' not in step:
            continue
        script=pathlib.Path(step['script'])
        raw=script.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=step['shell_sha256']: raise RuntimeError('shell drift')
        if step.get('name')=='Install qualified Clang 20 native execution prerequisites':
            raise RuntimeError('system package installation is not authorized; use recorded private prerequisite preparation')
        env=environment.copy()
        for key,value in step.get('env',{}).items():
            env[key]=str(value).replace('${{ runner.temp }}',str(ROOT/'runner-temp'))
            if '${{' in env[key]: raise RuntimeError('unresolved workflow environment')
        label=f'{step["step"]:02d}'
        stdout=output/(label+'.stdout.log')
        stderr=output/(label+'.stderr.log')
        record={'step':step['step'],'name':step.get('name'),'shell_sha256':step['shell_sha256'],'script':str(script),'started_ns':time.time_ns(),'env_overrides':step.get('env',{})}
        print(json.dumps({'event':'step_start',**record}),flush=True)
        start=time.monotonic()
        with stdout.open('wb') as out,stderr.open('wb') as err:
            p=subprocess.run(['/bin/bash','--noprofile','--norc','-e','-o','pipefail',str(script)],cwd=REPO,env=env,stdout=out,stderr=err)
        record.update(returncode=p.returncode,wall_seconds=time.monotonic()-start,stdout=str(stdout),stderr=str(stderr),stdout_sha256=hashlib.sha256(stdout.read_bytes()).hexdigest(),stderr_sha256=hashlib.sha256(stderr.read_bytes()).hexdigest(),finished_ns=time.time_ns())
        results.append(record)
        (output/'results.json').write_text(json.dumps({'scope':'actual_original_workflow_shells_on_ai395_not_GitHub_runner_equivalence','head':HEAD,'workflow_sha256':manifest['workflow_sha256'],'job':args.job,'steps':results},indent=2)+'\n')
        print(json.dumps({'event':'step_end',**record}),flush=True)
        if p.returncode:
            print(stderr.read_text(errors='replace')[-6000:],flush=True)
            raise SystemExit(p.returncode)
finally:
    status=subprocess.run(['git','status','--porcelain=v1'],cwd=REPO,capture_output=True,text=True)
    (output/'final-git-status.txt').write_text(status.stdout)
