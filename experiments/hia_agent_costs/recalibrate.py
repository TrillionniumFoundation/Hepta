"""Collect workload and loader costs for one fresh x86 target, without changing any service."""
from base64 import b64decode
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import switch_driver
import switch
from horizon import digest,need

TAIL=r"""
    paths=argv+1;
    replace(0,true);
    // Warm each image on both workload shapes and check the full outputs.
    for(unsigned mask:{0u,31u,0u}){
        replace(mask);
        for(int i=0;i<10;++i){
            const int k=i%5;
            if(invoke[k](fns[0][k],i>=5)!=oracle[i])return 8;
        }
    }
    for(int r=0;r<12;++r){
        for(int i=0;i<10;++i){
            int item=(i+3*r)%10,slot=item%5;
            U cost[2]={};
            for(int pos=0;pos<2;pos++){
                const int sel=(pos+(r&1))%2;
                replace(sel<<slot);
                auto t=Clock::now();
                U result=invoke[slot](fns[0][slot],item>=5);
                auto end=Clock::now();
                if(result!=oracle[item])return 15;
                cost[sel]=std::chrono::duration_cast<std::chrono::nanoseconds>(end-t).count();
            }
            std::printf("C %d %d %llu %llu\n",r,item,(unsigned long long)cost[0],(unsigned long long)cost[1]);
        }
        for(unsigned j=0;j<32;++j){
            unsigned bits=(11*j+7*r)%32;
            unsigned initial=(17*j+13*r+5)%32;
            replace(initial);
            auto a=Clock::now();
            replace(initial^bits);
            auto b=Clock::now();
            replace(initial);
            auto c=Clock::now();
            auto t1=std::chrono::duration_cast<std::chrono::nanoseconds>(b-a).count();
            auto t2=std::chrono::duration_cast<std::chrono::nanoseconds>(c-b).count();
            std::printf("L %d %u %u %lld %lld\n",r,bits,initial,(long long)t1,(long long)t2);
        }
    }
    replace(0);
    for(int i=0;i<5;i++)if(dlclose(libs[i]))return 14;
}
"""


def caller():
    init,body=switch_driver.HARNESS.split('int main(')
    init=init.replace('static constexpr Job cases[]={JOBS};','')
    main='int main('+body.split('    for(int i=0;i<20;i++){')[0].replace('argc!=21','argc!=11')
    functions=switch.LOADER.split('static char** paths;',1)[1].split('struct Trial',1)[0]
    return init+'static char** paths;'+functions+main+TAIL


def run(images):
    need(platform.system()=='Linux' and platform.machine()=='x86_64','host')
    raw=images.read_bytes()
    need(sha256(raw).hexdigest()==switch.INPUT,'images')
    data=json.loads(raw)
    cpu=min(os.sched_getaffinity(0))
    os.sched_setaffinity(0,{cpu})
    model=next(r.split(':',1)[1].strip() for r in Path('/proc/cpuinfo').read_text().splitlines()
               if r.startswith('model name'))
    flags=['-std=c++17','-O3','-march=native','-flto']
    driver=caller()
    with TemporaryDirectory() as tmp:
        d=Path(tmp)
        (d/'mix.cpp').write_text(driver)
        files=[]
        for kind in ('ordinary','fold'):
            for n in range(2,7):
                name=f'{kind}{n}.so'
                (d/name).write_bytes(b64decode(data[name],validate=True))
                (d/name).chmod(0o400)
                files.append('./'+name)
        def execute(*args):
            return subprocess.check_output(args,cwd=d,timeout=120,text=True,stdin=subprocess.DEVNULL)
        execute('g++',*flags,'mix.cpp','-ldl','-o','mix')
        logs=execute('./mix',*files).splitlines()
        c,l=[],[]
        for line in logs:
            label,*row=line.split()
            need(label in ('C','L'),'data')
            (c if label=='C' else l).append(list(map(int,row)))
        need(len(c)==120 and len(l)==384,'complete')
        return dict(schema='hia.experimental.local-calibration.v1',inputs=switch.INPUT,
                    cpu=cpu,cpu_info=model,source=digest(Path(__file__)),driver=sha256(driver.encode()).hexdigest(),
                    caller=digest(d/'mix'),cpp=execute('g++','--version').splitlines()[0],
                    flags=flags,calls_per_batch=1<<20,calls=c,loads=l)


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1])),sort_keys=True,separators=(',',':')))
