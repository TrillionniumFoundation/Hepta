"""Secondary four-route HIA-only timing, deliberately outside the calibration host."""
from base64 import b64decode
from pathlib import Path
import json
import os
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import mix
import ordered
from horizon import digest,need,sha256

def harness():
    base=ordered.driver().split("HARNESS=r'''",1)[1].split("'''",1)[0]
    for a,b in [('fns[4][5]','fns[2][5]'),('argc!=21','argc!=11'),('i<20','i<10'),
                ('{0,1,5,2,4,3}','{0,1,3,2}'),('times[6]','times[4]'),
                ('pos<6','pos<4'),('square[r<6?pos:5-pos]+r)%6','square[(r/4)%2?3-pos:pos]+r)%4')]:
        need(base.count(a)==1,'reference')
        base=base.replace(a,b)
    return base


def run(images):
    need(digest(images)==mix.INPUT_PIN and digest(HERE/'paths.json')==ordered.INPUT,'fixed inputs')
    data=json.loads(images.read_bytes())
    contexts=json.loads((HERE/'paths.json').read_bytes())
    def sequence(j):
        parts=['{{'+','.join(map(str,b))+'},'+str(m)+','+str(n)+'}'
               for b,m,n in zip(j['batches'],j['greedy'],j['path'],strict=True)]
        return '{{'+','.join(parts)+'},'+str(len(parts))+'}'
    driver=harness().replace('JOBS',','.join(map(sequence,contexts['cases'])))
    cpu=min(os.sched_getaffinity(0))
    os.sched_setaffinity(0,{cpu})
    model=next(r.split(':',1)[1].strip() for r in Path('/proc/cpuinfo').read_text().splitlines()
               if r.startswith('model name'))
    need(platform.machine()=='x86_64' and platform.system()=='Linux','platform')
    prior=json.loads((HERE/'held-1.json').read_bytes())
    flags=['-std=c++17','-O3','-march=native','-flto']
    with TemporaryDirectory() as tmp:
        d=Path(tmp)
        (d/'mix.cpp').write_text(driver)
        files=[]
        for i,k in enumerate(('ordinary','fold')):
            for j in range(2,7):
                name=f'{k}{j}.so'
                raw=b64decode(data[name],validate=True)
                need(sha256(raw).hexdigest()==prior['binaries'][str(j)][i],'image identity')
                (d/name).write_bytes(raw)
                files.append('./'+name)
        def execute(*args):
            return subprocess.check_output(args,cwd=d,timeout=200,text=True,stdin=subprocess.DEVNULL)
        execute('g++',*flags,'mix.cpp','-ldl','-o','mix')
        rows=[list(map(int,r.split())) for r in execute('./mix',*files).splitlines()]
        need(len(rows)==72 and all(len(r)==7 and min(r[3:])>0 for r in rows) and
             {(r[0],r[1]) for r in rows}=={(i,j) for i in range(12) for j in range(6)},'matrix')
        measurements={}
        for i,job in enumerate(contexts['cases']):
            sample=sorted(r for r in rows if r[1]==i)
            need(len({r[2] for r in sample})==1,'checksum')
            measurements[job['name']]=dict(checksum=sample[0][2],times_ns=[r[3:] for r in sample])
        return dict(schema='hia.experimental.outside-ordered.v1',cpu=cpu,inputs=digest(images),context=ordered.INPUT,
                    cpp=execute('g++','--version').splitlines()[0],cpp_flags=flags,
                    caller=digest(d/'mix'),driver=sha256(driver.encode()).hexdigest(),cpu_info=model,
                    calls_per_batch=1<<20,measurements=measurements,checker=digest(Path(__file__)),
                    routes=contexts['order'][:4],outside_calibration=True,adopted=False)


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1])),sort_keys=True,separators=(',',':')))
