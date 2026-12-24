#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <dlfcn.h>
#include <sched.h>
#include <inttypes.h>
#include "names.h"
#define N 57
#define V 4096
#define INNER 24
#define RUNS 8
typedef uint64_t(*sysv_fn)(uint64_t,uint64_t,uint64_t,uint64_t);
typedef uint64_t(__attribute__((ms_abi))*ms_fn)(uint64_t,uint64_t,uint64_t,uint64_t);
typedef struct {uint64_t a,b,c,d;} args;
static args in[V];static void *fun[4][N];
static uint64_t mix(uint64_t *x){uint64_t z=(*x+=UINT64_C(0x9e3779b97f4a7c15));z=(z^(z>>30))*UINT64_C(0xbf58476d1ce4e5b9);z=(z^(z>>27))*UINT64_C(0x94d049bb133111eb);return z^(z>>31);}
static uint64_t stamp(clockid_t which){struct timespec t;if(clock_gettime(which,&t))abort();return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static void *open_so(const char*p){void *h=dlopen(p,RTLD_NOW|RTLD_LOCAL);if(!h){fprintf(stderr,"%s\n",dlerror());exit(2);}return h;}
static void *get(void**h,int len,const char*n){for(int k=0;k<len;k++){void *p=dlsym(h[k],n);if(p)return p;}fprintf(stderr,"missing %s\n",n);exit(2);}
int main(int argc,char**argv){
 if(argc!=10)return 2;
 cpu_set_t cpus,one;CPU_ZERO(&cpus);if(sched_getaffinity(0,sizeof cpus,&cpus))abort();int cpu=-1;for(int j=0;j<CPU_SETSIZE;j++)if(CPU_ISSET(j,&cpus)){cpu=j;break;}if(cpu<0)return 2;CPU_ZERO(&one);CPU_SET(cpu,&one);if(sched_setaffinity(0,sizeof one,&one))abort();printf("cpu,%d\n",cpu);
 void *h[9];for(int k=0;k<9;k++)h[k]=open_so(argv[k+1]);
 for(int i=0;i<N;i++){fun[0][i]=get(h,3,names[0][i]);fun[1][i]=get(h+3,2,names[1][i]);fun[2][i]=get(h+5,1,names[2][i]);fun[3][i]=get(h+6,3,names[3][i]);}
 uint64_t seed=UINT64_C(202612242045);uint64_t boundary[]={0,1,2,UINT64_C(0x7fffffffffffffff),UINT64_C(0x8000000000000000),UINT64_MAX};
 for(int j=0;j<V;j++){in[j]=(args){mix(&seed),mix(&seed),mix(&seed),mix(&seed)};if(j<36){in[j].a=boundary[j/6];in[j].b=boundary[j%6];}}
 uint64_t digest=0;for(int i=0;i<N;i++)for(int j=0;j<V;j++){args x=in[j];uint64_t r=((sysv_fn)fun[0][i])(x.a,x.b,x.c,x.d);
 if(r!=((sysv_fn)fun[1][i])(x.a,x.b,x.c,x.d)||r!=((ms_fn)fun[2][i])(x.a,x.b,x.c,x.d)||r!=((ms_fn)fun[3][i])(x.a,x.b,x.c,x.d)){fprintf(stderr,"mismatch %d %d\n",i,j);return 3;}digest=(digest<<7|digest>>57)^r;}
 printf("correctness,%d,%" PRIu64 "\n",N*V,digest);
 int order[8][4]={{0,1,2,3},{1,2,3,0},{2,3,0,1},{3,0,1,2},{3,2,1,0},{2,1,0,3},{1,0,3,2},{0,3,2,1}};uint64_t expect=0;
 for(int run=0;run<RUNS;run++)for(int k=0;k<4;k++){int a=order[run][k];uint64_t acc=0,t=stamp(CLOCK_PROCESS_CPUTIME_ID),w=stamp(CLOCK_MONOTONIC_RAW);
  if(a<2){for(int i=0;i<N;i++){sysv_fn f=(sysv_fn)fun[a][i];for(int l=0;l<INNER;l++)for(int j=0;j<V;j++){args x=in[j];acc+=f(x.a,x.b,x.c,x.d);}}}
  else{for(int i=0;i<N;i++){ms_fn f=(ms_fn)fun[a][i];for(int l=0;l<INNER;l++)for(int j=0;j<V;j++){args x=in[j];acc+=f(x.a,x.b,x.c,x.d);}}}
  uint64_t cpu=stamp(CLOCK_PROCESS_CPUTIME_ID)-t,wall=stamp(CLOCK_MONOTONIC_RAW)-w;if(run==0&&k==0)expect=acc;else if(acc!=expect)return 4;
  printf("sample,%d,%d,%d,%" PRIu64 ",%" PRIu64 ",%" PRIu64 "\n",run,a,k,cpu,wall,acc);fflush(stdout);
 }
 return 0;
}
