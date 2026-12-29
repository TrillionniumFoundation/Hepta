"""Compare raw, v1 and v2 at the two independent native emitters."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from confirm_format import views,files_at,REF,need,pin,REFERENCE,fixed,STATUS,QEMU,X86,emit
from replay import PRIVATE,BASE,SELECTOR,identity


COMPILER='f53305e5a323337b8cd9c845fde25efbc2f52c1b7e30e831cd88f32004323a7a'
DIRECT='29f8b4f5f01389a04e46b16574b7ea658f2dd979c30404571740a00b7bf41f27'
PICK='1438ec226a1bfaa8a510ca625804af8f17c150c630342f529987575a58cbfa1a'


def run(x86,arm,qemu,selector,folder,new_x,new_a,new_s):
    for p,d in ((new_x,COMPILER),(new_a,DIRECT),(new_s,PICK)):
        fixed(p,d)
    for p,d in ((x86,X86),(arm,STATUS),(qemu,QEMU),(selector,SELECTOR)):
        fixed(p,d)
    manifest=json.loads(fixed(HERE/'source.json',REFERENCE))
    _,files=files_at(REF)
    rows=[r for r in manifest['rows'] if r['kind']=='assembly']
    modes={r['path']:r for r in json.loads((HERE.parent/'hia_a64_driver/corpus.json').read_bytes())['routed']}
    products={r['name']:r['products'] for r in json.loads((BASE/'residual/audit.json').read_bytes())['rows']}
    loans={p['stem']:p for p in json.loads((BASE/'borrowed/plans.json').read_bytes())}
    def one(r):
        path=r['path']
        raw=files[path]
        need(pin(raw)==r['source'],path)
        a,b=views(folder,r)
        mode=modes.get(path,dict(arm_mode='raw',x_mode='raw'))
        with TemporaryDirectory() as temp:
            cache={}
            def outputs(text,old=False):
                key=(text,old)
                if key in cache:
                    return cache[key]
                arm_request=(PRIVATE if mode['arm_mode']=='local' else b'')+text
                requests=[]
                if mode['x_mode']=='raw':
                    requests=[text]
                elif mode['x_mode']=='borrowed':
                    for record in products[path]:
                        item=loans[record['stem']]
                        requests.append((item['mode']+'('+item['entry']+')\n').encode()+text)
                elif mode['x_mode']=='export':
                    rec,=products[path]
                    requests=[('exports('+','.join(rec['exports'])+')\n').encode()+text]
                else:
                    need(mode['x_mode']=='HBR1',path)
                    for kind in (b'F',b'O'):
                        rc,frame=emit([selector if old else new_s],kind+text,temp)
                        requests.append(None if rc else frame)
                data=[emit([qemu,arm if old else new_a],arm_request,temp)]
                for packet in requests:
                    data.append(emit([x86 if old else new_x],packet,temp) if packet else (4,b''))
                cache[key]=data
                return data
            original=outputs(raw)
            need(not any(rc for rc,data in original),path+' baseline')
            legacy=outputs(raw,True)
            if path=='examples/hia_selfhost_capacity/continuation/share.hepta':
                need(legacy[0]==(2,b'') and legacy[1:]==original[1:],path+' copy extension')
            else:
                need(legacy==original,path+' changed baseline')
            refused=[]
            if mode['x_mode']=='HBR1' or raw.startswith(b'hia-asm.v1 hepta.hia.program.v6 '):
                before=outputs(b,True)
                refused=[i for i,(rc,val) in enumerate(before) if rc and not val]
                need(all(rc in (2,4) or val==original[i][1] for i,(rc,val) in enumerate(before)),'prior output')
            changes=[]
            for label,form in [('v1',a),('v2',b)]:
                other=outputs(form)
                need(len(original)==len(other),'arity')
                for i,(before,after) in enumerate(zip(original,other)):
                    if before!=after:
                        changes.append(dict(form=label,index=i,code=after[0],image=identity(after[1])))
            need(not any(Path(temp).iterdir()),path)
            return dict(path=path,arm=identity(original[0][1]),x86=[identity(v) for rc,v in original[1:]],
                        comparisons=2*len(original),prior_short_refusal=refused,differences=changes)
    records=[]
    with ThreadPoolExecutor(max_workers=3) as workers:
        for i,r in enumerate(workers.map(one,rows)):
            records.append(r)
            if not i%25 or r['differences']:
                print(i,r['path'],len(r['differences']),file=sys.stderr,flush=True)
    return dict(schema='hia.experimental.compact-emission.v1',head=REF,reference=REFERENCE,files=len(records),
                driver=pin(Path(__file__).read_bytes()),x86=X86,arm=STATUS,qemu=QEMU,selector=SELECTOR,
                prior_short_refusals={r['path']:r['prior_short_refusal'] for r in records if r['prior_short_refusal']},
                direct=DIRECT,compiler=COMPILER,picker=PICK,prior_copy_refusal=True,
                comparisons=sum(r['comparisons'] for r in records),
                identical_files=sum(not r['differences'] for r in records),
                differences=[r for r in records if r['differences']],
                arm_types=Counter(r['arm'][0] for r in records),x86_types=Counter(i[0] for r in records for i in r['x86']),
                ordered=pin(json.dumps(records,sort_keys=True,separators=(',',':')).encode()),
                generated_code_executed=False)


if __name__=='__main__':
    print(json.dumps(run(*(Path(p).resolve() for p in sys.argv[1:])),sort_keys=True,indent=2))
