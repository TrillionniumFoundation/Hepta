#define _GNU_SOURCE
#include <stdint.h>
#include <time.h>
#include <stdlib.h>
typedef uint64_t(__attribute__((ms_abi))*ms_fn)(uint64_t,uint64_t,uint64_t,uint64_t);
typedef struct {uint64_t a,b,c,d;} args;
static uint64_t stamp(clockid_t id){struct timespec t;if(clock_gettime(id,&t))abort();return (uint64_t)t.tv_sec*1000000000u+(uint64_t)t.tv_nsec;}
__attribute__((noinline,visibility("default")))
int run_sample(ms_fn fn,const args *in,uint64_t count,uint64_t reps,uint64_t *out){
 if(!fn||!in||!out||count!=512||reps!=256)return 0;
 // Same warm-up and indirect Microsoft x64 call boundary for each arm.
 uint64_t warm=0;for(uint64_t i=0;i<count;i++)warm+=fn(in[i].a,in[i].b,in[i].c,in[i].d);
 uint64_t sum=0,wall=stamp(CLOCK_MONOTONIC_RAW),cpu=stamp(CLOCK_THREAD_CPUTIME_ID);
 for(uint64_t r=0;r<reps;r++)for(uint64_t i=0;i<count;i++){const args v=in[i];sum+=fn(v.a,v.b,v.c,v.d);}
 cpu=stamp(CLOCK_THREAD_CPUTIME_ID)-cpu;wall=stamp(CLOCK_MONOTONIC_RAW)-wall;
 out[0]=sum;out[1]=cpu;out[2]=wall;out[3]=warm;return cpu!=0&&wall!=0;
}
