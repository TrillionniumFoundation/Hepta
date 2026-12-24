#define _GNU_SOURCE
#include <assert.h>
#include <dlfcn.h>
#include <fenv.h>
#include <inttypes.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <time.h>
#include <xmmintrin.h>
typedef uint64_t(*fn)(uint64_t,uint64_t,uint64_t);
typedef struct{uint64_t a,b,c,w;} row;
static const char*arms[6]={"PureHIA","PacketHIA","Rust","CXX","ScopedRust","ScopedCXX"};
static uint64_t ns(clockid_t c){struct timespec t;assert(!clock_gettime(c,&t));return 1000000000UL*t.tv_sec+t.tv_nsec;}
static void cap(int k,rlim_t n){struct rlimit r={n,n},s;assert(!setrlimit(k,&r)&&!getrlimit(k,&s)&&s.rlim_cur==n&&s.rlim_max==n);}
static int pin(void){cpu_set_t a,b;assert(!sched_getaffinity(0,sizeof(a),&a));int i;for(i=0;i<CPU_SETSIZE&&!CPU_ISSET(i,&a);i++);assert(i<CPU_SETSIZE);CPU_ZERO(&b);CPU_SET(i,&b);assert(!sched_setaffinity(0,sizeof(b),&b));return i;}
static fn symbol(void*h,const char*n){dlerror();fn f=(fn)dlsym(h,n);assert(f&&!dlerror());return f;}
static uint64_t loop(fn f,row*r,size_t n,unsigned reps){uint64_t h=UINT64_C(14695981039346656037);for(unsigned k=0;k<reps;k++)for(size_t j=0;j<n;j++)h=(h^(f?f(r[j].a,r[j].b,r[j].c):r[j].w))*UINT64_C(1099511628211);return h;}
static int normal(uint64_t x){uint64_t e0=(x>>23)&255,e1=(x>>55)&255;return e0>0&&e0<255&&e1>0&&e1<255;}
int main(int argc,char**argv){
 assert(argc==7);cap(RLIMIT_CPU,90);cap(RLIMIT_AS,384UL<<20);cap(RLIMIT_STACK,8UL<<20);cap(RLIMIT_FSIZE,16UL<<20);cap(RLIMIT_NOFILE,48);cap(RLIMIT_CORE,0);int cpu=pin();assert(!fesetround(FE_TONEAREST));_mm_setcsr(0x1f80);printf("ENV cpu %d initial MXCSR %x\n",cpu,_mm_getcsr());
 void*h[4];for(int i=0;i<4;i++){h[i]=dlopen(argv[i+1],RTLD_NOW|RTLD_LOCAL);assert(h[i]);}
 fn f[6]={symbol(h[0],"packed_binary32_fma"),symbol(h[1],"hw_fp32_packed_fma"),symbol(h[2],"fma_ref"),symbol(h[3],"fma_ref"),symbol(h[2],"fma_scoped"),symbol(h[3],"fma_scoped")};
 FILE*pf=fopen(argv[6],"rb");char magic[8];uint64_t len;uint8_t text[128];assert(pf&&fread(magic,1,8,pf)==8&&!memcmp(magic,"HIAF32PK",8)&&fread(&len,8,1,pf)==1&&len<128&&fread(text,1,len,pf)==len&&!memcmp((void*)f[1],text,len)&&!fclose(pf));
 FILE*in=fopen(argv[5],"rb");uint64_t n;assert(in&&fread(magic,1,8,in)==8&&!memcmp(magic,"HIA32FMA",8)&&fread(&n,8,1,in)==1&&n==151077);static row rows[151077],sample[8192];static uint64_t idx[151077];assert(fread(rows,sizeof(row),n,in)==n&&fgetc(in)==EOF&&!fclose(in));
 for(uint64_t i=0;i<n;i++)for(int a=0;a<6;a++){_mm_setcsr(0x1f80);assert(f[a](rows[i].a,rows[i].b,rows[i].c)==rows[i].w);if(a<2||a>=4)assert(_mm_getcsr()==0x1f80);}
 printf("PASS all_rows %lu calls %lu\n",n,n*6);
 for(int cat=0;cat<2;cat++){
  uint64_t total=0;for(uint64_t i=0;i<n;i++)if((normal(rows[i].a)&&normal(rows[i].b)&&normal(rows[i].c))==cat)idx[total++]=i;assert(total>=8192);for(size_t j=0;j<8192;j++)sample[j]=rows[idx[j*total/8192]];printf("STRATUM %d %lu 8192\n",cat,total);
  unsigned reps[6]={8,256,256,256,256,256};uint64_t want[6];for(int a=0;a<6;a++){_mm_setcsr(0x1f80);want[a]=loop(NULL,sample,8192,reps[a]);assert(loop(f[a],sample,8192,1)==loop(NULL,sample,8192,1));}
  for(int round=0;round<6;round++)for(int slot=0;slot<6;slot++){int a=(round+slot)%6;_mm_setcsr(0x1f80);uint64_t w0=ns(CLOCK_MONOTONIC_RAW),c0=ns(CLOCK_PROCESS_CPUTIME_ID),got=loop(f[a],sample,8192,reps[a]),c1=ns(CLOCK_PROCESS_CPUTIME_ID),w1=ns(CLOCK_MONOTONIC_RAW);assert(got==want[a]&&c1>c0&&w1>w0&&(_mm_getcsr()&~63u)==0x1f80);printf("TIME %d %d %d %s %u %lu %lu %016" PRIx64 "\n",cat,round,slot,arms[a],8192*reps[a],c1-c0,w1-w0,got);fflush(stdout);}
 }
 assert(!memcmp((void*)f[1],text,len));puts("PASS all fused checksums and packet loaded bytes pre/post");return 0;
}
