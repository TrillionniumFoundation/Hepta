"""Recompute the recommendations, holdout results and decision boundaries."""
from hashlib import sha256
from pathlib import Path
import json
import runpy

HERE=Path(__file__).resolve().parent
d=runpy.run_path(str(HERE/'decide.py'))
require=d['require']
read=lambda path: json.loads(path.read_bytes())
digest=lambda path: sha256(path.read_bytes()).hexdigest()


def check():
    src=HERE.parent/'scalar/proof.json'
    leaf=read(HERE.parent/'scalar/explicit-proof.json')['images']
    references={'base':read(src)['images']['candidate'],'reg':leaf['original'],'imm':leaf['candidate']}
    for index in (1,2,3):
        record=read(HERE/f'run{index}.json')
        train=record['train']
        report=record['summary']
        require(record['source']==digest(src) and record['head']=='c53a47f1727609d48b5a8464fc41dfc03d2b9bc7'
            and record['planner']==digest(HERE.parents[2]/'examples/hia_optimized_leaf/propose.py')
            and record['inputs']=={k:digest(HERE/k) for k in ('calls.cpp','decide.py','run.py','context.json')},
            'different sources')
        require(set(record['results'])==set(references) and
            sum(row['wall_ns'] for row in record['results'].values())<report['observed_budget_ns'],
            'cost accounting')
        for k,r in record['results'].items():
            proof=references[k]['binding']
            require(all(r['binding'][key]==proof[key] for key in
                        ('object_sha256','artifact_sha256','candidate_core_sha256','linker_sha256'))
                and r['binding']['base_core_sha256']==proof['candidate_core_sha256']
                and r['plan']==references[k].get('machine_plan')
                and [q['result'] for q in r['queries']]==['sat']+['unsat']*4
                and all(q['expected']==q['result'] for q in r['queries']), 'artifact or plan '+k)
        frozen=json.dumps(dict(train=train,choice=d['select'](train)),indent=2,sort_keys=True)+'\n'
        require(sha256(frozen.encode()).hexdigest()==record['selection_sha256'] and
            d['audit'](train,record['held'],report['observed_budget_ns'])==report,'replay')
        print(index, report['selection']['winner'], report.get('observed_after_search_ns'))
    mock=[[r,j,d['checksum'](False),200-j] for r in range(12) for j in d['DESIGN'][r%6]]
    choice=d['select'](mock)
    require(choice['winner']=='imm' and d['advise'](choice,1,d['BATCH'],0)=='imm' and
        d['advise'](choice,1,d['BATCH'],1)=='retain' and d['advise'](choice,1,d['BATCH'])=='unknown',
        'positive, break-even and unknown')
    flat=[r[:3]+[200] for r in mock]
    require(d['audit'](flat,[],1)['selection']['winner'] is None, 'no improvement')
    for change in [mock[:-1], mock[::-1], [mock[0][:3]+[0]]+mock[1:],
                   [[0,0,True,200]]+mock[1:], [[0,0,0,200]]+mock[1:]]:
        try:
            d['select'](change)
        except ValueError:
            continue
        raise ValueError('corrupted timing accepted')


if __name__=='__main__':
    check()
