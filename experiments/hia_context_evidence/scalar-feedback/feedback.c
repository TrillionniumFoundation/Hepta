#define _GNU_SOURCE
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <inttypes.h>
#include <sched.h>
#include <time.h>
#include <sys/resource.h>
#include <sys/prctl.h>
#if !defined(__linux__) || !defined(__x86_64__) || !defined(__LP64__)
#error Linux x86-64 SysV is required
#endif
#define CHECK(x) do { if(!(x)) { fprintf(stderr,"failed check at line %d\n", __LINE__); exit(2); } } while(0)
typedef uint64_t U;
#include "fixed.h"
static volatile U sink;
static U now(clockid_t clock) {
    struct timespec ts;
    CHECK(clock_gettime(clock, &ts)==0);
    return (U)ts.tv_sec*UINT64_C(1000000000)+(U)ts.tv_nsec;
}
#define LOOP(N,...) case N: { \
    U (*f)(T##N) = functions[i][k].f##N; \
    for (unsigned j=0; j<count; j++){ \
        const U *a = inputs[j&255u]; \
        if ((j&255u)==0) for (unsigned u=0;u<LANES;u++) previous[u]=0; \
        unsigned lane=j&(LANES-1u); \
        U first=a[0]^previous[lane]; \
        U x = f(__VA_ARGS__); \
        previous[lane]=x; \
        if (verify) CHECK(x==expected[i][j&255u]); \
        sum+=x; \
    } \
    break; }
__attribute__((noipa)) static U batch(unsigned i, unsigned k, unsigned count, int verify) {
    U sum=0,previous[LANES]={0};
    switch(arity[i]) {
      LOOP(1,first)
      LOOP(2,first,a[1])
      LOOP(3,first,a[1],a[2])
      LOOP(4,first,a[1],a[2],a[3])
      LOOP(5,first,a[1],a[2],a[3],a[4])
      LOOP(6,first,a[1],a[2],a[3],a[4],a[5])
      default: abort();
    }
    sink=sum;
    return sum;
}
static void inspect(void) {
    for (unsigned i=0;i<47;i++) for (unsigned k=0;k<3;k++) batch(i,k,256,1);
}
int main(int argc, char **argv) {
    CHECK(argc==2);
    int cpu=atoi(argv[1]);
    CHECK(cpu>=0 && cpu<CPU_SETSIZE);
    cpu_set_t mask;
    CPU_ZERO(&mask);
    CPU_SET(cpu,&mask);
    CHECK(!sched_setaffinity(0,sizeof(mask),&mask) && sched_getcpu()==cpu);
    struct rlimit core={0,0};
    CHECK(!setrlimit(RLIMIT_CORE,&core) && !prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0));
    inspect();
    for (unsigned trial=0;trial<TRIALS;trial++) {
        unsigned i=schedule[trial][0];
        for(unsigned slot=0; slot<3; slot++) {
            unsigned k=schedule[trial][slot+1];
            U warm = batch(i,k,4096,0);
            struct rusage before,after;
            CHECK(!getrusage(RUSAGE_THREAD,&before));
            U a=now(CLOCK_THREAD_CPUTIME_ID), t=now(CLOCK_MONOTONIC_RAW);
            U actual=batch(i,k,CALLS,0);
            U dt=now(CLOCK_MONOTONIC_RAW)-t, da=now(CLOCK_THREAD_CPUTIME_ID)-a;
            CHECK(!getrusage(RUSAGE_THREAD,&after));
            CHECK(dt>0 && da>0 && actual==warm*(CALLS/4096u) && sched_getcpu()==cpu);
            printf("%u %u %u %" PRIu64 " %" PRIu64 " %ld %" PRIu64 "\n",trial,i,k,dt,da,
              (after.ru_nivcsw-before.ru_nivcsw)+(after.ru_nvcsw-before.ru_nvcsw), actual);
        }
    }
    inspect();
    return 0;
}
