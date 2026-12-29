"""Use the nine additions as programs and compare both hosts with independent references."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
COST=HERE.parent/'hia_agent_costs'
sys.path[:0]=[str(HERE),str(COST)]
from refresh import CURRENT,ROOT,ARM,STATUS,START,END,QEMU,files_at,identity,pin,emit,need
from execute import fixed
from check_batch import oracle
from batch_plan import freeze,frame

LOCK='52aa5069df7271f970e60202e853356df2aae274377ba352cad87e2ce8fc9911'
OLD='36fd3085f05287ce724f645ac62d9ddc387a087b29d7600776485620e78375cb'
NEW='8997e7f4dee909f0270be242351473e75f687d3b82683f36f56b0d7fc6607283'


def run(qemu,images,previous,render):
    fixed(qemu,QEMU)
    old=fixed(previous,ARM)[START:END]
    material=fixed(render,'8c06a14c5316a537676fc1fb25c182789959bbde055c565d5bc3bbbc0ead6366')
    docs=json.loads(fixed(HERE/'refresh.json',LOCK))
    need(docs['head']==CURRENT and docs['arm']==STATUS,'base')
    files=files_at(CURRENT)[1]
    toggle=files['experiments/hia_a64_assembler/toggle.hepta']
    rows={}
    for row in docs['changes']:
        path=row['path']
        source=files[path]
        need(pin(source)==row['source'],path)
        values=[]
        with TemporaryDirectory() as tmp:
            commands=[]
            for host,rec in [('x86',row['x'][0]),('arm',row['arm'])]:
                f=Path(tmp)/host
                b=fixed(images/(row['source']+'-'+host),rec[2])
                need(identity(b)==rec and rec[0]=='executable',path)
                f.write_bytes(b)
                f.chmod(0o500)
                commands.append([qemu,f] if host=='arm' else [f])
            image=b
            def trial(label,data,digest):
                a,c=(emit(cmd,data,tmp) for cmd in commands)
                need(a==c and a[0]==0 and pin(a[1])==digest,path+' '+label+' '+pin(a[1]))
                values.append(dict(label=label,input=pin(data),output=digest,size=len(a[1])))
            if path.endswith('/body.hepta'):
                key='nominal_json' if '/composite/' in path else 'assembly_renderer'
                data=files['examples/hia_bootstrap/'+key+'.hepta']
                trial('remove header',data,pin(data.split(b'\n',1)[1]))
            elif path.endswith('/author.hepta'):
                data=material+fixed(ROOT/Path(path).with_name('gate.hia.inc'),
                                    '3feb9a479c41dd3786b5dbee7ecc2abdeabc145ffa3a6f5e58d441db630e7b52')
                trial('install version gate',data,'a1b6eb47fa5dbcc28cd4b360fd24cb8ed4c9d3094c5e2a0786198e47fa763ca8')
            elif path.endswith('/plan.hepta'):
                jobs=json.loads((COST/'forecast.json').read_bytes())['forecasts'].values()
                rates=freeze()
                data=b''.join(frame(j['request'],rates) or b'' for j in jobs)
                need(len(data)==3920,'ten jobs')
                trial('select plans',data,pin(oracle(data)))
            else:
                same=path.endswith('/status.hepta')
                trial('toggle',toggle,NEW if same else OLD)
                expected=image if same else image[:START]+old+image[END:]
                trial('rebuild AArch64 tool',source,pin(expected))
            need(sorted(p.name for p in Path(tmp).iterdir())==['arm','x86'],'files')
        rows[path]=values
    count=sum(map(len,rows.values()))
    need(len(rows)==9 and count==14,'coverage')
    return dict(schema='hia.experimental.added-pair.v1',checker=pin(Path(__file__).read_bytes()),head=CURRENT,
                input_manifest=LOCK,pairs=count,programs=len(rows),results=rows,emulator=QEMU,
                physical=False,full_semantic_equivalence=False)


if __name__=='__main__':
    print(json.dumps(run(*(Path(s).resolve() for s in sys.argv[1:])),sort_keys=True,indent=2))
