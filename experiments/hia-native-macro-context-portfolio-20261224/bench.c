#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <dlfcn.h>
#include <sched.h>
#include <inttypes.h>
#include "groups.h"
#define N 373
#define V 4096
#define INNER 12
#define RUNS 10
#define ARMS 5
typedef uint64_t(__attribute__((ms_abi))*fn)(uint64_t,uint64_t,uint64_t,uint64_t);
typedef struct {uint64_t a,b,c,d;} args;
static args in[V];static fn funcs[ARMS][N];
static uint64_t mix(uint64_t *x){uint64_t z=(*x+=UINT64_C(0x9e3779b97f4a7c15));z=(z^(z>>30))*UINT64_C(0xbf58476d1ce4e5b9);z=(z^(z>>27))*UINT64_C(0x94d049bb133111eb);return z^(z>>31);}
static uint64_t stamp(clockid_t which){struct timespec t;if(clock_gettime(which,&t))abort();return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static void *open_so(const char*p){void *h=dlopen(p,RTLD_NOW|RTLD_LOCAL);if(!h){fprintf(stderr,"%s\n",dlerror());exit(2);}return h;}
static fn find(void*h,int i){char name[64];snprintf(name,sizeof name,"conditional_%d",i);fn f=(fn)dlsym(h,name);if(!f){fprintf(stderr,"%s\n",dlerror());exit(2);}return f;}
int main(int argc,char**argv){
 if(argc!=9)return 2;
 cpu_set_t cpus,one;CPU_ZERO(&cpus);if(sched_getaffinity(0,sizeof cpus,&cpus))abort();int cpu=-1;for(int j=0;j<CPU_SETSIZE;j++)if(CPU_ISSET(j,&cpus)){cpu=j;break;}if(cpu<0)return 2;CPU_ZERO(&one);CPU_SET(cpu,&one);if(sched_setaffinity(0,sizeof one,&one))abort();printf("cpu,%d\n",cpu);
 void *h[4],*other[4];for(int k=0;k<4;k++){h[k]=open_so(argv[k+1]);other[k]=open_so(argv[k+5]);}
 for(int i=0;i<N;i++){funcs[0][i]=find(h[i/96],i);for(int a=1;a<ARMS;a++)funcs[a][i]=find(other[a-1],i);}
 uint64_t seed=UINT64_C(202612242011);uint64_t boundary[]={0,1,2,UINT64_C(0x7fffffffffffffff),UINT64_C(0x8000000000000000),UINT64_MAX};for(int j=0;j<V;j++){in[j]=(args){mix(&seed),mix(&seed),mix(&seed),mix(&seed)};if(j<36){in[j].a=boundary[j/6];in[j].b=boundary[j%6];}}
 uint64_t group_exp[6]={0},digest=0;int counts[6]={0};
 for(int i=0;i<N;i++){int g=group_of[i];counts[g]++;for(int j=0;j<V;j++){args x=in[j];uint64_t r=funcs[0][i](x.a,x.b,x.c,x.d);for(int a=1;a<ARMS;a++)if(r!=funcs[a][i](x.a,x.b,x.c,x.d)){fprintf(stderr,"mismatch %d %d\n",i,j);return 3;}group_exp[g]+=r;digest=(digest<<7|digest>>57)^r;}}
 printf("correctness,%d,%" PRIu64 "\n",N*V,digest);
 for(int run=0;run<RUNS;run++)for(int g0=0;g0<6;g0++){int g=(g0+run)%6;for(int a0=0;a0<ARMS;a0++){int a=(run<5?(a0+run)%5:(4-a0+run)%5);uint64_t acc=0,t0=stamp(CLOCK_PROCESS_CPUTIME_ID),w0=stamp(CLOCK_MONOTONIC_RAW);
  for(int i=0;i<N;i++)if(group_of[i]==g){fn f=funcs[a][i];for(int k=0;k<INNER;k++)for(int j=0;j<V;j++){args x=in[j];acc+=f(x.a,x.b,x.c,x.d);}}
  uint64_t cpu_ns=stamp(CLOCK_PROCESS_CPUTIME_ID)-t0,wall=stamp(CLOCK_MONOTONIC_RAW)-w0;
  if(acc!=group_exp[g]*INNER)return 4;
  printf("sample,%d,%d,%d,%d,%d,%" PRIu64 ",%" PRIu64 ",%" PRIu64 "\n",run,g,a,a0,counts[g]*V*INNER,cpu_ns,wall,acc);fflush(stdout);
 }}
 return 0;
}
