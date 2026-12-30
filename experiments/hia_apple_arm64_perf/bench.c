/* Copyright 2026 TrillionniumFoundation
 * SPDX-License-Identifier: Apache-2.0 */
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

typedef uint32_t u;
typedef u (*fn)(u,u);
extern u step(u,u);
extern u hot(u,u);
static fn volatile selected = step;

enum { WARM = 1u<<16, COUNT = 1u<<20 };

static u reference(u a, u b) {
    u t = (a+b) ^ (a-b);
    return (t + t + t + a) ^ b;
}

static u repeat(u x, u n) {
    for (u i=0; i<n; ++i) x=reference(x,i);
    return x;
}

__attribute__((noinline)) u direct(u x, u n) {
    for (u i=0; i<n; ++i) x=step(x,i);
    return x;
}

__attribute__((noinline)) u indirect(u x, u n) {
    fn invoke=selected;
    for (u i=0; i<n; ++i) x=invoke(x,i);
    return x;
}

static int check(u seed) {
    const u edges[]={0,1,2,3,31,0x7fffffff,0x80000000,0x80000001,0xfffffffe,0xffffffff};
    for (u i=0; i<10; ++i) {
        for (u j=0; j<10; ++j)
            if (step(edges[i],edges[j])!=reference(edges[i],edges[j])) return 1;
        if (hot(edges[i],i*19)!=repeat(edges[i],i*19)) return 2;
    }
    u x=seed;
    for (u i=0; i<4096; ++i) {
        u y=x*1664525u+1013904223u;
        if (step(x,y)!=reference(x,y)) return 3;
        x=y*1664525u+1013904223u;
    }
    return 0;
}

static int measure(u mode, u seed, u expect) {
    u warm=repeat(seed,WARM);
    u val;
    uint64_t begin;
    if (mode==0) {
        if (direct(seed,WARM)!=warm) return 10;
        begin=clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
        val=direct(seed,COUNT);
    } else if (mode==1) {
        if (indirect(seed,WARM)!=warm) return 11;
        begin=clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
        val=indirect(seed,COUNT);
    } else {
        if (hot(seed,WARM)!=warm) return 12;
        begin=clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
        val=hot(seed,COUNT);
    }
    uint64_t end=clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
    if (end<=begin || val!=expect) return 13;
    printf("%u %" PRIu64 " %u\n",mode,end-begin,val);
    return 0;
}

int main(int argc, char **argv) {
    if (argc!=3) return 64;
    u seed=(u)strtoul(argv[1],NULL,10);
    int code=check(seed);
    if (code) return code;
    u expected=repeat(seed,COUNT);
    for (int j=0; j<3; ++j) {
        code=measure((u)(argv[2][j]-'0'),seed,expected);
        if (code) return code;
    }
    return 0;
}
