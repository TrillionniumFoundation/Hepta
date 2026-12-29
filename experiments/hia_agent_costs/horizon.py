"""Verify a finite, reversible schedule of five pre-measured x86 leaf proposals."""
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import batch_plan as batch
from batch_plan import digest,need,sha256

X86='ce2ca1de421c83d3fff75bf6d9a57a093e9dc4866a88ba050dc92331c1c3d40c'
ARM='92f45b47d40e206df6c1bef2e48991aebb788b41d06a68f847a1f8d60f4f97e1'
SOURCE='56a2f13a81772112a195b612b9077c060f3a2bde7a470d75c921c5f9074652be'
LIMIT=512
MAGIC=b'HIAPATH1'


def evaluate(buf):
    """Reverse recurrence with a base-32 integer for exact reverse lexicographic ties."""
    need(0<len(buf)<=LIMIT*392 and len(buf)%392==0,'period count')
    previous={0:(0,0)}
    options=[]
    for t in reversed(range(len(buf)//392)):
        block=buf[t*392:(t+1)*392]
        sig,max_changes,budget,base=struct.unpack_from('<8s3Q',block)
        need(sig==MAGIC,'wrong input format')
        rows=list(struct.iter_unpack('<9Q',block[32:]))
        fee={}
        gain={}
        for mask in range(32):
            items=[r for j,r in enumerate(rows) if mask & (1<<j)]
            price=sum(r[2] for r in items)+(base if mask else 0)
            if price<=budget and len(items)<=max_changes:
                fee[mask]=price
            gain[mask]=min(sum(r[0]*r[m]+r[1]*r[m+1] for r in items) for m in (3,5,7))
        reachable=set(previous)
        options.append((fee,gain,reachable))
        updated={}
        for new,(future,order) in previous.items():
            gross=future+gain[new]
            priority=32*order+new
            for changed,price in fee.items():
                key=new^changed
                row=gross-price,priority
                if key not in updated or row[0]>updated[key][0] or (
                        row[0]==updated[key][0] and priority<updated[key][1]):
                    updated[key]=row
        previous=updated
    net,order=previous[0]
    need(net>=0,'baseline feasible')
    path=[]
    greedy=[]
    details=[]
    cumulative=0
    local=0
    old=current=0
    for fee,gain,reachable in reversed(options):
        order,new=divmod(order,32)
        charge=fee[old^new]
        delta=gain[new]-charge
        cumulative+=delta
        details.append(dict(changed=old^new,fee_ns=charge,gross_ns=gain[new],net_ns=delta))
        old=new
        path.append(old)
        # A myopic comparator, subject to the same feasibility of returning to zero.
        value,_,_,selected=min((fee[d]-gain[current^d],d.bit_count(),fee[d],current^d)
                               for d in fee if (current^d) in reachable)
        current=selected
        greedy.append(current)
        local-=value
    need(order==old==current==0 and cumulative==net and local<=net,'reconstructed result')
    return dict(path=path,modeled_net_ns=net,steps=details,greedy_path=greedy,greedy_net_ns=local)


def checked(tool,jobs):
    need(type(jobs) is list and 2<=len(jobs)<=LIMIT,'include a final rollback period')
    rates=batch.freeze()
    frames=[]
    for j in jobs:
        need(type(j) is dict and 'proposal_mask' not in j,'period shape')
        frames.append(batch.frame(dict(j,proposal_mask=0),rates))
    need(not any(jobs[-1]['free_batches']+jobs[-1]['chain_batches']),'reserve last period for rollback')
    common=dict(schema='hia.experimental.horizon.v1',target=batch.TARGET,profile=batch.PROFILE,
                contexts=batch.CONTEXT,tool=X86,periods=len(jobs),generated_code_executed=False,
                adoption_authorized=False,performance_proved=False)
    if None in frames:
        return dict(common,decision='retain',reason='incomplete_costs',path=[0]*len(jobs))
    buf=b''.join(MAGIC+f[8:] for f in frames)
    code=tool.read_bytes()
    need(sha256(code).hexdigest()==X86 and digest(HERE/'horizon.hepta')==SOURCE,'planner identity')
    with TemporaryDirectory() as tmp:
        exe=Path(tmp)/'plan'
        exe.write_bytes(code)
        exe.chmod(0o500)
        run=subprocess.run([exe],input=buf,env={'PATH':''},cwd=tmp,timeout=30,capture_output=True)
    reference=evaluate(buf)
    answer=struct.pack('<'+'Q'*(1+len(jobs)),reference['modeled_net_ns'],*reference['path'])
    need(run.returncode==0 and not run.stderr and run.stdout==answer,'disagreement')
    return dict(common,decision='review' if reference['modeled_net_ns'] else 'retain',
                request_sha256=sha256(buf).hexdigest(),**reference)


def examples():
    batch.freeze()
    original=json.loads((HERE/'forecast.json').read_bytes())['forecasts']
    return {k:{a:b for a,b in v['request'].items() if a!='proposal_mask'} for k,v in original.items()}


if __name__=='__main__':
    body=sys.stdin.buffer.read((1<<20)+1)
    need(len(body)<=1<<20,'bytes')
    print(json.dumps(checked(Path(sys.argv[1]),json.loads(body)),sort_keys=True,indent=2))
