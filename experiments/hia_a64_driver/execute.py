"""Compare complete processes for all pinned selfhost_exec programs. Status 0 is counted separately."""
from collections import Counter
from pathlib import Path
import json
import struct
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from replay import ROOT,HEAD,QEMU,files_at,need,pin

LOCK='489376b80779002d5b42a3d20cc21fb178197e4c6b765d129000c3051345c4c7'
SIMPLE=(b"hia-asm.v1 hepta.hia.program.v9 test\nfn f0() -> (u32) effects() entry(b0)\nblock b0()\n"
        b'  v0:u32 = const() {"value":1234}\n  ret(v0)\nend\n')
RECORD=b'{"schema":"hepta.hia.program.v9","module":"test_records","functions":[{"name":"f0","op":"call","out":[],"attrs":{"function":"f1"}}]}'
PACKETS={
    'blocks.input':'adf90ee6895ea8183686f44c048737909cd87f2e668680bcfa9006aaa564c1e2',
    'borrowed.input':'389c13593cf7327bd28c4bf036a6d1f7bb8bac4d33277a640c79867d4e3039cc',
    'exports.input':'890fd35874f772e260655f29e51c1dca63538cdfafa551b59eed7dd3307cce24',
    'legacy.input':'762db2450c0fb8c1f0c79601cd8399b4b09ba52dd9915e032ca7cc1fa1a85a60',
    'shared.input':'880d202ca98ab6863b112577d30bf30bb6e335660c5eb8feff926fc03fc4844c',
    'tuples.input':'6455bc69114ef1d3523d6df6cfe63f543390c6bdd9988eed39e6e53c68efcc2b',
    'wide.input':'312b930f757e2f15e38612d7ef776801cb2adc74d88c761ee4a604b509304bad',
    'frontend.request':'01a99d6d2caaa1490bce6d4cc7ba33057b972feda894199b7aa27e3cfae4d95a',
    'layout.request':'3bb99071bf4ebb29db020763822a1584934a5edaea24e5324a094cce67829405',
}


def fixed(p,expected):
    data=p.read_bytes()
    need(pin(data)==expected,p.name)
    return data


def cases(path,files,build):
    yield 'empty',b''
    yield 'simple',SIMPLE
    yield 'record',RECORD
    yield 'bounded',struct.pack('<QQQ',3,24,8)+bytes(range(64))
    if path.startswith('examples/hia_selfhost_capacity/'):
        name=Path(path).parent.name
        items=['layout.request','frontend.request'] if name=='hia_selfhost_capacity' else [
               ('tuples' if name=='normalize' else name)+'.input']
        for item in items:
            yield item,fixed(build/item,PACKETS[item])
    if path.startswith('experiments/hia_a64_'):
        yield 'toggle',files['experiments/hia_a64_assembler/toggle.hepta']
    if path.endswith('/trial.hepta'):
        yield 'bulk',struct.pack('>6Q',12,11,173,70,79,113)+bytes(range(256))
    if path.endswith('/score.hepta'):
        table=json.loads((HERE.parent/'hia_agent_costs/forecast.json').read_bytes())
        r=table['forecasts']['mixed']['request']
        score=struct.pack('<8s3Q',b'HIACOST1',r['max_changes'],r['budget_ns'],r['fixed_ns'])
        for i,p in enumerate(table['calibration']['programs']):
            f=p['observed_min_saving_ns']
            score+=struct.pack('<5Q',r['chain_batches'][i],r['free_batches'][i],f['chain'],f['free'],r['incremental_ns'][i])
        need(pin(score)=='65e3ac4351ea0170596efe6f1181e653d08508c396f01ff1c4a1781f59066986','input')
        yield 'mixed',score
    if path.endswith('/cli_frame.hepta'):
        yield 'framed',bytes(9)+SIMPLE
    if path.endswith('/selector.hepta'):
        yield 'selector',b'f'+files['examples/hia_bootstrap/agent_response_schema.hepta']


def run(qemu,images,build):
    fixed(qemu,QEMU)
    docs=json.loads(fixed(HERE/'explicit.json',LOCK))
    _,files=files_at(HEAD)
    summary=Counter()
    rows=[]
    differing=[]
    positive=[]
    for i,r in enumerate(docs['rows']):
        path=r['path']
        need(pin(files[path])==r['sha256'],path)
        with tempfile.TemporaryDirectory() as tmp:
            loc=Path(tmp)
            for k in ('x86','arm'):
                data=fixed(images/r[k]['file'],r[k]['sha256'])
                (loc/k).write_bytes(data)
                (loc/k).chmod(0o500)
            def go(cmd,raw):
                p=subprocess.run(cmd,input=raw,capture_output=True,timeout=60,cwd=tmp,env={'PATH':''})
                need(not p.stderr and (0<=p.returncode<=255 or (p.returncode==-4 and not p.stdout)) and len(p.stdout)<=1048576,path+str(p.returncode))
                return p.returncode,p.stdout
            ok=0
            for name,data in cases(path,files,build):
                x=go([loc/'x86'],data)
                a=go([qemu,loc/'arm'],data)
                def outcome(p):
                    return [p[0],len(p[1]),pin(p[1])]
                row=[path,name,pin(data),outcome(x),outcome(a)]
                if x!=a:
                    differing.append(row)
                    print('difference',path,name,x[0],a[0],file=sys.stderr,flush=True)
                elif x[0]==0 and x[1]:
                    ok+=1
                rows.append(row)
                summary[f'{x[0]}-{a[0]}']+=1
            if ok:
                positive.append(path)
            need(sorted(z.name for z in loc.iterdir())==['arm','x86'],path)
        print(i,path,ok,file=sys.stderr,flush=True)
    fixed(qemu,QEMU)
    return dict(schema='hia.experimental.explicit-pair.v1',head=HEAD,images=LOCK,checker=pin(Path(__file__).read_bytes()),
                pairs=len(rows),processes=2*len(rows),status_pairs=summary,programs=len(docs['rows']),
                programs_with_equal_nonempty_success=len(positive),equal_nonempty_success_pairs=sum(
                    x==a and x[0]==0 and x[1]>0 for _,_,_,x,a in rows),differences=differing,
                remaining=[r['path'] for r in docs['rows'] if r['path'] not in positive],
                trace=pin(json.dumps(rows,separators=(',',':')).encode()),physical_device=False,
                semantic_equivalence_proved=False)


if __name__=='__main__':
    print(json.dumps(run(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),sort_keys=True,indent=2))
