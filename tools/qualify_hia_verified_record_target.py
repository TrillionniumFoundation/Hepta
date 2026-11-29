"""Fresh exact-source target qualification of the native record component."""
from pathlib import Path
import argparse, hashlib, json, os, signal, stat, subprocess, sys, sysconfig, tarfile, time, traceback

PYTHON_SHA='52e0a13e60a981d8c4b6478be2ba5176f69da07948a056bf49cf6f077e30cb41'
COMPILER_SHA='acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'
HELPER=Path('/home/qian-qi/hia-native-wheel-9cd-63dc-v1')
HELPER_HEAD='6db645224a0cfd8a188bd78e0ae2c6e02e6481a7'
HARNESS=Path('/home/qian-qi/hia-native-command-wheel-current-63dc-v3/retained')
HARNESS_ARCHIVE=Path('/home/qian-qi/hia-native-wheel-source-63dc-v3.tar.xz')
HARNESS_SHA='e2f006df039510f0d913a9eda5fe554d6e607130dbc2b8072a56ef688fb0c4f0'
HARNESS_MANIFEST_SHA='59bbd850cf9dbb1c9a2924f264073377b182a1ed162a57019b9aff1e8bbcc74f'
NATIVE_SOURCE=Path('/home/qian-qi/hia-native-final-run24-620a/candidate-workspace')

def pin(path):
    raw=Path(path).read_bytes()
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}

def owners():
    rows=[]
    needles=('qualify_hia_cold','qualify_hia_ordinary_release','qualify_hia_native_whole',
             'hia-native-final-run','hia-run24-public11','hia-run24-verify-fd',
             'strict-native-wheel','source8-','hia-core-exception-target-',
             'hia-verified-record-target-')
    for path in Path('/proc').iterdir():
        if not path.name.isdigit() or int(path.name)==os.getpid():continue
        try:
            if path.stat().st_uid!=os.getuid():continue
            argv=(path/'cmdline').read_bytes().split(b'\0')
            command=' '.join(x.decode(errors='replace') for x in argv)
            if not any(needle in command for needle in needles):continue
            raw=(path/'stat').read_text();tail=raw[raw.rfind(')')+2:].split()
            rows.append({'pid':int(path.name),'start_ticks':int(tail[19]),'command':command})
        except (FileNotFoundError,ProcessLookupError,PermissionError):pass
    return rows

def main(args):
    archive_pin=pin(args.archive)
    if archive_pin['sha256']!=args.sha:raise AssertionError('archive digest')
    python_pin=pin(Path(sys.executable).resolve())
    if sys.version_info[:3]!=(3,14,4) or python_pin['sha256']!=PYTHON_SHA:
        raise AssertionError({'python':sys.version,'binary':python_pin})
    if pin('/usr/lib/python3.14/dataclasses.py')!={'bytes': 71358, 'sha256': 'cd1435e8cd7b7fd8b0128e05c2583445ea3f76fb437b065d22cb7587206afca8'}:raise AssertionError('original dataclass source changed')
    preowners=owners()
    if preowners:raise AssertionError({'active_owners':preowners})
    head=subprocess.check_output(['git','-C',str(HELPER),'rev-parse','HEAD'],text=True).strip()
    if head!=HELPER_HEAD:raise AssertionError({'helper_head':head})
    subprocess.run(['git','-C',str(HELPER),'diff','--exit-code','--quiet'],check=True)
    if pin(HARNESS_ARCHIVE)!={'bytes':463372,'sha256':HARNESS_SHA}:
        raise AssertionError('retained qualification harness archive')
    with tarfile.open(HARNESS_ARCHIVE,'r:xz') as archive:
        raw=archive.extractfile('manifest.json').read()
        if hashlib.sha256(raw).hexdigest()!=HARNESS_MANIFEST_SHA:
            raise AssertionError('retained qualification harness manifest')
        harness_manifest=json.loads(raw)
    if len(harness_manifest['files'])!=949:
        raise AssertionError('retained qualification harness domain')
    for row in harness_manifest['files']:
        if pin(HARNESS/row['path'])!={key:row[key] for key in ('bytes','sha256')}:
            raise AssertionError('retained harness source changed: '+row['path'])
    # This is the first side effect; an uncertain launch cannot be replayed.
    args.output.mkdir(mode=0o700,exist_ok=False)
    report={'schema':'hepta.verified-record-target-qualification.v1','passed':False,
            'scope':'actual record storage and seven native protocols; verification/reporting/pickle/full reflection and GC schedule remain open',
            'controller':pin(Path(__file__)),'archive':archive_pin,'python':sys.version,'python_binary':python_pin,
            'helper_head':head,'preowners':preowners,'steps':[],'python_api_replacement':False}
    report['qualification_harness']={'root':str(HARNESS),'archive_sha256':HARNESS_SHA,
                                     'manifest_sha256':HARNESS_MANIFEST_SHA,'files':949}
    started=time.monotonic_ns()
    def save():
        (args.output/'TARGET_QUALIFICATION.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    save()
    try:
        with tarfile.open(args.archive,'r:xz') as archive:
            members=archive.getmembers()
            manifest=json.load(archive.extractfile('MANIFEST.json'))
            expected=manifest['files']
            if len(members)!=len(expected)+1 or {m.name for m in members}!={'MANIFEST.json',*expected}:
                raise AssertionError('manifest member set')
            for member in members:
                if not member.isfile() or member.name.startswith('/') or '..' in Path(member.name).parts:
                    raise AssertionError('archive member type/path')
                if member.name=='MANIFEST.json':continue
                raw=archive.extractfile(member).read()
                wanted=expected[member.name]
                if {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'mode':member.mode}!=wanted:
                    raise AssertionError(member.name)
                destination=args.output/'inputs'/member.name
                destination.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
                with destination.open('xb') as stream:stream.write(raw)
                destination.chmod(member.mode)
        input_root=args.output/'inputs'
        (args.output/'INPUT_MANIFEST.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
        source_root=input_root/'source'
        environment={key:value for key,value in os.environ.items()
                     if key not in ('PYTHONHOME','PYTHONPATH') and
                     not key.startswith(('HEPTA_HIA_','HIA_LOCAL_MCP_','HIA_TRANSPORT_'))}
        environment['PYTHONPATH']=str(source_root)+':'+str(HARNESS)+':'+str(NATIVE_SOURCE)
        environment['PYTHONDONTWRITEBYTECODE']='1'
        def run(label,arguments,timeout=180):
            step={'label':label,'argv':[sys.executable,'-B',*map(str,arguments)],'timeout_seconds':timeout}
            report['steps'].append(step);save()
            beginning=time.monotonic_ns()
            process=subprocess.Popen(step['argv'],cwd=source_root,env=environment,
                                     stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
            step['pid']=process.pid
            timed_out=False
            try:stdout,stderr=process.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                timed_out=True;os.killpg(process.pid,signal.SIGKILL);stdout,stderr=process.communicate()
            for name,raw in (('stdout',stdout),('stderr',stderr)):
                path=args.output/(label+'.'+name);path.write_bytes(raw);step[name]=pin(path)
            step.update(returncode=process.returncode,timed_out=timed_out,
                        wall_ns=time.monotonic_ns()-beginning,reaped=True)
            save()
            if timed_out or process.returncode:raise AssertionError(step)
        build=args.output/'build'
        admission_code=("import json,hashlib,pathlib,sys; import tools.qualify_hia_selfhost as q; "
                        "import hepta.hia_json_preflight_native as n; "
                        "rows={str(pathlib.Path(m.__file__).resolve()):"
                        "hashlib.sha256(pathlib.Path(m.__file__).read_bytes()).hexdigest() "
                        "for m in tuple(sys.modules.values()) if getattr(m,'__file__',None) "
                        "and str(m.__file__).startswith("+repr(str(NATIVE_SOURCE))+")}; "
                        "print(json.dumps({'compiler_runner':q.__file__,'image_loader':n.__file__,'loaded_sources':rows},sort_keys=True))")
        run('qualification-harness-admission',['-c',admission_code],timeout=30)
        harness_loaded=json.loads((args.output/'qualification-harness-admission.stdout').read_bytes())
        report['qualification_harness']['loaded_sources']=harness_loaded
        for path,sha in harness_loaded['loaded_sources'].items():
            if pin(path)['sha256']!=sha:raise AssertionError('harness import changed')
        run('native-build',[source_root/'tools/qualify_hia_verified_record_build.py',
            '--root',source_root,'--compiler',input_root/'compiler/B3.flat','--compiler-sha',COMPILER_SHA,'--output',build])
        if pin(build/'verified_record.image.bin')!=pin(input_root/'reference/verified_record.image.bin'):raise AssertionError('actual target native image differs from frozen development bytes')
        run('native-policy',[source_root/'tools/qualify_hia_verified_record_policy.py',
            '--image',build/'verified_record.image.bin','--output',args.output/'policy'])
        extension=build/('_hia_verified_record_mechanical'+sysconfig.get_config_var('EXT_SUFFIX'))
        run('object-protocol',[source_root/'tools/qualify_hia_verified_record_objects.py',
            '--source',input_root/'reference/hia_program.py','--extension',extension,'--output',args.output/'objects'])
        run('private-construction',[source_root/'tools/qualify_hia_verified_record_private.py',
            '--extension',extension,'--output',args.output/'private'])
        for name in ('build/build.json','policy/report.json','objects/report.json','private/report.json'):
            path=args.output/name;raw=json.loads(path.read_text())
            if raw.get('passed') is not True:raise AssertionError(name)
            report[name]=pin(path)
        report['private_isolated_processes']=json.loads((args.output/'private/report.json').read_text())['isolated_processes']
        report['actual_object_pairs']=json.loads((args.output/'objects/report.json').read_text())['pairs']
        report['actual_policy_calls']=json.loads((args.output/'policy/report.json').read_text())['actual_native_calls']
        for relative,wanted in expected.items():
            path=input_root/relative
            if {**pin(path),'mode':stat.S_IMODE(path.stat().st_mode)}!=wanted:
                raise AssertionError('input changed: '+relative)
        after=subprocess.check_output(['git','-C',str(HELPER),'rev-parse','HEAD'],text=True).strip()
        if after!=head:raise AssertionError('helper HEAD changed')
        subprocess.run(['git','-C',str(HELPER),'diff','--exit-code','--quiet'],check=True)
        for row in harness_manifest['files']:
            if pin(HARNESS/row['path'])!={key:row[key] for key in ('bytes','sha256')}:
                raise AssertionError('retained harness source changed after: '+row['path'])
        for path,sha in harness_loaded['loaded_sources'].items():
            if pin(path)['sha256']!=sha:raise AssertionError('harness import changed after')
        postowners=owners()
        if postowners:raise AssertionError({'postowners':postowners})
        report.update(passed=True,postowners=postowners,all_inputs_unchanged=True,input_count=len(expected),
                      total_wall_ns=time.monotonic_ns()-started)
    except BaseException:
        report['error']=traceback.format_exc()
        raise
    finally:save()
    print(json.dumps({'passed':True,'report':pin(args.output/'TARGET_QUALIFICATION.json'),
                      'object_pairs':report['actual_object_pairs'],'policy_calls':report['actual_policy_calls'],
                      'python_api_replacement':False}),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',type=Path,required=True);parser.add_argument('--sha',required=True)
    parser.add_argument('--output',type=Path,required=True)
    main(parser.parse_args())
