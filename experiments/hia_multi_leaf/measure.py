"""Use only the exact locally verified shared objects on a trusted Linux x86-64 host."""
from base64 import b64decode
from hashlib import sha256
from itertools import permutations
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
HARNESS = r'''
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <dlfcn.h>
#include <algorithm>
#include <array>
#include <chrono>
using U=std::uint64_t;
using Fn=U(*)(TYPES);
static U data[1024][6];
static U expected(const U *x){
    return (EXPRESSION)&255u;
}
static constexpr unsigned N=1u<<20;
__attribute__((noinline))
static U run(Fn fn, bool chain){
    U sum=0, prev=37;
    if (chain){
        for(unsigned i=0;i<N;i++){
            const U *r=data[i&1023];
            prev=fn((r[0]^prev),REST);
            sum+=prev;
        }
    }else{
        for(unsigned i=0;i<N;i++){
            const U *r=data[i&1023];
            sum+=fn(r[0],REST);
        }
    }
    return sum;
}
static U next_value(U &s){
    s^=s<<13;
    s^=s>>7;
    s^=s<<17;
    return s;
}
int main(int argc,char**argv){
    if(argc!=5) return 5;
    U seed=0x81726354beef0091ULL;
    for(auto& row:data) for(auto& v:row) v=next_value(seed);
    Fn calls[4];
    U oracle[2]={0,0}, previous=37;
    for(unsigned i=0;i<N;i++){
        const U *x=data[i&1023];
        oracle[0]+=expected(x);
        U a[6];
        std::copy(x,x+6,a);
        a[0]^=previous;
        previous=expected(a);
        oracle[1]+=previous;
    }
    for(int j=0;j<4;j++){
        auto lib=dlopen(argv[j+1],RTLD_LOCAL|RTLD_NOW);
        if(!lib) return 6;
        calls[j]=reinterpret_cast<Fn>(dlsym(lib,"combine"));
        if(!calls[j]) return 7;
        for(unsigned i=0;i<65536;i++){
            U r[6];
            for(auto &q:r) q=next_value(seed);
            r[0]=(r[0]&~255ULL)|(i&255);
            r[1]=(r[1]&~255ULL)|(i>>8);
            if(calls[j](r[0],REST)!=expected(r)) return 8;
        }
        for(int k=0;k<2;k++) if(run(calls[j],k)!=oracle[k]) return 9;
    }
    std::array<int,4> order={0,1,2,3};
    int round=0;
    do{
        for(int c=0;c<2;c++){
            int mode=(round+c)&1;
            long long times[4]={};
            for(auto j:order){
                auto start=std::chrono::steady_clock::now();
                U answer=run(calls[j],mode);
                auto end=std::chrono::steady_clock::now();
                if(answer!=oracle[mode])return 10;
                times[j]=std::chrono::duration_cast<std::chrono::nanoseconds>(end-start).count();
            }
            std::printf("%d %d %llu %lld %lld %lld %lld\n",round,mode,
                (unsigned long long)oracle[mode],times[0],times[1],times[2],times[3]);
        }
        round++;
    }while(std::next_permutation(order.begin(),order.end()));
}
'''


def digest(raw):
    return sha256(raw).hexdigest()


def guard(ok, label):
    if not ok:
        raise ValueError(label)


def run(raw):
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
            return subprocess.check_output(args, cwd=work, timeout=60, text=True, stdin=subprocess.DEVNULL)

        for name, item in supplied.items():
            (work/name).write_bytes(b64decode(item, validate=True))
        checksums, results, compilers = {}, {}, {}
        for n in range(2,7):
            names = 'abcdef'[:n]
            expr = 'a' + ''.join(('+' if i % 2 else '-')+names[i] for i in range(1,n))
            refs = 'x[0]' + ''.join(('+' if i % 2 else '-')+f'x[{i}]' for i in range(1,n))
            rust_expr = 'a' + ''.join(('.wrapping_add(' if i%2 else '.wrapping_sub(')+names[i]+')' for i in range(1,n))
            rust_source = '''#![no_std]
#[no_mangle]
pub extern "C" fn combine(ARGS)->u64{(EXPR)&255}
#[panic_handler]
fn panic(_: &core::panic::PanicInfo) -> ! { loop {} }
'''.replace('ARGS',','.join(k+':u64' for k in names)).replace('EXPR',rust_expr)
            cpp_source = ('#include <cstdint>\nusing U=std::uint64_t;\nextern "C" U combine('+
                          ','.join('U '+k for k in names)+'){return ('+expr+')&255;}\n')
            driver = (HARNESS.replace('TYPES', ','.join(['U']*n)).replace('EXPRESSION',refs)
                      .replace('REST',','.join('r['+str(i)+']' for i in range(1,n))))
            for key, value in [('lib.cpp',cpp_source),('lib.rs',rust_source),('caller.cpp',driver)]:
                (work/key).write_text(value)
            args = [route+str(n)+'.so' for route in ROUTES]
            execute(rust,*ropt,'lib.rs','-o',args[2])
            execute(cxx,*opt,'-shared','-fPIC','lib.cpp','-o',args[3])
            execute(cxx,*opt,'caller.cpp','-ldl','-o','caller')
            lines = execute('./caller',*['./'+arg for arg in args]).splitlines()
            rows = [list(map(int,r.split())) for r in lines]
            guard(len(rows)==48 and {(r[0],r[1]) for r in rows}==set((a,b) for a in range(24) for b in range(2))
                  and all(len(r)==7 and min(r[3:])>0 for r in rows),'timing matrix')
            for mode in (0,1):
                observed = sorted((r[0],r[2],r[3:]) for r in rows if r[1]==mode)
                guard(len({r[1] for r in observed})==1,'different checksum')
                results[str(n)+'-'+('chain' if mode else 'free')] = [r[2] for r in observed]
                checksums[str(n)+'-'+str(mode)] = observed[0][1]
            compilers[n] = [digest((work/f).read_bytes()) for f in args+['caller']]
        return dict(schema='hia.experimental.fold-time.v1', cpu=cpu, rust=execute(rust,'--version').strip(),
                    cpp=execute(cxx,'--version').splitlines()[0], rust_flags=ropt, cpp_flags=opt,
                    cpu_info=next(line.split(':',1)[1].strip() for line in Path('/proc/cpuinfo').read_text().splitlines()
                                  if line.startswith('model name')), inputs=digest(raw), routes=ROUTES,
                    all_permutations=len(list(permutations(ROUTES))), calls_per_sample=1<<20,
                    checks_per_image=65536, binaries=compilers, oracle=checksums, times_ns=results)


if __name__ == '__main__':
    print(json.dumps(run(sys.stdin.buffer.read(200000)),sort_keys=True,separators=(',',':')))
