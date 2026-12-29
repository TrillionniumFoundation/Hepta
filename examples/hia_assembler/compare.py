"""Exercise original assembly and compact v2 spelling through the single-file filter."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'experiments/hia_agent_audit'))
from authoring import authoring


def digest(raw):
    return sha256(raw).hexdigest()


def require(ok,description):
    if not ok:
        raise ValueError(description)


def trial(root,builder,app):
    root=root.resolve(strict=True)
    builder=builder.resolve(strict=True)
    app=app.resolve(strict=True)
    def git(*args):
        return subprocess.check_output(['git','-C',root,*args],text=True).strip()
    head=git('rev-parse','HEAD')
    def check():
        require(git('rev-parse','HEAD')==head and not git('status','--porcelain')
            and digest(builder.read_bytes())=='763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60'
            and digest(app.read_bytes())=='6fad199ad6e0f7b7c0e1bc3cc893d4c6b04146bf83995b8cea0f0fa2feec9cd4',
            'source or executable')
    check()
    sys.path.insert(0,str(root))
    from hepta import hia_agent_assembly as asm
    rows=[]
    counts=Counter()
    with TemporaryDirectory() as cwd:
        def call(tool,raw):
            r=subprocess.run([tool],input=raw,capture_output=True,timeout=30,cwd=cwd,env={'PATH':''})
            require(r.returncode in (0,2,3) and not r.stderr and bool(r.stdout)==(r.returncode==0),'process state')
            return [r.returncode,len(r.stdout),digest(r.stdout) if r.stdout else None]
        for name in git('ls-files','--','*.hepta').splitlines():
            source=(root/name).read_bytes()
            if source.lstrip().startswith(b'{'):
                counts['json_separate']+=1
                continue
            core=asm.assemble_program(source)
            v1,v2,_=authoring(core,asm)
            require(asm.assemble_program(v2.encode()).sha256==core.sha256,'round trip '+name)
            base=call(builder,v1.encode())
            original=call(app,source)
            compact=call(app,v2.encode())
            successes=[out for out in [base,original,compact] if out[0]==0]
            require(not successes or all(item==successes[0] for item in successes),'different bytes '+name)
            key=('identical' if len(successes)==3 else 'all_refused' if not successes else 'partial')
            counts[key]+=1
            rows.append(dict(path=name,source=digest(source),core=core.sha256,v2=digest(v2.encode()),
                direct_v1=base,standalone_original=original,standalone_v2=compact,outcome=key))
            if len(rows)%50==0:
                print(len(rows),dict(counts),file=sys.stderr,flush=True)
    check()
    return dict(head=head,driver=digest(Path(__file__).read_bytes()),command=digest(app.read_bytes()),
        programs=len(rows),counts=counts,outputs_executed=False,
        records_sha256=digest(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()),
        differences=[r for r in rows if r['outcome']!='identical'])


if __name__=='__main__':
    print(json.dumps(trial(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
