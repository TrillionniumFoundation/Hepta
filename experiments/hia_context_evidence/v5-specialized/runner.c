#define _GNU_SOURCE
#include <inttypes.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

typedef uint64_t word;
typedef word (*choose_fn)(word,word);
typedef word (*fold_fn)(word);
#define DECLARE(K) extern word K##_choose(word,word); extern word K##_fold(word)
DECLARE(base);
DECLARE(changed);
DECLARE(rust);
DECLARE(cpp);
DECLARE(pure);
DECLARE(special);
DECLARE(rustfast);
DECLARE(cppfast);

enum { METHODS=8, TASKS=7, N=8192, ROUNDS=16, FLOW_TESTS=8192, LOOP_TESTS=1032 };
struct pair {word x,flag;};
struct output {word lane[8];};
struct check {word a,b,expected;};
static struct pair input[TASKS][N];
static struct output expected[TASKS];
static struct check edges[FLOW_TESTS+LOOP_TESTS];
static choose_fn const choose_methods[METHODS]={base_choose,changed_choose,rust_choose,cpp_choose,
    pure_choose,special_choose,rustfast_choose,cppfast_choose};
static fold_fn const fold_methods[METHODS]={base_fold,changed_fold,rust_fold,cpp_fold,
    pure_fold,special_fold,rustfast_fold,cppfast_fold};
static const unsigned repeats[TASKS]={128,128,128,128,32,4,1};
static const unsigned order[METHODS]={0,1,7,2,6,3,5,4};

// All eight implementations pass through one call site per interface.
// Runtime data, lane dependency and accumulation are shared across languages.
__attribute__((noipa))
void work_flow(choose_fn fn,const struct pair *values,unsigned reps,unsigned lane_mask,
               struct output *out) {
    for(unsigned r=0;r<reps;r++)
        for(unsigned i=0;i<N;i++){
            unsigned lane=i&lane_mask;
            out->lane[lane]=fn(values[i].x ^ out->lane[lane],values[i].flag);
        }
}

__attribute__((noipa))
void work_loop(fold_fn fn,const struct pair *values,unsigned reps,struct output *out) {
    for(unsigned r=0;r<reps;r++)
        for(unsigned i=0;i<N;i++)
            out->lane[i&7]+=fn(values[i].x);
}

static int read_vectors(void) {
    return fread(edges,sizeof(edges),1,stdin)==1 &&
           fread(input,sizeof(input),1,stdin)==1 &&
           fread(expected,sizeof(expected),1,stdin)==1 &&
           fgetc(stdin)==EOF && !ferror(stdin);
}

// Full, untimed comparison before the first timed block. Python also supplies
// all eight independent terminal values for each workload.
static int check_all(void) {
    for(unsigned m=0;m<METHODS;m++) {
        for(unsigned i=0;i<FLOW_TESTS+LOOP_TESTS;i++){
            struct check c=edges[i];
            if (i>=FLOW_TESTS && (uint32_t)c.a>131071u) return 0;
            word got=i<FLOW_TESTS?choose_methods[m](c.a,c.b):fold_methods[m](c.a);
            if(got!=c.expected) return 0;
        }
        if(m>=4) {
            // Only the rewritten methods have the necessary bounded work at UINT32_MAX.
            const uint32_t large[]={92680,92681,92682,92683,131071u,1u<<31,UINT32_MAX-1,UINT32_MAX};
            for(unsigned i=0;i<sizeof(large)/sizeof(*large);i++){
                uint64_t n = large[i];
                uint64_t total = n*(n+1)/2;
                if(fold_methods[m](n|UINT64_C(0xff5500aa00000000)) !=
                   (total>UINT32_MAX?UINT32_MAX:total)) return 0;
            }
        }
        for(unsigned t=0;t<TASKS;t++) {
            struct output out={0};
            for(unsigned r=0;r<repeats[t];r++){
                for(unsigned i=0;i<N;i++) {
                    struct pair v=input[t][i];
                    unsigned k=i&(t==3?0u:7u);
                    if(t<4) {
                        word x=(uint32_t)(v.x ^ out.lane[k]);
                        word ref=(uint32_t)((x+1)*(2-(v.flag&1)));
                        word got=choose_methods[m](v.x ^ out.lane[k],v.flag);
                        if(got!=ref) return 0;
                        out.lane[k]=got;
                    } else {
                        word n=(uint32_t)v.x;
                        if(n>191) return 0;
                        word got=fold_methods[m](v.x);
                        if(got!=n*(n+1)/2) return 0;
                        out.lane[k]+=got;
                    }
                }
            }
            if(memcmp(&expected[t],&out,sizeof(out))!=0) return 0;
        }
    }
    return 1;
}

static uint64_t tick(clockid_t kind) {
    struct timespec t;
    if(clock_gettime(kind,&t)!=0) exit(70);
    return (uint64_t)t.tv_sec*1000000000+(uint64_t)t.tv_nsec;
}

static int sample(unsigned t,unsigned m,int round,unsigned rank) {
    struct output out={0};
    uint64_t w=tick(CLOCK_MONOTONIC_RAW),c=tick(CLOCK_THREAD_CPUTIME_ID);
    if(t<4) work_flow(choose_methods[m],input[t],repeats[t],t==3?0u:7u,&out);
    else work_loop(fold_methods[m],input[t],repeats[t],&out);
    uint64_t cpu=tick(CLOCK_THREAD_CPUTIME_ID)-c,wall=tick(CLOCK_MONOTONIC_RAW)-w;
    if(memcmp(&expected[t],&out,sizeof(out))!=0) return 0;
    if(round>=0) {
        printf("%d,%u,%u,%u,%u,%" PRIu64 ",%" PRIu64,round,t,rank,m,repeats[t]*N,wall,cpu);
        for(unsigned j=0;j<8;j++) printf(",%016" PRIx64,out.lane[j]);
        putchar('\n');
    }
    return 1;
}

int main(int argc,char **argv){
    if(argc!=3) return 64;
    unsigned cpu=(unsigned)strtoul(argv[1],NULL,10);
    unsigned pass=(unsigned)strtoul(argv[2],NULL,10);
    if(cpu>=CPU_SETSIZE || pass>1) return 65;
    cpu_set_t mask;
    CPU_ZERO(&mask);
    CPU_SET(cpu,&mask);
    if(sched_setaffinity(0,sizeof(mask),&mask) || sched_getcpu()!=(int)cpu) return 66;
    if(!read_vectors() || !check_all()) return 67;
    for(unsigned t=0;t<TASKS;t++)
        for(unsigned m=0;m<METHODS;m++)
            if(!sample(t,m,-1,m)) return 68;
    for(unsigned r=0;r<ROUNDS;r++)
        for(unsigned i=0;i<TASKS;i++){
            unsigned t=(i+r+3*pass)%TASKS;
            for(unsigned rank=0;rank<METHODS;rank++){
                unsigned m=(order[rank]+r+t+pass)%METHODS;
                if(!sample(t,m,(int)r,rank)) return 69;
            }
        }
    return sched_getcpu()==(int)cpu?0:71;
}
