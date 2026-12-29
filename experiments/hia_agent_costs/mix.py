"""Time six frozen mixes on one trusted Linux x86-64 development host."""
from base64 import b64decode
from hashlib import sha256
from pathlib import Path
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile

INPUT_PIN = '9bce7fc276817e5e3118f24d769e30439e3b2436c25cafec1cba8d981130a0c4'
ROUTES = ('ordinary', 'fold', 'rust', 'cpp')
CONTEXT='bec317e757a6fbf55a4058a698eed34f4af9627604ecd016d3b64250af5f7e34'
HARNESS=r'''
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <dlfcn.h>

using U=std::uint64_t;
using Row=std::array<U,6>;
using Run=U(*)(void*,bool);
static Row data[1024];
static const unsigned N=1u<<20;
struct Job{unsigned batches[10]; unsigned first,guard;};
static constexpr Job cases[]={JOBS};
static void* fns[4][5];
static U oracle[10];

template<size_t... index>
__attribute__((noinline))
static U batch(void* symbol, bool chain, std::index_sequence<index...>){
    using Fn=U(*)(U,decltype((void)index,U{})...);
    auto fn=reinterpret_cast<Fn>(symbol);
    U sum=0,prev=37;
    if(chain){
        for(unsigned i=0;i<N;++i){
            const auto &x=data[i&1023];
            prev=fn(x[0]^prev,x[index+1]...);
            sum+=prev;
        }
    }else{
        for(unsigned i=0;i<N;++i){
            const auto &x=data[i&1023];
            sum+=fn(x[0],x[index+1]...);
        }
    }
    return sum;
}
template<size_t extra>
static U call(void *p,bool chain){return batch(p,chain,std::make_index_sequence<extra>{});}
static Run invoke[]={call<1>,call<2>,call<3>,call<4>,call<5>};
static U next_value(U &s){
    s^=s<<13;
    s^=s>>7;
    s^=s<<17;
    return s;
}

static int route(const Job& job,int lane,int k){
    switch(lane){
        case 0:return 0;
        case 1:return (job.first>>k)&1;
        case 2:return (job.guard>>k)&1;
        default:return lane-2;
    }
}

static U whole(const Job& job,int lane){
    U sum=0;
    // Round-robin between the ten kinds of batch. Reset the chain at each boundary.
    for(unsigned i=0;;i++){
        bool any=false;
        for(int k=0;k<10;k++) if(i<job.batches[k]){
            any=true;
            const auto slot=k%5;
            void* ptr=fns[route(job,lane,slot)][slot];
            sum+=invoke[slot](ptr,k>=5);
        }
        if(!any)return sum;
    }
}

int main(int argc,char**argv){
    if(argc!=21)return 5;
    U seed=0x81726354beef0091ULL;
    for(auto &r:data)for(auto &x:r)x=next_value(seed);
    for(int k=0;k<10;k++){
        U prev=37;
        for(unsigned i=0;i<N;i++){
            const auto &x=data[i&1023];
            U v=x[0]^(k>=5?prev:0);
            for(int j=1;j<=(k%5)+1;j++)v=j%2?v+x[j]:v-x[j];
            prev=v&255u;
            oracle[k]+=prev;
        }
    }
    for(int i=0;i<20;i++){
        void* lib=dlopen(argv[i+1],RTLD_LOCAL|RTLD_NOW);
        if(!lib)return 6;
        auto slot=i%5;
        auto& fn=fns[i/5][slot];
        fn=dlsym(lib,"combine");
        if(!fn)return 7;
        if(invoke[slot](fn,false)!=oracle[slot]||invoke[slot](fn,true)!=oracle[slot+5])return 8;
    }
    int square[]={0,1,5,2,4,3};
    for(int r=0;r<12;r++){
        for(int i=0;i<6;i++){
            int job=(i+r)%6;
            const auto& c=cases[job];
            U expected=0;
            for(int b=0;b<10;b++)expected+=oracle[b]*c.batches[b];
            long long times[6]={};
            for(int pos=0;pos<6;pos++){
                auto lane=(square[r<6?pos:5-pos]+r)%6;
                auto start=std::chrono::steady_clock::now();
                auto result=whole(c,lane);
                auto end=std::chrono::steady_clock::now();
                if(expected!=result) return 9;
                times[lane]=std::chrono::duration_cast<std::chrono::nanoseconds>(end-start).count();
            }
            std::printf("%d %d %llu",r,job,(unsigned long long)expected);
            for(auto t:times)std::printf(" %lld",t);
            std::puts("");
        }
    }
}
'''


def digest(raw):
    return sha256(raw).hexdigest()


def guard(ok, label):
    if not ok:
        raise ValueError(label)


def run(raw,source):
    guard(digest(source)==CONTEXT,'jobs')
    cases=json.loads(source)['cases']
    jobs=','.join('{{'+','.join(map(str,j['batches']))+'},'+str(j['first'])+','+str(j['guard'])+'}' for j in cases)
    driver=HARNESS.replace('JOBS',jobs)

    guard(digest(raw) == INPUT_PIN and platform.system() == 'Linux' and platform.machine() == 'x86_64',
          'reviewed input and Linux x86-64 required')
    supplied = json.loads(raw)
    guard(set(supplied) == {route+str(n)+'.so' for n in range(2,7) for route in ROUTES[:2]}, 'input files')
    rust = shutil.which('rustc') or str(Path.home()/'.cargo/bin/rustc')
    cxx = shutil.which('g++')
    guard(cxx and Path(rust).is_file(), 'compiler paths')
    cpu = min(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {cpu})
    opt = ['-std=c++17','-O3','-march=native','-flto']
    ropt = ['--edition=2021','--crate-type=cdylib','-C','opt-level=3','-C','target-cpu=native',
            '-C','panic=abort','-C','lto=fat']
    with tempfile.TemporaryDirectory(prefix='hia-abi-') as temp:
        work = Path(temp)

        def execute(*args):
            return subprocess.check_output(args, cwd=work, timeout=180, text=True, stdin=subprocess.DEVNULL)

        for name, item in supplied.items():
            (work/name).write_bytes(b64decode(item, validate=True))
        compilers = {}
        for n in range(2,7):
            names = 'abcdef'[:n]
            expr = 'a' + ''.join(('+' if i % 2 else '-')+names[i] for i in range(1,n))
            rust_expr = 'a' + ''.join(('.wrapping_add(' if i%2 else '.wrapping_sub(')+names[i]+')' for i in range(1,n))
            rust_source = '''#![no_std]
#[no_mangle]
pub extern "C" fn combine(ARGS)->u64{(EXPR)&255}
#[panic_handler]
fn panic(_: &core::panic::PanicInfo) -> ! { loop {} }
'''.replace('ARGS',','.join(k+':u64' for k in names)).replace('EXPR',rust_expr)
            cpp_source = ('#include <cstdint>\nusing U=std::uint64_t;\nextern "C" U combine('+
                          ','.join('U '+k for k in names)+'){return ('+expr+')&255;}\n')
            for key, value in [('lib.cpp',cpp_source),('lib.rs',rust_source)]:
                (work/key).write_text(value)
            args = [route+str(n)+'.so' for route in ROUTES]
            execute(rust,*ropt,'lib.rs','-o',args[2])
            execute(cxx,*opt,'-shared','-fPIC','lib.cpp','-o',args[3])
            compilers[n]=[digest((work/f).read_bytes()) for f in args]
        expected={2: ['faa4faa0f24cb593fa28f0216c6c3bb86d3221e7b8710bfe1f325ce69b71af7d', 'a3c7f291a8da96765d44521d6c197781e91a18577faf9e7eeb42a2cbcc5badff', '894fec693207076aabc44cfa586554c0fb08f470c9e50a75c5600e01af7c887a', '90ce9f273dd4ab217c566f68ee9a2456199bfdc419b2d1c9acd6f5cd07eb3646'], 3: ['59097077374009033a7240110cc1b9550e633716fed86cf9dd45a4b530e96d7b', 'af829be078c8bd2812a9dad5dd656a4a3acbf7e49e0506b671fe95a8e1203a4a', '262c40207af2c7a87e1c35d49c429942a7bd2e1bef5ba81d7544a9025dae06e5', '1801f5c6d6931d74cf3e5d1869e0f663f78b423125cda9a94080684c587575b4'], 4: ['c3d1d3a50f47bf5f92c06fd2d95acdc09b000258feeba30a6c4845d84d66e855', 'eafc21d43674346a918b7d3abdad2fd380e6a159cf59541b236b38253120029d', '093954f60e417bb152dfa1549e4f57b36cb13845de15c96aa486ef8b6a312d8d', '14f9a99c3b3b461d46cd214538244f0ab43ea617dbe7a9db30972c95f6872332'], 5: ['1aa42aadeb4555e2e32d472edd4e50f50362ff979f03b23e99dc38f72ebc0a23', '36ca837961f15e9665d3ec024f0e873e477e23da2920f9edef82dcba1f944b78', '4557f41bafa335f59713cfe9d84d11ccad64a6ba6b81ac55ccbca12d09023508', '2c6c7a3977871b3e8e777cd91a6058eb7a38ec2d35a69a04a791648b98d32d54'], 6: ['a38e504157c35ef832d03ec688d87cd011c727fd58d899d79a9e2acbcfc94bb3', 'bb28b59447802f10ac5a15922dec7788e8d749fa3a9b90bb02beb0fb3661e5bc', 'd785c5d46e8f58c11c09a190f2820e8e31ad461dd435d56599f1dad55be49490', '9d3b085c2752b50ae1106a3e724f8871041097ade8640ebfd14150d3988b9625']}
        guard(compilers==expected,'different libraries')
        (work/'mix.cpp').write_text(driver)
        execute(cxx,*opt,'mix.cpp','-ldl','-o','mix')
        files=['./'+r+str(n)+'.so' for r in ROUTES for n in range(2,7)]
        lines=execute('./mix',*files).splitlines()
        records=[list(map(int,r.split())) for r in lines]
        guard(len(records)==72 and all(len(row)==9 and min(row[3:])>0 for row in records) and
              {(r[0],r[1]) for r in records}=={(i,j) for i in range(12) for j in range(6)},'matrix')
        measured={}
        for i,job in enumerate(cases):
            rows=sorted(r for r in records if r[1]==i)
            guard(len({r[2] for r in rows})==1,'checksum')
            measured[job['name']]=dict(checksum=rows[0][2],times_ns=[r[3:] for r in rows])
        return dict(schema='hia.experimental.mix-times.v1',cpu=cpu,inputs=digest(raw),context=CONTEXT,
                    rust=execute(rust,'--version').strip(),cpp=execute(cxx,'--version').splitlines()[0],
                    rust_flags=ropt,cpp_flags=opt,binaries=compilers,caller=digest((work/'mix').read_bytes()),
                    cpu_info=next(line.split(':',1)[1].strip() for line in Path('/proc/cpuinfo').read_text().splitlines()
                                  if line.startswith('model name')),calls_per_batch=1<<20,measurements=measured)


if __name__=='__main__':
    packet=json.loads(sys.stdin.buffer.read(250000))
    print(json.dumps(run(*(b64decode(v,validate=True) for v in packet)),sort_keys=True,separators=(',',':')))
