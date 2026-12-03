"""Run and install the actual native command-wheel tool without Python code.

The oracle/installer/controller are qualification tools. The producer and the
installed producer are the exact HIA-built ELF, run with an empty PATH. This
does not retire or qualify the separate Python import/object API.
"""
from __future__ import annotations
import argparse,hashlib,json,os,resource,subprocess,sys,time
from pathlib import Path
from tools.qualify_native_wheel_archive import package,reference


def digest(body):return hashlib.sha256(body).hexdigest()


def qualify(binary,hiasource,output):
    binary=binary.resolve();hiasource=hiasource.resolve();output=output.resolve()
    output.mkdir(mode=0o700,exist_ok=False)
    original=binary.read_bytes();source=hiasource.read_bytes()
    rows=[(b'hia-wheel-pack',0o500,original),(b'selfhost-source.hepta',0o400,source),(b'empty.dat',0o400,b'')]
    raw=package(rows);expected,_=reference(rows);sha=digest(raw)
    (output/'input.hiapack').write_bytes(raw)
    calls=[]
    def run(name,args,data,code,*,limit=None,close_fd=None,executable=binary):
        def setup():
            if limit is not None:resource.setrlimit(resource.RLIMIT_AS,(limit,limit))
            if close_fd is not None:os.close(close_fd)
        begin=time.monotonic_ns()
        process=subprocess.run([str(executable),*args],input=data,capture_output=True,cwd=output,
                               env={'PATH':'','LC_ALL':'C'},timeout=30,preexec_fn=setup)
        row={'name':name,'argv':[str(executable),*args],'returncode':process.returncode,
             'input_bytes':len(data),'input_sha256':digest(data),'stdout_bytes':len(process.stdout),
             'stdout_sha256':digest(process.stdout),'stderr_bytes':len(process.stderr),
             'stderr_sha256':digest(process.stderr),'wall_ns':time.monotonic_ns()-begin,
             'address_limit':limit,'closed_fd':close_fd}
        calls.append(row)
        (output/f'{name}.stdout').write_bytes(process.stdout)
        (output/f'{name}.stderr').write_bytes(process.stderr)
        (output/'calls.json').write_text(json.dumps(calls,indent=2,sort_keys=True)+'\n')
        assert process.returncode==code,(name,row)
        assert process.stderr==b'',(name,'stderr')
        if code:assert process.stdout==b'',(name,'partial output')
        else:assert process.stdout==expected,(name,'complete archive differs')
        return process
    ok=['--package-sha256',sha]
    run('native',ok,raw,0)
    run('native-600MiB',ok,raw,0,limit=600<<20)
    for name,args in [('missing',[]),('extra',ok+['extra']),('flag',['--package-sha25x',sha]),
                      ('short',['--package-sha256',sha[:-1]]),('long',['--package-sha256',sha+'0']),
                      ('uppercase',['--package-sha256',sha.upper()])]:
        run(name,args,raw,64)
    run('digest',['--package-sha256','0'*64],raw,65)
    run('truncated',ok,raw[:-1],65)
    run('empty',ok,b'',65)
    for name,badrows in [('python-module',[(b'a.py',0o400,b'print(1)')]),('shell-script',[(b'hia',0o500,b'#!/bin/sh\ntrue\n')])]:
        bad=package(badrows);run(name,['--package-sha256',digest(bad)],bad,65)
    run('closed-stdin',ok,b'',74,close_fd=0)
    run('closed-stdout',ok,raw,74,close_fd=1)
    run('native-500MiB',ok,raw,74,limit=500<<20)
    wheel=output/'hia_core-0.3.0-py3-none-linux_x86_64.whl';wheel.write_bytes(expected)
    installed=output/'installed'
    command=[sys.executable,'-m','pip','install','--no-deps','--no-index','--no-compile','--target',str(installed),str(wheel)]
    install=subprocess.run(command,capture_output=True,timeout=60)
    (output/'pip.stdout').write_bytes(install.stdout);(output/'pip.stderr').write_bytes(install.stderr)
    assert install.returncode==0,install.stderr.decode(errors='replace')
    files={}
    for path in sorted(installed.rglob('*')):
        if path.is_file():
            content=path.read_bytes();files[str(path.relative_to(installed))]={'bytes':len(content),'sha256':digest(content),'mode':oct(path.stat().st_mode&0o777)}
            assert path.suffix not in ('.py','.pyc','.pyo','.pth'),path
    installed_binary=installed/'bin/hia-wheel-pack'
    assert installed_binary.read_bytes()==original
    run('installed-native',ok,raw,0,executable=installed_binary)
    assert binary.read_bytes()==original and hiasource.read_bytes()==source
    report={'schema':'hepta.native-command-wheel-process.v1','passed':True,
            'scope':'new native command wheel; original Python import/object API replacement remains unqualified',
            'binary':{'bytes':len(original),'sha256':digest(original)},
            'package':{'bytes':len(raw),'sha256':sha},'wheel':{'bytes':len(expected),'sha256':digest(expected)},
            'calls':calls,'pip':{'command':command,'returncode':install.returncode,
            'stdout_sha256':digest(install.stdout),'stderr_sha256':digest(install.stderr)},
            'installed':files,'empty_path':True,'complete_zip_byte_comparison':True,
            'source_unchanged':True,'whole_native_delivery_qualified':False}
    (output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'passed':True,'calls':len(calls),'wheel':report['wheel'],'no_python_module':True}),flush=True)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--binary',type=Path,required=True)
    p.add_argument('--hia-source',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();qualify(a.binary,a.hia_source,a.output)
