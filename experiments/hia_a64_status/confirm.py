"""Rebuild each ARM ELF and replay every previously submitted stdin on both CPUs."""
from collections import Counter
from pathlib import Path
import json
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'hia_a64_driver'))
from execute import cases,fixed,LOCK
from replay import HEAD,ARM,QEMU,files_at,pin,emit,need

STATUS="e59417af2455d5f5164eef1b4202a401eff5dae67e0289fd31504bf51505d466"
GEN0="f2f4cdaa04dc65e5bbba80d597d61ce58c4143c72cd3016feceead9bfd38699c"
SOURCE="9643db0fcc43864e05828031958a70c715c9be46dfa344e377b97e17db4344c6"
DRIVER=HERE.parent/'hia_a64_driver'
START,AFTER,END=0xf0,0x1bc,0x2c0


def run(qemu,assembler,images,build):
    fixed(qemu,QEMU)
    status=fixed(assembler,STATUS)
    previous=fixed(assembler.parent/'stage0',GEN0)
    fixed(HERE/'status.hepta',SOURCE)
    need(previous[:START]==status[:START] and previous[END:]==status[END:],'unexpected bootstrap change')
    docs=json.loads(fixed(DRIVER/'explicit.json',LOCK))
    baseline=json.loads((DRIVER/'execution.json').read_bytes())
    _,files=files_at(HEAD)
    trace=[]
    report=[]
    summary=Counter()
    names=[]
    changed=[]
    remaining=[]
    for i,row in enumerate(docs['rows']):
        path=row['path']
        need(pin(files[path])==row['sha256'],path)
        with tempfile.TemporaryDirectory() as tmp:
            loc=Path(tmp)
            code,output=emit([qemu,assembler],files[path],tmp)
            old=fixed(images/row['arm']['file'],row['arm']['sha256'])
            need(not code and old[:START]==output[:START] and old[END:]==output[END:] and
                 previous[START:END]==old[START:END] and output[START:END]==status[START:END],path+' body')
            for name,data in [('arm',output),('x86',fixed(images/row['x86']['file'],row['x86']['sha256']))]:
                (loc/name).write_bytes(data)
                (loc/name).chmod(0o500)
            def go(cmd,raw):
                p=subprocess.run(cmd,input=raw,capture_output=True,timeout=60,cwd=tmp,env={'PATH':''})
                need(not p.stderr and len(p.stdout)<=1048576 and (0<=p.returncode<=255 or
                     (p.returncode==-4 and not p.stdout)),path+' '+str(p.returncode))
                return [p.returncode,len(p.stdout),pin(p.stdout)]
            names.append((path,pin(output)))
            ok=False
            for key,data in cases(path,files,build):
                x=go([loc/'x86'],data)
                a=go([qemu,loc/'arm'],data)
                t=[path,key,pin(data),x,a]
                trace.append(t)
                summary[f'{x[0]}-{a[0]}']+=1
                if x!=a:
                    remaining.append(t)
                if x==a and x[0]==0 and x[1]>0:
                    ok=True
                if x[0]==3 and x==a:
                    changed.append(t)
            if ok:
                report.append(path)
            need(sorted(z.name for z in loc.iterdir())==['arm','x86'],'directory')
        if i%10==0:
            print(i,path,file=sys.stderr,flush=True)
    # Reconstruct the complete earlier observation, changing only the eight capacity statuses.
    mapped=[]
    for path,key,h,x,a in trace:
        if x[0]==3 and x==a:
            need(x[1]==0 and path in ('experiments/hia_wide_direct/bounded.hepta',
                                      'experiments/hia_wide_direct/wide.hepta'),'unexpected change')
            a=[2,*a[1:]]
        mapped.append([path,key,h,x,a])
    def digest(rows):
        return pin(json.dumps(rows,separators=(',',':')).encode())
    need(digest(mapped)==baseline['trace'] and
         remaining==[r for r in baseline['differences'] if r[3][0]==-4] and len(changed)==8,'previous trace')
    fixed(qemu,QEMU)
    fixed(assembler,STATUS)
    return dict(schema='hia.experimental.status-regression.v1',head=HEAD,images=LOCK,checker=pin(Path(__file__).read_bytes()),
                compiler=STATUS,source=SOURCE,previous=ARM,initial=GEN0,header=pin(status[START:END]),
                rebuilt_elfs=digest(names),unchanged_bodies=len(names),programs_with_nonempty_success=len(report),
                pairs=len(trace),processes=len(trace)*2,status_pairs=summary,changes=len(changed),
                remaining_signals=len(remaining),matches_previous_except_status=True,trace=digest(trace),
                prior_trace=baseline['trace'],physical_device=False,all_positive_cases=False)


if __name__=='__main__':
    print(json.dumps(run(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),sort_keys=True,indent=2))
