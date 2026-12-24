#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <dlfcn.h>
#include <sched.h>
#include <inttypes.h>
#define N 373
#define V 4096
#define INNER 16
#define RUNS 8
typedef uint64_t(__attribute__((ms_abi))*fn)(uint64_t,uint64_t,uint64_t,uint64_t);
typedef struct {uint64_t a,b,c,d;} args;
static args in[V];static fn funcs[4][N];static uint64_t mix(uint64_t *x){uint64_t z=(*x+=UINT64_C(0x9e3779b97f4a7c15));z=(z^(z>>30))*UINT64_C(0xbf58476d1ce4e5b9);z=(z^(z>>27))*UINT64_C(0x94d049bb133111eb);return z^(z>>31);}
static uint64_t stamp(clockid_t which){struct timespec t;if(clock_gettime(which,&t))abort();return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static void *open_so(const char*p){void *h=dlopen(p,RTLD_NOW|RTLD_LOCAL);if(!h){fprintf(stderr,"%s\n",dlerror());exit(2);}return h;}
static fn find(void*h,int i){char name[64];snprintf(name,sizeof name,"conditional_%d",i);fn f=(fn)dlsym(h,name);if(!f){fprintf(stderr,"%s\n",dlerror());exit(2);}return f;}
int main(int argc,char**argv){
 if(argc!=8)return 2;
 cpu_set_t cpus,one;CPU_ZERO(&cpus);if(sched_getaffinity(0,sizeof cpus,&cpus))abort();int cpu=-1;for(int j=0;j<CPU_SETSIZE;j++)if(CPU_ISSET(j,&cpus)){cpu=j;break;}if(cpu<0)return 2;CPU_ZERO(&one);CPU_SET(cpu,&one);if(sched_setaffinity(0,sizeof one,&one))abort();printf("cpu,%d\n",cpu);
 void *h[4];for(int k=0;k<4;k++)h[k]=open_so(argv[k+1]);void *gcc=open_so(argv[5]),*rust=open_so(argv[6]),*alias=open_so(argv[7]);for(int i=0;i<N;i++){funcs[0][i]=find(h[i/96],i);funcs[1][i]=find(gcc,i);funcs[2][i]=find(rust,i);funcs[3][i]=find(alias,i);}
 uint64_t seed=UINT64_C(202612241951);uint64_t boundary[]={0,1,2,UINT64_C(0x7fffffffffffffff),UINT64_C(0x8000000000000000),UINT64_MAX};for(int j=0;j<V;j++){in[j]=(args){mix(&seed),mix(&seed),mix(&seed),mix(&seed)};if(j<36){in[j].a=boundary[j/6];in[j].b=boundary[j%6];}}
 uint64_t digest=0;for(int i=0;i<N;i++)for(int j=0;j<V;j++){args x=in[j];uint64_t r=funcs[0][i](x.a,x.b,x.c,x.d);if(r!=funcs[1][i](x.a,x.b,x.c,x.d)||r!=funcs[2][i](x.a,x.b,x.c,x.d)||r!=funcs[3][i](x.a,x.b,x.c,x.d)){fprintf(stderr,"mismatch %d %d\n",i,j);return 3;}digest=(digest<<7|digest>>57)^r;}
 printf("correctness,%d,%" PRIu64 "\n",N*V,digest);
 int order[8][4]={{0,1,2,3},{1,2,3,0},{2,3,0,1},{3,0,1,2},{3,2,1,0},{2,1,0,3},{1,0,3,2},{0,3,2,1}};uint64_t expect=0;
 for(int run=0;run<RUNS;run++)for(int arm_i=0;arm_i<4;arm_i++){int arm=order[run][arm_i];uint64_t acc=0,t0=stamp(CLOCK_PROCESS_CPUTIME_ID),w0=stamp(CLOCK_MONOTONIC_RAW);
  for(int i=0;i<N;i++){fn f=funcs[arm][i];for(int k=0;k<INNER;k++)for(int j=0;j<V;j++){args x=in[j];acc+=f(x.a,x.b,x.c,x.d);}}
  uint64_t elapsed=stamp(CLOCK_PROCESS_CPUTIME_ID)-t0,wall=stamp(CLOCK_MONOTONIC_RAW)-w0;
  if(run==0&&arm_i==0)expect=acc;else if(acc!=expect)return 4;
  printf("sample,%d,%d,%d,%" PRIu64 ",%" PRIu64 ",%" PRIu64 "\n",run,arm,arm_i,elapsed,wall,acc);fflush(stdout);
 }
 return 0;
}
