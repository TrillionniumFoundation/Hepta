"""Replay machine-bound values, Lean theorems and independent parameter controls."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('build',type=Path)
    cli.add_argument('allocator',type=Path)
    cli.add_argument('lean',type=Path)
    args=cli.parse_args()
    lean=args.lean.resolve(strict=True)
    version=subprocess.check_output([lean,'--version'], text=True).strip()
    require('version 4.19.0' in version, version)
    p=subprocess.run([sys.executable,'-IB',HERE/'extract.py',args.build,args.allocator],
                     capture_output=True,check=True)
    require(p.stdout == (HERE/'HiaBootValues.lean').read_bytes(), 'changed operands')
    proof = (HERE/'HiaBoot.lean').read_text()
    require(not re.search(r'\b(sorry|admit|axiom|unsafe|native_decide)\b',proof),'proof bypass')
    headers = re.findall(r'^theorem (\w+)',proof, re.M)
    params=p.stdout.decode().split('namespace HiaBoot\n')[1].split('end HiaBoot')[0]
    source=proof.replace('import HiaBootValues\n','').replace('namespace HiaBoot\n',
                                                             'namespace HiaBoot\n'+params)
    controls=dict(capacity=8388609, arena=46137343, machineSkip=15, stopCount=15,
                  objectHeader=7, sourceMax=1048577, imageMax=4194305, linkTemp=29360127)
    with tempfile.TemporaryDirectory() as temp:
        env=dict(os.environ,LEAN_PATH=temp)
        def compile_lean(name, code, success):
            path=Path(temp)/(name+'.lean')
            path.write_text(code)
            p=subprocess.run([lean,'-DwarningAsError=true',path.name],cwd=temp,
                             capture_output=True, text=True,env=env, timeout=60)
            if success:
                require(p.returncode==0 and not p.stderr, p.stdout[:500])
            else:
                require(p.returncode==1 and 'error:' in p.stdout and
                        ('decide' in p.stdout or 'omega' in p.stdout),p.stdout[:500])
            return p.stdout
        audit='\n'.join('#print axioms HiaBoot.'+name for name in headers)
        out=compile_lean('Good',source+'\n'+audit+'\n',True)
        require('sorryAx' not in out and all('HiaBoot.'+name in out for name in headers),out[:200])
        for key,value in controls.items():
            bad,n=re.subn(r'\babbrev '+key+r' : Nat := \d+',
                           f'abbrev {key} : Nat := {value}',source)
            require(n == 1 and bad != source,key)
            compile_lean('Control',bad,False)
    print(json.dumps(dict(lean=version, theorems=headers, count=len(headers),
                          changed_parameters_rejected=controls, readback=p.stderr.decode().strip(),
                          values_sha256=sha256(p.stdout).hexdigest(), proof_sha256=sha256(proof.encode()).hexdigest(),
                          core_axioms=sorted(set(re.findall(r'\[(.*?)\]',out)))),indent=2,sort_keys=True))


if __name__=='__main__':
    main()
