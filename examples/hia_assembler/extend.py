"""Reuse an unchanged corpus only after Git, tool and syntax identity checks."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
AUDIT=HERE.parents[1]/'experiments/hia_agent_audit'
sys.path.insert(0,str(AUDIT))
from authoring import authoring


def digest(data):
    return sha256(data).hexdigest()


def need(test,label):
    if not test:
        raise ValueError(label)


def run(root,tool,direct):
    root,tool,direct=[p.resolve(strict=True) for p in (root,tool,direct)]
    def git(*args):
        return subprocess.check_output(['git','-C',root,*args])
    def tree(commit):
        return {row.split(b'\t',1)[1].decode():row.split(b'\t',1)[0] for row in
                git('ls-tree','-rz',commit).split(b'\0') if row}
    old=json.loads((HERE/'standalone-corpus.json').read_bytes())
    new=json.loads((AUDIT/'inventory-a4fa30d.json').read_bytes())
    a,b=tree(old['head']),tree(new['head'])
    def check():
        need(not git('status','--porcelain') and git('rev-parse','HEAD').decode().strip()==new['head']
            and digest(tool.read_bytes())==old['command'] and digest((HERE/'compare.py').read_bytes())==old['driver']
            and digest(direct.read_bytes())=='763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60',
            'source or tool')
    check()
    prior={k for k in a if k.endswith('.hepta')}
    added=sorted(k for k in b if k.endswith('.hepta') and k not in a)
    need(len(prior)==old['programs']+old['counts']['json_separate'] and
        all(b.get(k)==a[k] for k in a if k.endswith('.hepta') or k.startswith('hepta/') or
            k.endswith('hia_agent_audit/authoring.py')),'prior corpus or parser changed')
    sys.path.insert(0,str(root))
    from hepta import hia_agent_assembly as asm
    records=[]
    with tempfile.TemporaryDirectory() as work:
        def call(binary,data):
            r=subprocess.run([binary],input=data,capture_output=True,cwd=work,env={'PATH':''},timeout=30)
            need(not r.stderr and r.returncode in (0,2,3) and bool(r.stdout)==(r.returncode==0),'execution')
            return dict(code=r.returncode,bytes=len(r.stdout),sha256=digest(r.stdout) if r.stdout else None)
        for name in added:
            raw=(root/name).read_bytes()
            core=asm.assemble_program(raw)
            v1,v2,_=authoring(core,asm)
            output=call(tool,raw)
            need(output==call(tool,v2.encode())==call(direct,v1.encode()),'result '+name)
            records.append(dict(path=name,source=digest(raw),core=core.sha256,output=output))
    check()
    return dict(head=new['head'],parent_trial=old['head'],unchanged_assembly=old['programs'],
                skipped_json=old['counts']['json_separate'],added=records,driver=digest(Path(__file__).read_bytes()),
                identical=old['counts']['identical']+sum(not r['output']['code'] for r in records),
                all_refused=old['counts']['all_refused']+sum(bool(r['output']['code']) for r in records),
                generated_outputs_executed=False)


if __name__=='__main__':
    print(json.dumps(run(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
