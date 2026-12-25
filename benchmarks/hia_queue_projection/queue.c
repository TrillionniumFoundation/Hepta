/* Common caller for the four existing queue implementations on Linux x86-64.
 * Every timed lane has the same function pointer ABI, inputs and accumulation.
 * Loading, validation, allocation of case arrays and reporting are untimed. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <dlfcn.h>
#include <time.h>
#include <sched.h>
#include <inttypes.h>
#include <string.h>

enum { WIDTH = 4, SETS = 4, N = 4096, ROUNDS = 24 };
typedef unsigned long long (*queue_fn)(size_t, unsigned long long, unsigned int, unsigned int);
_Static_assert(sizeof(size_t)==8 && sizeof(unsigned int)==4 && sizeof(unsigned long long)==8,"ABI");
typedef struct { size_t n; unsigned long long data; unsigned int s, p; } Item;
static Item input[SETS][N];
static uint64_t answer[SETS];
static volatile uint64_t sink;

static void check(int ok, const char *msg) {
    if (!ok) { fprintf(stderr,"%s\n",msg); exit(3); }
}
static uint64_t tick(clockid_t c) {
    struct timespec t;
    check(clock_gettime(c,&t)==0,"clock");
    return (uint64_t)t.tv_sec*1000000000 + (uint64_t)t.tv_nsec;
}
static uint64_t sequence = 20261225;
static uint64_t next_value(void) {
    sequence = sequence*UINT64_C(6364136223846793005) + UINT64_C(1442695040888963407);
    return (sequence>>17) ^ (sequence<<33);
}
/* Public, non-cryptographic bitwise checksum as specified by checksum.c. */
static uint64_t expected(Item x) {
    if (x.n>8) return UINT64_C(4294967296);
    uint32_t s = x.s;
    for (size_t j=0; j<x.n; ++j) {
        s ^= (uint8_t)(x.data>>(8*j));
        for (int k=0; k<8; ++k) s = (s>>1) ^ (x.p & (0u-(s&1u)));
    }
    return s;
}
static Item sample(size_t n) {
    Item t;
    t.n=n;
    t.data=next_value();
    t.s=(uint32_t)next_value();
    t.p=(uint32_t)next_value();
    return t;
}
static uint64_t call(queue_fn f, Item v) { return f(v.n,v.data,v.s,v.p); }
static uint64_t batch(queue_fn f,int g) {
    uint64_t sum=0;
    for (int j=0; j<N; j++) sum += call(f,input[g][j]);
    return sum;
}
int main(int argc, char **argv) {
    check(argc==6, "need load-order and four libraries");
    int run=atoi(argv[1]);
    check(run>=0 && run<4,"run");
    cpu_set_t available, selected;
    check(sched_getaffinity(0,sizeof available,&available)==0, "getaffinity");
    int core=-1;
    for (int i=0;i<CPU_SETSIZE;++i)
        if (CPU_ISSET(i,&available)) { core=i; break; }
    check(core>=0,"affinity");
    CPU_ZERO(&selected);
    CPU_SET(core,&selected);
    check(sched_setaffinity(0,sizeof selected,&selected)==0, "setaffinity");
    queue_fn functions[WIDTH];
    for (int j=0;j<WIDTH;++j) {
        int i=(j+run)%WIDTH;
        void *lib = dlopen(argv[i+2],RTLD_NOW|RTLD_LOCAL);
        if (!lib) {fprintf(stderr,"%s\n",dlerror()); return 4;}
        functions[i]=(queue_fn)dlsym(lib,"legacy_checksum_chunk");
        check(functions[i]!=NULL,"missing scalar ABI");
    }
    for (int i=0;i<WIDTH;++i)
        for (int j=0;j<i;++j) check(functions[i]!=functions[j],"same function");
    size_t sizes[] = {0,1,2,3,4,5,6,7,8,9,10,SIZE_MAX};
    for (int j=0;j<4096;++j) {
        Item t=sample(sizes[j%12]);
        for (int i=0;i<WIDTH;++i)
            check(call(functions[i],t)==expected(t),"edge validation");
    }
    for (int g=0;g<SETS;++g) {
        for (int j=0;j<N;++j) {
            Item x=sample(g==0 ? 1 : g==1 ? 4 : g==2 ? 8 : 1+(unsigned)j%8);
            input[g][j]=x;
            answer[g]+=expected(x);
            for (int i=0;i<WIDTH;++i)
                check(call(functions[i],x)==expected(x),"workload validation");
        }
        for (int i=0;i<WIDTH;++i) check(batch(functions[i],g)==answer[g],"warmup");
    }
    const unsigned char order[4][4]={{0,1,3,2},{1,2,0,3},{2,3,1,0},{3,0,2,1}};
    for (int r=0;r<ROUNDS;++r)
        for (int p=0;p<SETS;++p) {
            int g=(p+r+run)%SETS;
            for (int j=0;j<WIDTH;++j) {
                int arm=order[(r+g+run)%4][j];
                uint64_t w0=tick(CLOCK_MONOTONIC_RAW), c0=tick(CLOCK_THREAD_CPUTIME_ID);
                uint64_t total=batch(functions[arm],g);
                uint64_t c1=tick(CLOCK_THREAD_CPUTIME_ID), w1=tick(CLOCK_MONOTONIC_RAW);
                check(total==answer[g] && c1>c0 && w1>w0 && sched_getcpu()==core,"measurement");
                sink=total;
                printf("%d,%d,%d,%d,%d,%d,%"PRIu64",%"PRIu64",%"PRIu64"\n",
                       run,r,g,j,arm,core,w1-w0,c1-c0,total);
            }
        }
    return 0;
}
