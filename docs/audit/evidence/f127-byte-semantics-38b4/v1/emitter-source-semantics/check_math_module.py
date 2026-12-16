"""One retained Lean-only attempt with complete current checker input custody."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import shutil
import time
import traceback

ROOT=Path(__file__).resolve().parent
PRIOR=Path('/workspace/scratch/38b49c2e4241/platform-f127-formal-001')
TOOL=Path('/tmp/hia-emitter-lean419-001/lean-4.19.0-linux')
LEAN=TOOL/'bin/lean'

def pin(path):
    data=path.read_bytes();s=path.stat()
    return {'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest(),
            'physical':[s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]}

def full_tools():
    return {p.relative_to(TOOL).as_posix():pin(p) for p in sorted(TOOL.rglob('*')) if p.is_file()}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('module');parser.add_argument('attempt')
    args=parser.parse_args()
    assert args.module.isidentifier() and args.attempt.isidentifier()
    out=ROOT/'attempts'/args.attempt;out.mkdir(parents=True,mode=0o700,exist_ok=False)
    work=out/'work';work.mkdir(mode=0o700)
    baseline=json.loads((ROOT/'CHECKER_BEFORE.json').read_text())
    tools_before=full_tools();assert tools_before==baseline
    (out/'CHECKER_BEFORE.json').write_text(json.dumps(tools_before,indent=2,sort_keys=True)+'\n')
    sources=sorted((ROOT/'source/formal').glob('*.lean'))
    source_before={f.name:pin(f) for f in sources}
    for f in sources:shutil.copyfile(f,work/f.name)
    imports={}
    for directory in [PRIOR/'retained-checked-modules',ROOT/'retained-checked-modules']:
        for f in sorted(directory.glob('*.olean')):
            if f.stem==args.module:continue
            assert f.name not in imports
            imports[f.name]={'path':str(f),**pin(f)}
            shutil.copyfile(f,work/f.name)
    owner_path=PRIOR/'pinned-source/tools/hia_selfhost_process_owner.py'
    owner_pin=pin(owner_path);assert owner_pin['git_blob']=='6f600ab75894859b9840c0311cc8891a67b6c53a'
    spec=importlib.util.spec_from_file_location('fixed_math_owner',owner_path)
    owner_module=importlib.util.module_from_spec(spec);spec.loader.exec_module(owner_module)
    command=[str(LEAN),'-o',str(work/(args.module+'.olean')),str(work/(args.module+'.lean'))]
    result={'schema':'hepta.emitter.math-development-attempt.v1','module':args.module,'attempt':args.attempt,
            'command':command,'source_before':source_before,'checked_imports_before':imports,
            'owner_source_before':owner_pin,'budget_seconds':60,'cleanup_seconds':3,
            'started_ns':time.time_ns(),'hia_or_native_target_executed':False,'passed':False}
    try:
        owner=owner_module.run_owned(command,cwd=work,
            env={'PATH':'/usr/bin:/bin','LANG':'C','LC_ALL':'C','LEAN_PATH':str(work)},
            stdout_path=out/'stdout.txt',stderr_path=out/'stderr.txt',receipt_path=out/'OWNER.json',
            qualification_seconds=60,cleanup_seconds=3)
        result['owner']=owner
        output=(out/'stdout.txt').read_bytes()+(out/'stderr.txt').read_bytes()
        result['excluded_axioms_present']=[x for x in ['sorryAx','Lean.ofReduceBool','Lean.trustCompiler'] if x.encode() in output]
        result['passed']=bool(owner.get('status')=='OWNED_PROCESS_COMPLETED' and owner.get('returncode')==0
            and not owner.get('timed_out') and owner.get('cleanup',{}).get('complete')
            and owner.get('cleanup',{}).get('observed_echild') and not result['excluded_axioms_present'])
        artifact=work/(args.module+'.olean')
        if artifact.exists():result['output_module']=pin(artifact)
    except BaseException:
        result['error']=traceback.format_exc()
    finally:
        result['source_after']={f.name:pin(f) for f in sources}
        result['checked_imports_after']={name:{'path':r['path'],**pin(Path(r['path']))} for name,r in imports.items()}
        result['owner_source_after']=pin(owner_path)
        tools_after=full_tools()
        (out/'CHECKER_AFTER.json').write_text(json.dumps(tools_after,indent=2,sort_keys=True)+'\n')
        result['checker_before_after_equal']=tools_after==tools_before
        result['checker_files']=len(tools_after);result['checker_bytes']=sum(r['bytes'] for r in tools_after.values())
        result['source_unchanged']=result['source_after']==source_before
        result['checked_imports_unchanged']=result['checked_imports_after']==imports
        result['passed']=bool(result['passed'] and result['source_unchanged'] and result['checked_imports_unchanged']
            and result['checker_before_after_equal'] and result['owner_source_after']==owner_pin)
        result['finished_ns']=time.time_ns()
        (out/'RESULT.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'attempt':args.attempt,'module':args.module,'passed':result['passed'],
                      'returncode':result.get('owner',{}).get('returncode')}))
    return 0 if result['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
