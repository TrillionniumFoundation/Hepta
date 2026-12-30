/* Copyright 2026 TrillionniumFoundation
 * SPDX-License-Identifier: Apache-2.0
 * Same external u32 ABI and caller object for all three verified implementations.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <string.h>

typedef uint32_t u;
extern u context_scale(u,u);

enum { CALLS=1u<<22, WARM=1u<<17 };

static u initial(u s,u j) { return s+0x9e3779b9u*j; }
static u scale(u a,u b) { return a*3u+b; }
static int verify(u seed) {
    const u edge[]={0,1,2,0x7fffffffu,0x80000000u,0xfffffffeu,0xffffffffu};
    for(unsigned i=0;i<7;++i)
        for(unsigned j=0;j<7;++j)
            if(context_scale(edge[i],edge[j])!=scale(edge[i],edge[j])) return 0;
    u a=seed;
    for(unsigned i=0;i<4096;++i) {
        u b=1664525u*a+1013904223u;
        if(context_scale(a,b)!=scale(a,b)) return 0;
        a=1664525u*b+1013904223u;
    }
    return 1;
}

__attribute__((noinline)) static void chain(u seed,u n,u *out) {
    u x=seed;
    for(u i=0;i<n;++i) x=context_scale(x,i);
    out[0]=x;
}

__attribute__((noinline)) static void lanes(u seed,u n,u *out) {
    u a=initial(seed,0),b=initial(seed,1),c=initial(seed,2),d=initial(seed,3);
    u e=initial(seed,4),f=initial(seed,5),g=initial(seed,6),h=initial(seed,7);
    for(u i=0;i<n;i+=8) {
        a=context_scale(a,i);
        b=context_scale(b,i+1);
        c=context_scale(c,i+2);
        d=context_scale(d,i+3);
        e=context_scale(e,i+4);
        f=context_scale(f,i+5);
        g=context_scale(g,i+6);
        h=context_scale(h,i+7);
    }
    out[0]=a; out[1]=b; out[2]=c; out[3]=d;
    out[4]=e; out[5]=f; out[6]=g; out[7]=h;
}

static int exercise(u seed,u count) {
    u out[8]={0},reference[8]={0};
    void (*test)(u,u,u*)=count==1?chain:lanes;
    test(seed,WARM,out);
    uint64_t start=clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
    test(seed,CALLS,out);
    uint64_t stop=clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
    if(stop<=start) return 0;
    for(u j=0;j<count;++j) reference[j]=initial(seed,j);
    for(u i=0;i<CALLS;++i) {
        u j=i&(count-1u);
        reference[j]=scale(reference[j],i);
    }
    if(memcmp(out,reference,sizeof out)) return 0;
    printf("%u %llu",count,(unsigned long long)(stop-start));
    for(u j=0;j<count;++j) printf(" %u",out[j]);
    putchar('\n');
    return 1;
}

int main(int argc,char **argv) {
    if(argc!=3) return 64;
    const u seed=(u)strtoul(argv[1],NULL,10);
    if(!verify(seed)) return 1;
    const int reverse=!strcmp(argv[2],"1");
    if(!exercise(seed,reverse?8:1) || !exercise(seed,reverse?1:8)) return 2;
    return 0;
}
