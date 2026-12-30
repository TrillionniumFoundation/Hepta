"""Small Linux-only cost observation on two pinned functions. No arbitrary inputs."""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import statistics
import subprocess
import tempfile

HARNESS=r"""
#include <stdint.h>
#include <stdio.h>
#include <time.h>
#include <string.h>
extern uint64_t copy_prefix(const uint8_t *,uint64_t,uint8_t *,uint64_t,uint32_t);
extern uint64_t mix_bytes(const uint8_t *,uint64_t,uint8_t *,uint64_t,uint32_t,uint32_t);
static uint8_t x[65535],y[65535];
int main(void) {
    unsigned lens[]={0,1,64,1024,65535};
    for (unsigned i=0;i<65535;++i) x[i]=(uint8_t)(211*i+33);
    for (unsigned op=0;op<2;++op) for (unsigned i=0;i<5;++i) {
        unsigned n=lens[i], count=1000000/(n+16)+9;
        struct timespec a,b;
        memset(y,0,sizeof(y));
        uint64_t result=0;
        if (clock_gettime(CLOCK_MONOTONIC,&a)) return 1;
        for (unsigned j=0;j<count;++j) {
            result=op ? mix_bytes(x,n,y,n,17,33) : copy_prefix(x,n,y,n,n);
            if (result>>32) return 2;
        }
        if (clock_gettime(CLOCK_MONOTONIC,&b)) return 3;
        uint32_t expected=op ? 33:n;
        for (unsigned j=0;j<n;++j) {
            uint8_t val=op ? (uint8_t)((x[j]^17)*count):x[j];
            if (val!=y[j]) return 4;
            if (op) expected+=val;
        }
        if (result!=expected) return 5;
        long ns=(b.tv_sec-a.tv_sec)*1000000000L+b.tv_nsec-a.tv_nsec;
        printf("%u %u %u %ld\n",op,n,count,ns);
    }
    return 0;
}
"""
PINS={
    "hia-mutable/prefix": "c9387aa9a7068f04726504b1c6f3959d801d611a4d88f7356ebb7b4b1c63331d",
    "hia-mutable/mix": "c1d4c739bf707f3fef1a4d5fe1a9ddca53a563862f0ca6552bf2a40c2859121e",
    "hia-rollback/prefix": "da6e85427e34ce93464747ee6ce3c0bd306e2f350bda57990364a5628ef75a0a",
    "hia-rollback/mix": "cec28b39068c2e3736f75059ead84b97426967a52ab791666d2fb2cfd89bb516"
}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--mutable",type=Path,required=True)
    p.add_argument("--install",type=Path,required=True)
    p.add_argument("--build-only",action="store_true")
    a=p.parse_args()
    modes=("hia-mutable","hia-rollback")
    with tempfile.TemporaryDirectory() as tmp:
        w=Path(tmp)
        (w/"cost.c").write_text(HARNESS)
        ids={}
        for mode in modes:
            for stem in ("prefix","mix"):
                data=(a.mutable/(stem+".hepta")).read_bytes()
                obj=subprocess.check_output([a.install/mode,"x86_64-unknown-linux-gnu"],input=data)
                ids[mode+"/"+stem]=sha256(obj).hexdigest()
                (w/(stem+".o")).write_bytes(obj)
            if not a.build_only and ids.items() <= PINS.items():
                subprocess.run(["clang","-O2","-fno-lto","cost.c","prefix.o","mix.o","-o",mode],cwd=w,check=True)
        if a.build_only:
            print(json.dumps(ids))
            return
        if ids!=PINS:
            raise ValueError("unreviewed benchmark objects")
        data={}
        for j in range(12):
            for mode in (modes if j%2==0 else modes[::-1]):
                for line in subprocess.check_output([w/mode],timeout=20).splitlines():
                    op,n,count,total=map(int,line.split())
                    if j>=2:
                        key=("mix_bytes" if op else "copy_prefix")+"/"+str(n)
                        data.setdefault(key,dict(calls=count)).setdefault(mode,[]).append(total)
        for item in data.values():
            for mode in modes:
                item[mode+"_ns"]=round(statistics.median(item[mode])/item["calls"],2)
        print(json.dumps(dict(cpu="shared linux x86-64",units="ns per batch, medians per call",
                              warmups=2,rounds=10,workloads=data),sort_keys=True,indent=2))


if __name__=="__main__":
    main()
