"""Time actually loading, switching and reverting five reviewed .so pairs on Linux."""
from base64 import b64decode
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

INPUT='9bce7fc276817e5e3118f24d769e30439e3b2436c25cafec1cba8d981130a0c4'
FORECAST='6436ed1e07daa8ae7cba5a04eac7766320f649816bf681022164ecdc7ab92c4b'
LOADER=r"""
struct Program{Job periods[8]; unsigned size;};
static constexpr Program programs[]={JOBS};
static char** paths;
static void* libs[5];
static unsigned current=0;
static unsigned changes=0;
static unsigned events=0;
using Clock=std::chrono::steady_clock;
static void replace(unsigned desired,bool init=false){
    void* handles[5]={};
    void* targets[5]={};
    unsigned flips=init?31:(current^desired);
    for(unsigned i=0;i<5;i++) if(flips&(1u<<i)){
        auto k=i+5*((desired>>i)&1);
        handles[i]=dlopen(paths[k],RTLD_LOCAL|RTLD_NOW);
        if(!handles[i])std::exit(10);
        targets[i]=dlsym(handles[i],"combine");
        if(!targets[i])std::exit(11);
    }
    for(unsigned i=0;i<5;i++) if(flips&(1u<<i)){
        if(libs[i] && dlclose(libs[i]))std::exit(12);
        libs[i]=handles[i];
        fns[0][i]=targets[i];
        ++changes;
    }
    events+=flips!=0;
    current=desired;
}
struct Trial{U elapsed,transition,changes,events;};
static Trial run(const Program& p,unsigned lane,U expected){
    changes=events=0;
    U result=0,spent=0;
    auto start=Clock::now();
    for(unsigned j=0;j<p.size;j++){
        auto &c=p.periods[j];
        unsigned mask=lane==1?c.first:lane==2?c.guard:lane==3&&j+1<p.size?31:0;
        auto t=Clock::now();
        replace(mask);
        spent+=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-t).count();
        result+=whole(c,0);
    }
    U total=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count();
    if(result!=expected||current!=0||spent>=total)std::exit(13);
    return Trial{total,spent,changes,events};
}
"""
TAIL=r"""
    paths=argv+1;
    replace(0,true);
    for(unsigned mask:{0u,31u,0u}){
        replace(mask);
        for(int slot=0;slot<5;slot++){
            auto ptr=fns[0][slot];
            if(invoke[slot](ptr,false)!=oracle[slot]||invoke[slot](ptr,true)!=oracle[slot+5])return 8;
        }
    }
    int square[]={0,1,3,2};
    for(int r=0;r<8;r++){
        for(int i=0;i<6;i++){
            int job=(i+r)%6;
            const auto& p=programs[job];
            U expected=0;
            for(unsigned j=0;j<p.size;j++)for(int b=0;b<10;b++)expected+=oracle[b]*p.periods[j].batches[b];
            Trial times[4]={};
            for(int pos=0;pos<4;pos++){
                auto lane=(square[r<4?pos:3-pos]+r)%4;
                times[lane]=run(p,lane,expected);
            }
            std::printf("%d %d %llu",r,job,(unsigned long long)expected);
            for(auto t:times)for(auto n:{t.elapsed,t.transition,t.changes,t.events})
                std::printf(" %llu",(unsigned long long)n);
            std::puts("");
        }
    }
    for(int i=0;i<5;i++)if(dlclose(libs[i]))return 14;
}
"""


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def source(harness,jobs):
    def sequence(j):
        parts=['{{'+','.join(map(str,b))+'},'+str(m)+','+str(n)+'}'
               for b,m,n in zip(j['batches'],j['greedy'],j['path'],strict=True)]
        return '{{'+','.join(parts)+'},'+str(len(parts))+'}'
    init,body=harness.split('int main(')
    init=init.replace('static constexpr Job cases[]={JOBS};','')
    main='int main('+body.split('    for(int i=0;i<20;i++){')[0].replace('argc!=21','argc!=11')
    return init+LOADER.replace('JOBS',','.join(map(sequence,jobs)))+main+TAIL


def run(harness,images,schedules):
    need(platform.system()=='Linux' and platform.machine()=='x86_64','platform')
    need(sha256(images).hexdigest()==INPUT and sha256(schedules).hexdigest()==FORECAST,'identity')
    cpu=min(os.sched_getaffinity(0))
    os.sched_setaffinity(0,{cpu})
    model=next(r.split(':',1)[1].strip() for r in Path('/proc/cpuinfo').read_text().splitlines()
               if r.startswith('model name'))
    data=json.loads(images)
    jobs=json.loads(schedules)['cases']
    driver=source(harness,jobs)
    flags=['-std=c++17','-O3','-march=native','-flto']
    with TemporaryDirectory() as tmp:
        d=Path(tmp)
        (d/'mix.cpp').write_text(driver)
        files=[]
        for k in ('ordinary','fold'):
            for j in range(2,7):
                name=f'{k}{j}.so'
                raw=b64decode(data[name],validate=True)
                (d/name).write_bytes(raw)
                (d/name).chmod(0o400)
                files.append('./'+name)
        def execute(*args):
            return subprocess.check_output(args,cwd=d,timeout=220,text=True,stdin=subprocess.DEVNULL)
        execute('g++',*flags,'mix.cpp','-ldl','-o','mix')
        rows=[list(map(int,r.split())) for r in execute('./mix',*files).splitlines()]
        need(len(rows)==48 and all(len(r)==19 for r in rows) and
             {(r[0],r[1]) for r in rows}=={(i,j) for i in range(8) for j in range(6)},'matrix')
        return dict(schema='hia.experimental.ordered-loader.v1',cpu=cpu,inputs=INPUT,context=FORECAST,
                    cpp=execute('g++','--version').splitlines()[0],cpp_flags=flags,
                    caller=sha256((d/'mix').read_bytes()).hexdigest(),driver=sha256(driver.encode()).hexdigest(),
                    cpu_info=model,calls_per_batch=1<<20,rows=rows,production=False)


if __name__=='__main__':
    packet=json.loads(sys.stdin.buffer.read(250000))
    print(json.dumps(run(HARNESS,*(b64decode(v,validate=True) for v in packet)),
                     sort_keys=True,separators=(',',':')))
