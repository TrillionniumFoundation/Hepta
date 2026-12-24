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
typedef struct{uint64_t lo,hi;} pair;
typedef uint64_t(*scalarfn)(uint64_t,uint64_t,uint64_t);
typedef pair(*pairfn)(uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
typedef struct{uint64_t a,b,c,d,e,f,lo,hi;} row;
static const char*arms[11]={"PureScalar","PacketScalar","PacketSIMD","RustScalar","CXXScalar","ScopedRustScalar","ScopedCXXScalar","RustSIMD","CXXSIMD","ScopedRustSIMD","ScopedCXXSIMD"};
static scalarfn sf[11];static pairfn pf[11];
static void *symbol(void*h,const char*n){dlerror();void*p=dlsym(h,n);assert(p&&!dlerror());return p;}
static pair eval(int arm,const row*r){if(pf[arm])return pf[arm](r->a,r->b,r->c,r->d,r->e,r->f);scalarfn f=sf[arm];assert(f);return(pair){f(r->a,r->b,r->c),f(r->d,r->e,r->f)};}
static uint64_t ns(clockid_t c){struct timespec t;assert(!clock_gettime(c,&t));return 1000000000UL*t.tv_sec+t.tv_nsec;}
static void cap(int k,rlim_t n){struct rlimit r={n,n},s;assert(!setrlimit(k,&r)&&!getrlimit(k,&s)&&s.rlim_cur==n&&s.rlim_max==n);}
static int pin(void){cpu_set_t a,b;assert(!sched_getaffinity(0,sizeof(a),&a));int i;for(i=0;i<CPU_SETSIZE&&!CPU_ISSET(i,&a);i++);assert(i<CPU_SETSIZE);CPU_ZERO(&b);CPU_SET(i,&b);assert(!sched_setaffinity(0,sizeof(b),&b));return i;}
static uint64_t loop(int arm,row*r,size_t n,unsigned reps){uint64_t h=UINT64_C(14695981039346656037);for(unsigned k=0;k<reps;k++)for(size_t j=0;j<n;j++){pair v=arm<0?(pair){r[j].lo,r[j].hi}:eval(arm,&r[j]);h=(h^v.lo)*UINT64_C(1099511628211);h=(h^v.hi)*UINT64_C(1099511628211);}return h;}
static int normal(uint64_t x){uint64_t e=(x>>52)&2047;return e>0&&e<2047;}
static int preserves(int arm){return arm<=2||arm==5||arm==6||arm==9||arm==10;}
int main(int argc,char**argv){
 assert(argc==10);cap(RLIMIT_CPU,90);cap(RLIMIT_AS,384UL<<20);cap(RLIMIT_STACK,8UL<<20);cap(RLIMIT_FSIZE,16UL<<20);cap(RLIMIT_NOFILE,48);cap(RLIMIT_CORE,0);int cpu=pin();assert(!fesetround(FE_TONEAREST));_mm_setcsr(0x1f80);printf("ENV cpu %d initial MXCSR %x\n",cpu,_mm_getcsr());
 void*h[7];for(int i=0;i<7;i++){h[i]=dlopen(argv[i+1],RTLD_NOW|RTLD_LOCAL);assert(h[i]);}
 sf[0]=(scalarfn)symbol(h[0],"binary64_fma_bits");sf[1]=(scalarfn)symbol(h[1],"hw_fma_bits");pf[2]=(pairfn)symbol(h[2],"hw_fma_pair");sf[3]=(scalarfn)symbol(h[3],"fma_ref");sf[4]=(scalarfn)symbol(h[4],"fma_ref");sf[5]=(scalarfn)symbol(h[3],"fma_scoped");sf[6]=(scalarfn)symbol(h[4],"fma_scoped");pf[7]=(pairfn)symbol(h[5],"pair_ref");pf[8]=(pairfn)symbol(h[6],"pair_ref");pf[9]=(pairfn)symbol(h[5],"pair_scoped");pf[10]=(pairfn)symbol(h[6],"pair_scoped");
 FILE*pfp=fopen(argv[9],"rb");char magic[8];uint64_t len;uint8_t text[256];assert(pfp&&fread(magic,1,8,pfp)==8&&!memcmp(magic,"HIAF2PK1",8)&&fread(&len,8,1,pfp)==1&&len<256&&fread(text,1,len,pfp)==len&&!memcmp((void*)pf[2],text,len)&&!fclose(pfp));
 FILE*in=fopen(argv[8],"rb");uint64_t n;assert(in&&fread(magic,1,8,in)==8&&!memcmp(magic,"HIAFMA2X",8)&&fread(&n,8,1,in)==1&&n>197526&&n<250000);static row rows[250000],sample[8192];static uint64_t idx[250000];assert(fread(rows,sizeof(row),n,in)==n&&fgetc(in)==EOF&&!fclose(in));uint64_t modes[]={0x1f80,0x3f80,0x5f80,0x7f80,0x9fc0,0x1f9f,0xdfff,0,0x6000},modecount=0;
 for(uint64_t i=0;i<n;i++)for(int a=0;a<11;a++){_mm_setcsr(0x1f80);pair v=eval(a,&rows[i]);assert(v.lo==rows[i].lo&&v.hi==rows[i].hi);if(preserves(a)){assert(_mm_getcsr()==0x1f80);if(i<1024||i%512==0)for(size_t m=0;m<sizeof(modes)/sizeof(modes[0]);m++){_mm_setcsr((unsigned)modes[m]);v=eval(a,&rows[i]);assert(v.lo==rows[i].lo&&v.hi==rows[i].hi&&_mm_getcsr()==modes[m]);modecount++;}}}
 printf("PASS all_pairs %lu arm_pairs %lu mode_pairs %lu\n",n,n*11,modecount);
 for(int cat=0;cat<2;cat++){
  uint64_t total=0;for(uint64_t i=0;i<n;i++){row*r=&rows[i];if((normal(r->a)&&normal(r->b)&&normal(r->c)&&normal(r->d)&&normal(r->e)&&normal(r->f))==cat)idx[total++]=i;}assert(total>=8192);for(size_t j=0;j<8192;j++)sample[j]=rows[idx[j*total/8192]];printf("STRATUM %d %lu 8192\n",cat,total);
  unsigned reps[11]={8,128,128,128,128,128,128,128,128,128,128};uint64_t want[11];for(int a=0;a<11;a++){_mm_setcsr(0x1f80);want[a]=loop(-1,sample,8192,reps[a]);assert(loop(a,sample,8192,1)==loop(-1,sample,8192,1));}
  for(int round=0;round<11;round++)for(int slot=0;slot<11;slot++){int a=(round+slot)%11;_mm_setcsr(0x1f80);uint64_t w0=ns(CLOCK_MONOTONIC_RAW),c0=ns(CLOCK_PROCESS_CPUTIME_ID),got=loop(a,sample,8192,reps[a]),c1=ns(CLOCK_PROCESS_CPUTIME_ID),w1=ns(CLOCK_MONOTONIC_RAW);assert(got==want[a]&&c1>c0&&w1>w0&&(_mm_getcsr()&~63u)==0x1f80);printf("TIME %d %d %d %s %u %lu %lu %016" PRIx64 "\n",cat,round,slot,arms[a],8192*reps[a],c1-c0,w1-w0,got);fflush(stdout);}
 }
 assert(!memcmp((void*)pf[2],text,len));puts("PASS all pair checksums and packet loaded bytes pre/post");return 0;
}
