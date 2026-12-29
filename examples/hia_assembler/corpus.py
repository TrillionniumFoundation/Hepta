"""Compare the pinned command and the direct compiler on an entire checkout."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent


def digest(data):
    return sha256(data).hexdigest()


def require(ok,description):
    if not ok:
        raise ValueError(description)


def run(root,build):
    def git(*options):
        return subprocess.check_output(['git','-C',root,*options],text=True).strip()
    root=root.resolve(strict=True)
    build=build.resolve(strict=True)
    head=git('rev-parse','HEAD')
    require(not git('status','--porcelain'),'clean checkout')
    app=build/'bin/hia-as'
    compiler=build/'second/compiler'
    def verify():
        require(git('rev-parse','HEAD')==head and not git('status','--porcelain')
                and app.read_bytes()==(HERE/'hia-as').read_bytes()
                and digest(compiler.read_bytes())=='763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60',
                'changed source or executable')
    verify()
    rows=[]
    skipped=0
    counts={p:Counter() for p in ('exec','flat','elf')}
    with TemporaryDirectory() as folder:
        out=Path(folder)/'new file'
        for name in git('ls-files','--','*.hepta').splitlines():
            path=root/name
            src=path.read_bytes()
            if src.lstrip().startswith(b'{'):
                skipped+=1
                continue
            header,second,*_=src.splitlines()[:2]
            label=header.split()[-1]
            profile='exec' if label==b'selfhost_exec' else (
                'elf' if label==b'selfhost_elf' or second.startswith(b'exports(') else 'flat')
            direct=subprocess.run([compiler],input=src,env={'PATH':''},capture_output=True,timeout=40)
            pair=subprocess.run([app,profile,path,out],env={'PATH':''},capture_output=True,timeout=70)
            require(not direct.stderr and not pair.stdout and not pair.stderr and direct.returncode in (0,2,3)
                    and pair.returncode in (0,2,3) and out.exists()==(pair.returncode==0) and
                    bool(direct.stdout)==(direct.returncode==0),'unexpected status '+name+' '+str(
                    [direct.returncode,pair.returncode,direct.stderr[:60],pair.stderr[:60]]))
            machine=out.read_bytes() if out.exists() else b''
            out.unlink(missing_ok=True)
            require(not any(Path(folder).iterdir()),'retained temporary files')
            if not pair.returncode and not direct.returncode:
                require(machine==direct.stdout,'different images '+name)
                key='identical'
            else:
                key='both_refuse' if pair.returncode and direct.returncode else (
                    'command_only' if direct.returncode else 'direct_only')
            counts[profile][key]+=1
            rows.append(dict(path=name,source=digest(src),profile=profile,direct=direct.returncode,
                command=pair.returncode,outcome=key,bytes=len(machine),image=digest(machine) if machine else None))
            if len(rows)%50==0:
                print(len(rows),counts,file=sys.stderr,flush=True)
    verify()
    return dict(head=head,driver=digest(Path(__file__).read_bytes()),command=digest(app.read_bytes()),
        counts=counts,skipped_json=skipped,programs=len(rows),executed_outputs=False,
        observations_sha256=digest(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()),
        differences=[r for r in rows if r['outcome']!='identical'])


if __name__=='__main__':
    print(json.dumps(run(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
