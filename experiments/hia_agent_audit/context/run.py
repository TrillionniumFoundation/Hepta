"""Run the local paid search and a fresh, disjoint transfer measurement."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from decide import ROUTES, require, select, audit

MANIFESTS = ('core_json_cli/compiler-manifest.json','scalar_leaf_native/producer-manifest.json',
             'scalar_leaf_immediates_native/producer-manifest.json')


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def freeze(path,value):
    with path.open('x') as stream:
        json.dump(value,stream,indent=2,sort_keys=True,allow_nan=False)
        stream.write('\n')
    return digest(path)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('root','manifests','output'):
        p.add_argument('--'+name,required=True,type=Path)
    p.add_argument('--pins',nargs=3,required=True)
    p.add_argument('--cpu',type=int,required=True)
    a=p.parse_args()
    root=a.root.resolve(strict=True)
    out=a.output.absolute()
    files=[(a.manifests/i).resolve(strict=True) for i in MANIFESTS]
    out.mkdir(mode=0o700)
    os.sched_setaffinity(0,{a.cpu})
    require(os.sched_getaffinity(0)=={a.cpu},'affinity')
    t0=time.monotonic_ns()
    def checkout():
        def git(*args):
            return subprocess.check_output(['git','-C',root,*args],text=True).strip()
        require(not git('status','--porcelain'),'clean source required')
        return git('rev-parse','HEAD')
    head=checkout()
    require([digest(f) for f in files]==a.pins,'unreviewed manifest')
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_core_api import build_optimized_core_selfhost,build_optimized_core_leaf
    from examples.hia_optimized_leaf.propose import propose_leaf_plan
    source=HERE.parent/'scalar/proof.json'
    program=json.loads(source.read_bytes())['images']['candidate']['source']
    core=assemble_program(program)
    context=json.loads((HERE/'context.json').read_bytes())
    require(context.pop('target')=='linux-x86_64' and core.sha256==context['core_sha256'],'context')
    results={}
    for i,name in enumerate(ROUTES):
        path=out/(name+'.so')
        kwargs=dict(manifest=files[i],manifest_sha256=a.pins[i])
        begin=time.monotonic_ns()
        plan=None
        if name=='base':
            r=build_optimized_core_selfhost(core,core,path,kind='shared',**kwargs)
        else:
            spec={**context,'plan_schema':'hepta.hia.scalar-leaf-plan.v'+str(i)}
            if i==1:
                del spec['constant_forms'],spec['operation_forms']
            plan=propose_leaf_plan(core.as_dict(),spec)
            r=build_optimized_core_leaf(core,core,path,machine_plan=plan,**kwargs)
        validation=r['native']['validation']
        b=r['binding']
        require(r['verification']['status']=='verified' and validation['status']=='smt_validated'
                and validation['complete'] is True and b['base_core_sha256']==b['candidate_core_sha256']==core.sha256
                and digest(path)==b['artifact_sha256'] and b['kind']=='shared','unverified artifact')
        queries=[{k:row[k] for k in ('name','result','expected','query_sha256')} for row in validation['obligations']]
        require(len(queries)==5 and all(q['result']==q['expected'] for q in queries),'queries')
        results[name]=dict(plan=plan,binding=b,queries=queries,bytes=path.stat().st_size,
            receipt=freeze(out/(name+'.json'),r),wall_ns=time.monotonic_ns()-begin)
    command=['g++','-std=c++20','-O3','-Wall','-Wextra','-Werror','-o','calls',str(HERE/'calls.cpp'),'-ldl']
    subprocess.run(command,check=True,cwd=out,timeout=60)
    control=digest(out/'calls')
    def check():
        require(control==digest(out/'calls') and all(digest(out/(k+'.so'))==v['binding']['artifact_sha256']
            for k,v in results.items()) and [digest(f) for f in files]==a.pins and checkout()==head,'changed inputs')
    def measure(phase):
        data=subprocess.check_output(['./calls',phase],cwd=out,timeout=180,text=True)
        return [list(map(int,line.split())) for line in data.splitlines()]
    check()
    train=measure('search')
    choice=select(train)
    pin=freeze(out/'selection.json',dict(train=train,choice=choice))
    check()
    elapsed=time.monotonic_ns()-t0
    held=measure(choice['winner']) if choice['winner'] else []
    check()
    require(pin==digest(out/'selection.json'),'selection changed')
    final=dict(head=head, cpu=a.cpu, machine=os.uname().machine,
        model=next(x.split(':',1)[1].strip() for x in Path('/proc/cpuinfo').read_text().splitlines()
                   if x.startswith('model name')), compiler=subprocess.check_output(['g++','--version'],text=True).splitlines()[0],
        inputs={k:digest(HERE/k) for k in ('calls.cpp','decide.py','run.py','context.json')},
        source=digest(source), planner=digest(root/'examples/hia_optimized_leaf/propose.py'),
        caller=control,selection_sha256=pin,results=results,train=train,held=held,
        summary=audit(train,held,elapsed))
    freeze(out/'observation.json',final)
    print(json.dumps(final['summary'],indent=2))


if __name__=='__main__':
    main()
