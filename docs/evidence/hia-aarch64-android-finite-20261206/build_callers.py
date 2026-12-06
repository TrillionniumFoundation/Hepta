"""Build unchanged finite C callers around actual Android-native HIA objects.

This is an explicit NDK development profile, separate from the original GNU
native-Linux consumer. The only compiler input is each frozen runtime.c. Core
objects must be the exact outputs retained from the named Android HIA run.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import importlib
import io
import json
import os
import platform
import stat
import struct
import sys
import tarfile
import time
import traceback

SCHEMA = 'hia.aarch64.android-native-finite-callers.ndk.v1'
DENOMINATORS = {'scenarios':34,'positive_calls':354,'trap_processes':25,'negative_controls':2}
PREPARED = {'bytes':55461,'sha256':'a08f2a6e8970b9736c7180e5b2543fc869ca4102119704f3271aa6c4326c0ac2'}
DEVICE_REPORT = {'bytes':68495,'sha256':'a9fd3451287de69d2889c36a7a07449ec45d14bd5d4d9eed85f60163886ead9b'}
NDK_ROOT = Path('/Users/qianqi/Library/Android/sdk/ndk/28.2.13676358')
NDK_BIN = NDK_ROOT / 'toolchains/llvm/prebuilt/darwin-x86_64/bin'
TOOLS = {
    'clang':{'bytes':172733264,'sha256':'ff1800041e683dd1c51ce470a291669a67d6cdee1258c409db33c4124dd175f6'},
    'ld.lld':{'bytes':115866400,'sha256':'c2c9ee417b5ca7f976d4d02af44f6086d755b39650e729703e1eca9c619fe398'},
}
PROPERTIES = {'bytes':108,'sha256':'84bef2c605bb263571c299f1eef3307ff58f741710f8cce514cb525b28567f41'}
RUNTIME_EXPORTS = frozenset({'malloc','calloc','free','abort','memcpy','memmove','memset','_start'})
C_FLAGS = ['--target=aarch64-linux-gnu','-x','c','-std=c11','-ffreestanding','-nostdinc',
           '-fno-builtin','-fno-stack-protector','-fno-pie','-fno-asynchronous-unwind-tables',
           '-fno-unwind-tables','-O2','-Wall','-Wextra','-Werror']
LD_FLAGS = ['-m','aarch64linux','-static','-z','noexecstack']

def require(ok, why):
    if not ok:
        raise ValueError(why)

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()+b'\n'

def strict(raw):
    def pairs(rows):
        value={}
        for k,v in rows:
            require(k not in value,'duplicate JSON field');value[k]=v
        return value
    def bad(value):
        raise ValueError('nonfinite JSON '+value)
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=bad)

def pin(raw):
    return {'bytes':len(raw),'sha256':sha256(raw).hexdigest()}

def stable(s):
    return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]

def capture(path, cap=16<<20):
    p=Path(path)
    require(p.is_absolute() and p.parent.resolve(strict=True)==p.parent,'indirect input path')
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
    try:
        before=os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and 0<=before.st_size<=cap,'input kind/size/link count')
        pieces=[];left=before.st_size
        while left:
            b=os.read(fd,min(left,1<<20));require(bool(b),'short input');pieces.append(b);left-=len(b)
        require(not os.read(fd,1),'input grew')
        require(stable(before)==stable(os.fstat(fd))==stable(p.lstat()),'input changed while captured')
        raw=b''.join(pieces)
        return raw,{'path':str(p),**pin(raw),'descriptor':stable(before)}
    finally:
        os.close(fd)

def create(path, raw):
    with Path(path).open('xb') as f:
        f.write(raw);f.flush();os.fsync(f.fileno())

def safe_members(raw):
    result={}
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:xz') as archive:
        for m in archive:
            p=Path(m.name)
            require(m.isfile() and not p.is_absolute() and '..' not in p.parts and m.name not in result,
                    'unsafe archive member')
            require(0<=m.size<=16<<20,'oversized archive member')
            b=archive.extractfile(m).read();require(len(b)==m.size,'truncated archive member');result[m.name]=b
    return result

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--input',type=Path,required=True);ap.add_argument('--input-sha256',required=True)
    ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args()
    began=time.monotonic();deadline=began+600
    output=args.output.absolute()
    require(not os.path.lexists(output) and output.parent.resolve(strict=True)==output.parent,'new private output required')
    os.umask(0o077);output.mkdir(mode=0o700)
    report={'schema':SCHEMA,'passed':False,'scope':'NDK_C_CALLER_CONSTRUCTION_ONLY',
            'original_GNU_consumer_qualified':False,'target_execution_observed':False,
            'installed_package_qualified':False,'MCP_qualified':False,
            'Core_codegen':'actual_Android_HIA_outputs_only','Core_recompiled_by_host':False,
            'automatic_retries':0,'work_seconds':600,'commands':[],'results':[],
            'denominators':DENOMINATORS,'tool_flags':{'C':C_FLAGS,'linker':LD_FLAGS},
            'controller_cpu_quota_enforced':False,'controller_memory_quota_enforced':False}
    frozen={};tool_rows={}
    def budget():
        require(time.monotonic()<deadline,'original declared 600-second construction budget exceeded')
    def retain(path, cap=16<<20):
        raw,row=capture(path,cap);frozen[str(path)]=row;return raw
    def snapshot():
        budget()
        name=output/('progress-'+str(len(report['commands'])).zfill(3)+'-'+str(len(report['results'])).zfill(2)+'.json')
        if not name.exists():create(name,canonical(report))
    try:
        require(sys.platform=='darwin' and platform.machine()=='arm64' and sys.version_info>=(3,13),
                'actual Mac ARM64 Python 3.13+ owner required')
        require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'Python -I -B required')
        payload=retain(args.input.absolute(),2<<20)
        require(pin(payload)['sha256']==args.input_sha256,'input archive pin differs')
        records=safe_members(payload);manifest_raw=records['MANIFEST.json'];manifest=strict(manifest_raw)
        require(manifest['schema']=='hia.android.finite.caller-input.v1','wrong construction input domain')
        require({n:pin(b)for n,b in records.items()}==dict(manifest['files'],**{'MANIFEST.json':pin(manifest_raw)}),
                'complete input member set or bytes differ')
        require(manifest['denominators']==DENOMINATORS,'scenario denominator differs')
        require(pin(records['original-prepared-manifest.json'])==PREPARED and pin(records['android-compiler-report.json'])==DEVICE_REPORT,
                'original producer/actual-device reports differ')
        prepared=strict(records['original-prepared-manifest.json']);device=strict(records['android-compiler-report.json'])
        require(prepared['denominators']==DENOMINATORS and device['passed'] is True
                and device['native_host_compilation'] is True and device['unknown_effect'] is False
                and device['positive_object_comparisons']==34 and device['native_negative_controls']==4,
                'native input relationship is incomplete')
        specs=strict(records['SCENARIOS.json'])
        require(pin(records['SCENARIOS.json'])==prepared['payloads']['SCENARIOS.json'],'frozen scenarios differ')
        require(len(specs)==34 and len({s['name']for s in specs})==34,'not all original scenarios')
        require(sum(len(s['rows'])for s in specs if s['expected_returncode']==0)==354
                and sum(s['expected_returncode']==134 for s in specs)==25
                and sum(s['expected_returncode']in(11,38)for s in specs)==2,'independent denominator mismatch')
        device_rows={x['name']:x for x in device['cases'] if 'actual_object'in x}
        require(set(device_rows)=={s['name']for s in specs},'device object set differs')
        inputs=output/'inputs';inputs.mkdir(mode=0o700)
        for name,raw in records.items():
            p=inputs/name;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True);create(p,raw);p.chmod(0o400);retain(p)
        require(retain(Path(__file__).resolve(strict=True))==records['source/build_callers.py'],
                'executing builder differs from its frozen input')
        python=Path(sys.executable).resolve(strict=True)
        python_row=capture(python,256<<20)[1]
        require({k:python_row[k]for k in('bytes','sha256')}==manifest['python']['executable'],'selected interpreter differs')
        frozen[str(python)]=python_row
        framework=Path(manifest['python']['framework_path']);raw,row=capture(framework,256<<20)
        require(pin(raw)==manifest['python']['framework'],'Python framework differs');frozen[str(framework)]=row
        report['python']={'executable':python_row,'framework':row,'version':sys.version}
        require(pin(retain(NDK_ROOT/'source.properties'))==PROPERTIES,'NDK source.properties differs')
        for name,want in TOOLS.items():
            p=(NDK_BIN/name).resolve(strict=True);raw,row=capture(p,256<<20)
            require(pin(raw)==want and os.access(p,os.X_OK),'actual NDK executable differs')
            tool_rows[name]=row;frozen[str(p)]=row
        report['tools']=tool_rows;report['input_manifest']=pin(manifest_raw);report['input_archive']=pin(payload)
        report['source_relation']=manifest['source_relation']
        tmp=output/'tmp';tmp.mkdir(mode=0o700)
        os.environ.clear();os.environ.update({'PATH':str(NDK_BIN)+':/usr/bin:/bin','LANG':'C','LC_ALL':'C',
                                             'TMPDIR':str(tmp),'PYTHONDONTWRITEBYTECODE':'1'})
        sys.path.insert(0,str(inputs/'python'))
        from hepta.clang_capture import run_bounded, CaptureRejected
        from hepta.object_symbols import inspect_object_symbols
        from hepta.hia_aarch64_elf import inspect_synthetic_aarch64_elf
        commands=output/'commands';commands.mkdir()
        def run(label,argv,seconds):
            budget();folder=commands/(str(len(report['commands'])).zfill(3)+'-'+label);folder.mkdir()
            intent={'argv':argv,'cwd':str(output),'timeout_seconds':seconds,'stdout_limit':65536,'stderr_limit':1048576}
            create(folder/'INTENT.json',canonical(intent));start=time.monotonic_ns()
            try:
                result=run_bounded(argv,cwd=output,timeout=min(seconds,deadline-time.monotonic()),stdout_limit=65536,stderr_limit=1048576)
            except CaptureRejected as error:
                captured=getattr(error,'capture',None)
                out=getattr(captured,'stdout',b'') if captured else b'';err=getattr(captured,'stderr',b'') if captured else b''
                create(folder/'stdout',out);create(folder/'stderr',err)
                report['commands'].append(dict(intent,label=label,complete=False,error=str(error),cleanup_error=getattr(error,'capture_error',None),
                    returncode=getattr(captured,'returncode',None),stdout=pin(out),stderr=pin(err),elapsed_ns=time.monotonic_ns()-start))
                snapshot();raise
            except BaseException as error:
                report['commands'].append(dict(intent,label=label,complete=False,error=repr(error),
                    returncode=None,stdout=None,stderr=None,observed_output_available=False,
                    elapsed_ns=time.monotonic_ns()-start))
                snapshot();raise
            create(folder/'stdout',result.raw_stdout);create(folder/'stderr',result.raw_stderr)
            row=dict(intent,label=label,complete=True,returncode=result.returncode,stdout=pin(result.raw_stdout),stderr=pin(result.raw_stderr),elapsed_ns=time.monotonic_ns()-start)
            try:remaining=os.waitpid(-1,os.WNOHANG)
            except ChildProcessError:row['terminal_ECHILD']=True
            else:row.update(terminal_ECHILD=False,remaining_child=list(remaining))
            report['commands'].append(row);create(folder/'RESULT.json',canonical(row));snapshot()
            require(row['terminal_ECHILD'],'command left a child')
            require(result.returncode==0,'finite caller tool failed: '+label)
            return result
        run('clang-version',[tool_rows['clang']['path'],'--version'],10)
        run('linker-version',[tool_rows['ld.lld']['path'],'--version'],10)
        for spec in specs:
            name=spec['name'];folder=output/name;folder.mkdir()
            for leaf in('core.o','runtime.c','link.ld'):
                raw=records[name+'/'+leaf]
                require(pin(raw)==prepared['payloads'][name+'/'+leaf],'original prepared input differs')
                create(folder/leaf,raw);retain(folder/leaf)
            core=records[name+'/core.o']
            require(pin(core)==device_rows[name]['actual_object']==device_rows[name]['expected_object'],
                    'Core is not the actual Android HIA output')
            require(core==records['actual-device-outputs/'+name+'.o'],'actual device stream differs')
            exports=sorted({row['name']for row in spec['rows']})
            symbols=inspect_object_symbols(core,'ELF64',183)
            require(symbols['defined']==frozenset(exports) and symbols['undefined']<={'calloc','free'},'Core ABI differs')
            runtime=folder/'runtime.o';binary=folder/'program.elf'
            run('compile-'+name,[tool_rows['clang']['path'],*C_FLAGS,'-c',str(folder/'runtime.c'),'-o',str(runtime)],35)
            raw,rr=capture(runtime);abi=inspect_object_symbols(raw,'ELF64',183)
            require(abi['defined']==RUNTIME_EXPORTS and abi['undefined']==frozenset(exports),'finite C caller ABI differs')
            frozen[str(runtime)]=rr
            run('link-'+name,[tool_rows['ld.lld']['path'],*LD_FLAGS,'-T',str(folder/'link.ld'),str(folder/'core.o'),str(runtime),'-o',str(binary)],45)
            raw,br=capture(binary);shape=inspect_synthetic_aarch64_elf(raw,tuple(exports)+('calloc',))
            require(os.access(binary,os.X_OK),'linked raw ELF not executable');frozen[str(binary)]=br
            report['results'].append({'name':name,'core_object':pin(core),'runtime_object':rr,'final_elf':br,'elf_inventory':shape,
                                      'original_reference_returncode':spec['expected_returncode'],
                                      'native_linux_signal':5 if spec['expected_returncode']==134 else None,
                                      'expected_adb_status':133 if spec['expected_returncode']==134 else spec['expected_returncode']})
            snapshot()
        require(len(report['results'])==34 and len(report['commands'])==70,'incomplete construction matrix')
        for path,row in frozen.items():
            budget();require(capture(Path(path),256<<20)[1]==row,'captured input/tool/output changed: '+path)
        budget();report.update(passed=True,all_inputs_tools_outputs_before_after_equal=True)
    except BaseException:
        report['error']=traceback.format_exc()
    report['elapsed_seconds_before_terminal_write']=time.monotonic()-began
    report['frozen_inputs']=frozen
    create(output/'REPORT.json',canonical(report))
    print(json.dumps({'passed':report['passed'],'completed_scenarios':len(report['results']),
                      'report':pin((output/'REPORT.json').read_bytes())},sort_keys=True),flush=True)
    if report['passed']:
        budget()  # A late final write/print must not return a successful owner.
    return 0 if report['passed'] else 1

if __name__=='__main__':
    raise SystemExit(main())
