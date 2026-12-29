"""Replay current assembly with the capacity-aware ARM startup and the same x86 requests."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from confirm import STATUS,START,END
from replay import HEAD,ROOT,BASE,PRIVATE,ARM,QEMU,X86,SELECTOR,files_at,identity,emit,need,pin

CURRENT='63cf769729d14262cad73e6708f259de3ca898fc'


def run(qemu,arm,previous,x86,selector,out):
    def check():
        for p,expected in [(qemu,QEMU),(arm,STATUS),(previous,ARM),(x86,X86),(selector,SELECTOR)]:
            need(pin(p.read_bytes())==expected,p.name)
    check()
    old=previous.read_bytes()[START:END]
    current=arm.read_bytes()[START:END]
    baseline=json.loads((HERE.parent/'hia_a64_driver/corpus.json').read_bytes())
    need(baseline['head']==HEAD and old!=current,'different builds')
    total,files=files_at(CURRENT)
    earlier=files_at(HEAD)[1]
    need(len(files)==545 and len(earlier)==536 and earlier.items()<=files.items(),'unchanged prior inputs')
    sources={k:v for k,v in files.items() if not v.lstrip().startswith(b'{')}
    need(len(sources)==489,'remaining JSON')
    plans={r['path']:r for r in baseline['routed']}
    products={r['name']:r['products'] for r in json.loads((BASE/'residual/audit.json').read_bytes())['rows']}
    loans={p['stem']:p for p in json.loads((BASE/'borrowed/plans.json').read_bytes())}
    out.mkdir(mode=0o700)
    def one(path):
        raw=sources[path]
        with tempfile.TemporaryDirectory() as tmp:
            def cross(data):
                code,body=emit([x86],data,tmp)
                need(code==0,path)
                return body
            dx,x=emit([x86],raw,tmp)
            da,a=emit([qemu,arm],raw,tmp)
            route=plans.get(path,{'arm_mode':'raw','x_mode':'raw'})
            am,xm=route['arm_mode'],route['x_mode']
            need((dx,da)==(2*(xm!='raw'),2*(am!='raw')),path+' raw modes')
            if am=='local':
                status,a=emit([qemu,arm],PRIVATE+raw,tmp)
                need(not status, path+' private')
            if xm=='borrowed':
                selected=[loans[p['stem']] for p in products[path]]
                xs=[cross((r['mode']+'('+r['entry']+')\n').encode()+raw) for r in selected]
            elif xm=='export':
                p,=products[path]
                xs=[cross(('exports('+','.join(p['exports'])+')\n').encode()+raw)]
            elif xm=='HBR1':
                xs=[]
                for mode in (b'F',b'O'):
                    status,frame=emit([selector],mode+raw,tmp)
                    need(not status,path+' selector')
                    xs.append(cross(frame))
            else:
                need(xm=='raw',path)
                xs=[x]
            need(a[18:20]==b'\xb7\x00' and all(xs) and not any(Path(tmp).iterdir()),path)
            explicit=raw.splitlines()[0].endswith(b' selfhost_exec')
            now=dict(path=path,source=pin(raw),explicit=explicit,default_x=dx,default_arm=da,x_mode=xm,
                     x=list(map(identity,xs)),arm_mode=am,arm=identity(a))
            then=dict(now)
            if now['arm'][0]=='executable':
                need(a[START:END]==current,path+' changed startup')
                then['arm']=identity(a[:START]+old+a[END:])
            if explicit:
                need(now['arm'][0]==now['x'][0][0]=='executable',path+' format')
            if path not in earlier:
                need(explicit and dx==da==0 and len(xs)==1,path+' eligibility')
                for target,data in [('arm',a),('x86',xs[0])]:
                    (out/(pin(raw)+'-'+target)).write_bytes(data)
            return now,then
    rows=[]
    prior=[]
    with ThreadPoolExecutor(max_workers=2) as pool:
        for i,(now,then) in enumerate(pool.map(one,sorted(sources))):
            rows.append(now)
            if now['path'] in earlier:
                prior.append(then)
            if i%50==0:
                print(i,now['path'],file=sys.stderr,flush=True)
    check()
    def fingerprint(data):
        return pin(json.dumps(data,sort_keys=True,separators=(',',':')).encode())
    need(fingerprint(prior)==baseline['records'],'changed results outside ARM startup')
    return dict(schema='hia.experimental.current-driver.v1',head=CURRENT,paths=total,hia=len(files),
                text=len(rows),explicit=sum(r['explicit'] for r in rows),
                driver=pin(Path(__file__).read_bytes()),x86=X86,arm=STATUS,prior=HEAD,prior_header=ARM,
                unchanged_after_header_normalization=len(prior),prior_fingerprint=fingerprint(prior),
                changes=[r for r in rows if r['path'] not in earlier],records=fingerprint(rows),
                arm_routes=Counter(r['arm_mode'] for r in rows),x86_routes=Counter(r['x_mode'] for r in rows),
                raw_both=sum(not (r['default_arm'] or r['default_x']) for r in rows),
                arm_types=Counter(r['arm'][0] for r in rows),x86_types=Counter(o[0] for r in rows for o in r['x']),
                output_execution=False,physical_device=False)


if __name__=='__main__':
    print(json.dumps(run(*(Path(p).resolve() for p in sys.argv[1:])),sort_keys=True,indent=2))
