#define _GNU_SOURCE
#include <stdint.h>
#include <time.h>
#include <stdlib.h>
typedef uint64_t(*sysv_fn)(uint64_t,uint64_t,uint64_t,uint64_t);
typedef struct {uint64_t a,b,c,d;} args;
static uint64_t stamp(clockid_t id){struct timespec t;if(clock_gettime(id,&t))abort();return (uint64_t)t.tv_sec*1000000000u+(uint64_t)t.tv_nsec;}
__attribute__((noinline,visibility("default")))
int run_checked_sample(sysv_fn fn,const args *in,const uint64_t *want,uint64_t count,uint64_t reps,uint64_t *out){
 if(!fn||!in||!want||!out||count!=512||reps!=256)return 0;
 uint64_t warm=0;for(uint64_t i=0;i<count;i++){uint64_t v=fn(in[i].a,in[i].b,in[i].c,in[i].d);if(v!=want[i])return 0;warm+=v;}
 uint64_t sum=0,wall=stamp(CLOCK_MONOTONIC_RAW),cpu=stamp(CLOCK_THREAD_CPUTIME_ID);
 for(uint64_t r=0;r<reps;r++)for(uint64_t i=0;i<count;i++){const args v=in[i];uint64_t x=fn(v.a,v.b,v.c,v.d);if(x!=want[i])return 0;sum+=x;}
 cpu=stamp(CLOCK_THREAD_CPUTIME_ID)-cpu;wall=stamp(CLOCK_MONOTONIC_RAW)-wall;
 out[0]=sum;out[1]=cpu;out[2]=wall;out[3]=warm;out[4]=count*reps;return cpu!=0&&wall!=0;
}
