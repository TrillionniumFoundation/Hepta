"""Freeze the complete portable wire for a new native projector build, no execution."""
from pathlib import Path
import hashlib,json,os,signal,stat,struct,sys,time,traceback

HERE=Path(__file__).resolve().parent
SOURCE=HERE/'source'
OUT=HERE/'portable-wire-attempt001'
PRODUCER=Path('/tmp/hia-private-header-core128-001/native-audit-v1/recovered-producers/current-budgeted-core-emission-001')

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def capture(path):
    path=Path(path);a=path.lstat()
    if not stat.S_ISREG(a.st_mode) or a.st_nlink!=1 or any(p.is_symlink() for p in [path,*path.parents]):
        raise ValueError('not an ordinary private input: '+str(path))
    raw=path.read_bytes();b=path.lstat();fields=('st_dev','st_ino','st_mode','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
    if any(getattr(a,k)!=getattr(b,k) for k in fields):raise ValueError('input changed while read')
    return raw,{'pin':pin(raw),'physical':{k:getattr(a,k) for k in fields}}

def save(name,raw):
    path=OUT/name
    with path.open('xb') as stream:stream.write(raw)
    return pin(raw)

def main():
    os.umask(0o077);OUT.mkdir(mode=0o700);start=time.monotonic_ns()
    source_index=HERE/'NORMAL_SOURCE_FILES.json';index=json.loads(source_index.read_bytes())
    paths=[SOURCE/r['path'] for r in index['files']]
    data=[source_index,Path(__file__),HERE/'source-attempt003/RESULT.json',
          HERE/'source-attempt003/projector.core.json',HERE/'source-attempt003/projector.hepta',
          PRODUCER/'RESULT.json',PRODUCER/'calls/frontend-core.stdout.bin',
          PRODUCER/'calls/frontend-project.stdout.bin']
    paths+=data;before={str(p):capture(p)[1] for p in paths}
    for row in index['files']:
        if before[str(SOURCE/row['path'])]['pin']!={k:row[k] for k in ('bytes','sha256','git_blob')}:
            raise ValueError('fixed public source differs')
    if any(k.startswith('HEPTA_HIA_') for k in os.environ):raise ValueError('ambient selection')
    sys.path.insert(0,str(SOURCE));sys.dont_write_bytecode=True;events=[]
    def audit(event,args):
        if event in ('subprocess.Popen','os.system','os.exec','os.posix_spawn','os.fork'):
            events.append(event);raise RuntimeError('portable data observation forbids child execution')
    sys.addaudithook(audit)
    def alarm(sig,frame):raise TimeoutError('portable data observation exceeded 180 seconds')
    previous=signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,180)
    result={'schema':'hepta.native-budgeted-projector.portable-wire.v1','passed':False,
            'native_calls':0,'vm_calls':0,'new_source_commit':index['source_commit'],
            'normal_component_production':False,'whole_native_closed_loop':False}
    failure=None
    try:
        from hepta.hia_scalar_reference_wire import program_wire,TYPES,RESOURCE_KINDS
        from hepta import hia_native_helpers,hia_default_native_pin
        if hia_native_helpers._SCOPE_OWNER is not None or hia_default_native_pin.RELEASE_PIN is not None:
            raise ValueError('ambient helper scope')
        source_report=json.loads((HERE/'source-attempt003/RESULT.json').read_bytes())
        if (source_report['passed'] is not True or not source_report['all_inputs_unchanged']
                or source_report['before']!=source_report['after'] or source_report['forbidden_events']
                or source_report['unexpected_project_files'] or len(source_report['calls'])!=2
                or any(r['returncode']!=0 for r in source_report['calls'])
                or source_report['native_calls']!=0 or source_report['vm_calls']!=0):
            raise ValueError('actual normal source writer/check did not pass')
        producer=json.loads((PRODUCER/'RESULT.json').read_bytes())
        if producer['status']!='NATIVE_CORE_OWNER_EMISSION_PASS':raise ValueError('retained source producer failed')
        calls={r['label']:r for r in producer['calls']}
        def projected(canonical):
            value=program_wire(canonical,'f0',allow_resources=True)
            if value is None:raise ValueError('complete portable projection outside retained profile')
            body,registers,bounce,returns,sites=value
            words=[int.from_bytes(b'HIAERW02','little'),registers,bounce,len(body),len(returns),int(sites),0,0]
            types=(*TYPES,*RESOURCE_KINDS[1:])
            raw=struct.pack('<8Q',*words)+body[64:]+struct.pack('<'+str(len(returns))+'Q',*[types.index(t) for t in returns])
            if body[:64]!=bytes(64) or len(raw)!=len(body)+8*len(returns):raise ValueError('wire framing differs')
            return raw,words
        old=(PRODUCER/'calls/frontend-core.stdout.bin').read_bytes()
        old_wire=(PRODUCER/'calls/frontend-project.stdout.bin').read_bytes()
        if pin(old)!=calls['frontend-core']['stdout'] or pin(old_wire)!=calls['frontend-project']['stdout']:
            raise ValueError('retained normal projection source differs')
        reference,_=projected(old)
        if reference!=old_wire:raise ValueError('portable framing does not reproduce retained native output')
        core=(HERE/'source-attempt003/projector.core.json').read_bytes()
        hia=(HERE/'source-attempt003/projector.hepta').read_bytes()
        if pin(core)!=source_report['products']['projector.core.json'] or pin(hia)!=source_report['products']['projector.hepta']:
            raise ValueError('new source products differ')
        if hia!=(SOURCE/'examples/hia_bootstrap/native_budgeted_core_projector.hepta').read_bytes():
            raise ValueError('public generated HIA differs')
        wire,words=projected(core)
        result.update(expected_projection=save('expected-projection.bin',wire),canonical_core=pin(core),hia=pin(hia),
                      header_words=words,header_words_exact_decimal=[str(v) for v in words],
                      original_complete_native_projection_reproduced=True,portable_body_bytes=len(wire)-64,
                      producer_report=pin((PRODUCER/'RESULT.json').read_bytes()),passed=True)
    except BaseException as exc:
        failure=exc;result['error']=type(exc).__name__+': '+str(exc);save('error.traceback',traceback.format_exc().encode())
    finally:
        signal.setitimer(signal.ITIMER_REAL,0);signal.signal(signal.SIGALRM,previous)
        after={str(p):capture(p)[1] for p in paths}
        loaded=sorted({str(Path(m.__file__).resolve()) for m in list(sys.modules.values())
                       if getattr(m,'__file__',None) and str(Path(m.__file__).resolve()).startswith(str(SOURCE)+'/')})
        unexpected=sorted(set(loaded)-{str(p) for p in paths})
        result.update(before=before,after=after,all_inputs_unchanged=before==after,
                      loaded_project_files=loaded,unexpected_project_files=unexpected,
                      forbidden_events=events,elapsed_ns=time.monotonic_ns()-start)
        if before!=after or unexpected or events:result['passed']=False
        save('RESULT.json',(json.dumps(result,indent=2,sort_keys=True)+'\n').encode())
        print(json.dumps({k:v for k,v in result.items() if k not in ('before','after','loaded_project_files')}))
    if failure is not None:raise failure
    if not result['passed']:raise RuntimeError('portable source relation failed')

if __name__=='__main__':main()
