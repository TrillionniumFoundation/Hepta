"""Run the complete frozen finite application matrix on the named Android.

An explicit raw-ELF component profile, not an installed package or MCP service.
The old GNU Linux gate and its direct -SIGTRAP return convention are retained
separately; adb carries the same signal as 128 + SIGTRAP (133).
"""
from pathlib import Path
from hashlib import sha256
import argparse,io,json,os,re,stat,sys,tarfile,time,traceback

SERIAL='ZY22LS7WZT'
ADB='/usr/bin/adb'
ADB_PIN={'bytes':716968,'sha256':'05a1a4435e436230931acd8737fd68f31542d652731d3ca8c464cab7a42be226'}
DENOMINATORS={'scenarios':34,'positive_calls':354,'trap_processes':25,'negative_controls':2}
DEVICE_ROOT='/data/local/tmp/hia-cfc999-a64-native-finite-v2'
DEVICE_REPORT={'bytes':68495,'sha256':'a9fd3451287de69d2889c36a7a07449ec45d14bd5d4d9eed85f60163886ead9b'}
PREPARED={'bytes':55461,'sha256':'a08f2a6e8970b9736c7180e5b2543fc869ca4102119704f3271aa6c4326c0ac2'}

def require(ok,why):
    if not ok:raise ValueError(why)
def pin(raw):return {'bytes':len(raw),'sha256':sha256(raw).hexdigest()}
def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()+b'\n'
def strict(raw):
    def pairs(rows):
        out={}
        for k,v in rows:require(k not in out,'duplicate JSON field');out[k]=v
        return out
    def bad(v):raise ValueError('nonfinite JSON '+v)
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=bad)
def identity(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def capture(path,cap=16<<20):
    p=Path(path);require(p.is_absolute() and p.parent.resolve(strict=True)==p.parent,'indirect input')
    fd=os.open(p,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        before=os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and 0<=before.st_size<=cap,'unsafe input')
        parts=[];left=before.st_size
        while left:
            b=os.read(fd,min(left,1<<20));require(bool(b),'short input');parts.append(b);left-=len(b)
        require(not os.read(fd,1),'input grew')
        require(identity(before)==identity(os.fstat(fd))==identity(p.lstat()),'input identity changed')
        raw=b''.join(parts);return raw,{'path':str(p),**pin(raw),'descriptor':identity(before)}
    finally:os.close(fd)
def create(path,raw):
    with Path(path).open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
def parse_output(spec,raw,status):
    cases=[];counters=[]
    for line in raw.decode('ascii').splitlines():
        fields=line.split()
        if fields[:2]==['HIA_DIRECT_AARCH64','case']:
            require(len(fields)==4,'invalid case line');cases.append([int(fields[2]),int(fields[3])])
        elif fields[:2]==['HIA_AARCH64','resources']:
            require(len(fields)==6,'invalid resources line');counters.append([int(v)for v in fields[2:]])
        else:raise ValueError('unrecognized actual target output')
    reference=spec['expected_returncode'];expected_status=133 if reference==134 else reference
    require(type(status)is int and status==expected_status,'target exit differs')
    expected=[[i,int(v['expected'])&((1<<64)-1)]for i,v in enumerate(spec['rows'])if 'expected'in v]
    if reference==0:
        require(cases==expected and counters==[spec['counters']],'positive values or effects differ')
    elif spec['leak_control']:
        require(cases==expected and counters==[[4,0,4,1]],'leak negative failed for another reason')
    elif spec['name']=='wrong-sum-rejected':
        require(cases==[[0,113]] and counters==[],'wrong-sum negative failed for another reason')
    else:
        require(reference==134 and not cases and not counters,'trap produced values or effects')
    return {'cases':cases,'counters':counters,'original_reference_status':reference,'expected_adb_status':expected_status}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--input',type=Path,required=True);ap.add_argument('--input-sha256',required=True)
    ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    began=time.monotonic();deadline=began+600
    root=args.output.absolute();os.umask(0o077)
    require(not os.path.lexists(root) and root.parent.resolve(strict=True)==root.parent,'new private controller root required')
    root.mkdir(mode=0o700);(root/'commands').mkdir(mode=0o700)
    report={'schema':'hia.android.native-HIA.finite-application.v1','passed':False,
            'scope':'ACTUAL_ANDROID_RAW_ELF_COMPONENT_ONLY','serial':SERIAL,'work_seconds':600,
            'per_target_seconds':25,'automatic_retries':0,'unknown_effect':False,
            'commands':[],'results':[],'denominators':DENOMINATORS,
            'core_codegen':'prior actual Android HIA native compiler outputs',
            'original_GNU_Linux_gate_qualified':False,'linux_distribution_qualified':False,
            'physical_Linux_board_qualified':False,'installed_package_qualified':False,
            'MCP_qualified':False,'disconnect_recovery_qualified':False,'target_application_execution':False}
    frozen={}
    def budget():require(time.monotonic()<deadline,'declared600-second work budget exceeded')
    def retained(path,cap=16<<20):
        raw,row=capture(path,cap);frozen[str(path)]=row;return raw
    def progress():
        budget();p=root/('progress-'+str(len(report['commands'])).zfill(3)+'-'+str(len(report['results'])).zfill(2)+'.json')
        if not p.exists():create(p,canonical(report))
    try:
        require(sys.platform=='linux' and os.uname().machine=='x86_64' and sys.flags.isolated
                and sys.dont_write_bytecode and not sys.flags.optimize,'original Linux Python -I -B controller required')
        payload=retained(args.input.absolute(),4<<20)
        require(pin(payload)['sha256']==args.input_sha256,'frozen input archive differs')
        records={}
        with tarfile.open(fileobj=io.BytesIO(payload),mode='r:xz') as tar:
            for m in tar:
                p=Path(m.name)
                require(m.isfile() and not p.is_absolute() and '..'not in p.parts and m.name not in records
                        and 0<=m.size<=16<<20,'unsafe input archive')
                b=tar.extractfile(m).read();require(len(b)==m.size,'short archive entry');records[m.name]=b
        manifest_raw=records['MANIFEST.json'];manifest=strict(manifest_raw)
        require(manifest['schema']=='hia.android.finite.device-input.v1','wrong device input domain')
        require({n:pin(b)for n,b in records.items()}==dict(manifest['files'],**{'MANIFEST.json':pin(manifest_raw)}),
                'full device input member set differs')
        require(manifest['denominators']==DENOMINATORS,'device denominator changed')
        build=strict(records['caller-build-report.json']);terminal=strict(records['caller-build-terminal.json'])
        require(pin(records['caller-build-report.json'])==manifest['caller_build_report'],'build report pin differs')
        require(build['schema']=='hia.aarch64.android-native-finite-callers.ndk.v1' and build['passed']is True
                and build['all_inputs_tools_outputs_before_after_equal']is True and build['Core_recompiled_by_host']is False,
                'caller build did not finish exact construction')
        require(terminal['state']=='succeeded' and type(terminal['exit_code'])is int and terminal['exit_code']==0
                and terminal['output_complete']is True and terminal['output_durable']is True
                and terminal['timed_out']is False and terminal['automatic_retry']is False,
                'caller owner authoritative terminal is incomplete')
        require(pin(records['original-prepared-manifest.json'])==PREPARED
                and pin(records['android-compiler-report.json'])==DEVICE_REPORT,'original source/device binding changed')
        original=strict(records['original-prepared-manifest.json']);native=strict(records['android-compiler-report.json'])
        specs=strict(records['SCENARIOS.json'])
        require(pin(records['SCENARIOS.json'])==original['payloads']['SCENARIOS.json'],'original scenario bytes changed')
        require(len(specs)==34 and len({s['name']for s in specs})==34
                and sum(len(s['rows'])for s in specs if s['expected_returncode']==0)==354
                and sum(s['expected_returncode']==134 for s in specs)==25
                and sum(s['expected_returncode']in(11,38)for s in specs)==2,'incomplete original matrix')
        compiled={r['name']:r for r in build['results']};native_rows={r['name']:r for r in native['cases']if 'actual_object'in r}
        require(set(compiled)==set(native_rows)=={s['name']for s in specs},'object matrix differs')
        inputs=root/'inputs';inputs.mkdir(mode=0o700)
        for name,raw in records.items():
            p=inputs/name;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True);create(p,raw);p.chmod(0o400);retained(p)
        require(retained(Path(__file__).resolve(strict=True))==records['source/execute_device.py'],
                'actual device consumer differs from frozen source')
        sys.path.insert(0,str(inputs/'python'))
        from hepta.clang_capture import run_bounded,CaptureRejected
        from hepta.object_symbols import inspect_object_symbols
        from hepta.hia_aarch64_elf import inspect_synthetic_aarch64_elf
        for s in specs:
            name=s['name'];require(re.fullmatch('[a-z][a-z0-9-]+',name),'unsafe scenario name')
            core=records[name+'/core.o'];binary=records['programs/'+name+'.elf']
            require(pin(core)==original['payloads'][name+'/core.o']==native_rows[name]['actual_object']==compiled[name]['core_object'],
                    'target Core is not the original actual Android HIA object')
            require(pin(binary)=={k:compiled[name]['final_elf'][k]for k in('bytes','sha256')},'linked target differs')
            exports=sorted({r['name']for r in s['rows']});syms=inspect_object_symbols(core,'ELF64',183)
            require(syms['defined']==frozenset(exports) and syms['undefined']<={'calloc','free'},'Core symbol inventory differs')
            require(inspect_synthetic_aarch64_elf(binary,tuple(exports)+('calloc',))==compiled[name]['elf_inventory'],
                    'target ELF structure changed')
        adb=Path(ADB).resolve(strict=True);require(pin(retained(adb))==ADB_PIN,'adb actual bytes changed')
        report.update(input_archive=pin(payload),input_manifest=pin(manifest_raw),caller_build_report=pin(records['caller-build-report.json']),
                      original_compiler_report=DEVICE_REPORT,source_relation=manifest['source_relation'])
        def command(label,args,*,seconds=25,effect=False,expected=None):
            budget();folder=root/'commands'/(str(len(report['commands'])).zfill(3)+'-'+label);folder.mkdir()
            argv=[str(adb),'-s',SERIAL,*args]
            intent={'argv':argv,'maximum_seconds':seconds,'effect':effect,'automatic_retries':0}
            create(folder/'INTENT.json',canonical(intent));started=time.monotonic_ns()
            try:
                r=run_bounded(argv,cwd=root,timeout=min(seconds,deadline-time.monotonic()),stdout_limit=65536,stderr_limit=1048576)
            except BaseException as error:
                if effect:report['unknown_effect']=True
                c=getattr(error,'capture',None);out=getattr(c,'stdout',None);err=getattr(c,'stderr',None)
                if out is not None:create(folder/'stdout',out)
                if err is not None:create(folder/'stderr',err)
                report['commands'].append(dict(intent,label=label,complete=False,transport_outcome='unknown'if effect else'failed',
                    error=repr(error),returncode=getattr(c,'returncode',None),stdout=None if out is None else pin(out),
                    stderr=None if err is None else pin(err),elapsed_ns=time.monotonic_ns()-started))
                progress();raise
            create(folder/'stdout',r.raw_stdout);create(folder/'stderr',r.raw_stderr)
            row=dict(intent,label=label,returncode=r.returncode,complete=True,stdout=pin(r.raw_stdout),stderr=pin(r.raw_stderr),
                     elapsed_ns=time.monotonic_ns()-started)
            try:remaining=os.waitpid(-1,os.WNOHANG)
            except ChildProcessError:row['terminal_ECHILD']=True
            else:row.update(terminal_ECHILD=False,remaining_child=list(remaining))
            report['commands'].append(row);create(folder/'RESULT.json',canonical(row));progress()
            require(row['terminal_ECHILD'],'adb command left a child')
            if effect and (r.returncode==255 or r.raw_stderr):report['unknown_effect']=True
            if expected is not None:require(r.returncode==expected and not r.raw_stderr,'device command failed: '+label)
            return r
        facts={}
        for label,args in [('state',['get-state']),('machine',['shell','uname','-m']),('kernel',['shell','uname','-r']),
                           ('model',['shell','getprop','ro.product.model']),('abi',['shell','getprop','ro.product.cpu.abilist']),
                           ('sdk',['shell','getprop','ro.build.version.sdk'])]:
            facts[label]=command('device-'+label,args,expected=0).raw_stdout.decode().strip()
        require(facts==native['device_before'],'actual device identity differs from native compilation device')
        report['device_before']=facts
        command('create-private-root',['shell','mkdir','-m','700',DEVICE_ROOT],effect=True,expected=0)
        command('upload-all-34',['push',str(inputs/'programs'),DEVICE_ROOT+'/'],seconds=45,effect=True,expected=0)
        paths=[DEVICE_ROOT+'/programs/'+s['name']+'.elf'for s in specs]
        command('admit-mode',['shell','chmod','700',*paths],effect=True,expected=0)
        def device_hashes(label):
            raw=command(label,['shell','/system/bin/toybox','sha256sum',*paths],expected=0).raw_stdout
            rows={}
            for line in raw.decode('ascii').splitlines():
                parts=line.split();require(len(parts)==2 and re.fullmatch('[0-9a-f]{64}',parts[0])and parts[1]not in rows,'bad device hash inventory')
                rows[parts[1]]=parts[0]
            require(rows=={p:pin(records['programs/'+s['name']+'.elf'])['sha256']for p,s in zip(paths,specs)},'device image bytes differ')
            return raw
        before=device_hashes('device-all-images-before')
        for s,path in zip(specs,paths):
            r=command('execute-'+s['name'],['shell','-T','/system/bin/toybox','timeout','-s','KILL','25',path],seconds=30,effect=True)
            require(not r.raw_stderr,'finite application emitted stderr')
            observed=parse_output(s,r.raw_stdout,r.returncode)
            report['results'].append(dict(observed,name=s['name'],actual_status=r.returncode,
                actual_stdout=pin(r.raw_stdout),core_object=compiled[s['name']]['core_object'],
                final_elf=pin(records['programs/'+s['name']+'.elf'])))
            progress()
        require(device_hashes('device-all-images-after')==before,'device images changed')
        require(command('device-final-state',['get-state'],expected=0).raw_stdout.strip()==b'device','device disconnected')
        for path,row in frozen.items():budget();require(capture(Path(path))[1]==row,'input/tool/source changed: '+path)
        require(len(report['results'])==34 and sum(len(r['cases'])for r in report['results']if r['original_reference_status']==0)==354
                and sum(r['actual_status']==133 for r in report['results'])==25
                and sum(r['actual_status']in(11,38)for r in report['results'])==2 and not report['unknown_effect'],
                'full application denominator or transport outcome differs')
        budget();report.update(passed=True,target_application_execution=True,all_inputs_and_images_before_after_equal=True)
    except BaseException:
        report['error']=traceback.format_exc()
    report['elapsed_seconds_before_terminal_write']=time.monotonic()-began
    report['frozen_inputs']=frozen
    create(root/'REPORT.json',canonical(report))
    print(json.dumps({'passed':report['passed'],'completed_scenarios':len(report['results']),
                      'report':pin((root/'REPORT.json').read_bytes())},sort_keys=True),flush=True)
    if report['passed']:budget()
    return 0 if report['passed']else 1

if __name__=='__main__':raise SystemExit(main())
