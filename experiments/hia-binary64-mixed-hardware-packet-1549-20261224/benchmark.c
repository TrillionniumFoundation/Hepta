/* Compare the exact same earlier mixed rows with 6 raw-integer ABI arms.
 * Prior unscoped Rust/C++ are retained; scoped Rust/C++ comparators add
 * same private FP environment as emitted packet. No timing inside callers.
 */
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
typedef uint64_t (*ternary)(uint64_t,uint64_t,uint64_t);
typedef struct {uint64_t a,b,c,result;} row4;
static const char *arms[6]={"PureHIA","PacketHIA","Rust","CXX","ScopedRust","ScopedCXX"};
static const int base_order[6]={0,1,5,2,4,3};
static const unsigned reps_by_arm[6]={32,2048,2048,2048,2048,2048};
static void read_exact(FILE *f,void *b,size_t n){assert(fread(b,1,n,f)==n);}
static uint64_t u64(FILE *f){uint64_t v;read_exact(f,&v,8);return v;}
static void skip(FILE *f,uint64_t n,uint64_t width){assert(n<400000&&width<=32&&fseek(f,(long)(n*width),SEEK_CUR)==0);}
static uint64_t ns(clockid_t clock){struct timespec t;assert(clock_gettime(clock,&t)==0);return UINT64_C(1000000000)*(uint64_t)t.tv_sec+(uint64_t)t.tv_nsec;}
static uint64_t acc(uint64_t a,uint64_t b){return(a^b)*UINT64_C(1099511628211);}
static void caps(void){const int k[]={RLIMIT_CPU,RLIMIT_AS,RLIMIT_STACK,RLIMIT_NOFILE,RLIMIT_FSIZE,RLIMIT_CORE};const rlim_t n[]={90,384UL<<20,8UL<<20,48,64UL<<20,0};for(size_t i=0;i<6;i++){struct rlimit x={n[i],n[i]},y;assert(setrlimit(k[i],&x)==0&&getrlimit(k[i],&y)==0&&y.rlim_cur==n[i]&&y.rlim_max==n[i]);}}
static int pin_cpu(void){cpu_set_t set,one;assert(sched_getaffinity(0,sizeof(set),&set)==0);int c=-1;for(int j=0;j<CPU_SETSIZE;j++)if(CPU_ISSET(j,&set)){c=j;break;}assert(c>=0);CPU_ZERO(&one);CPU_SET(c,&one);assert(sched_setaffinity(0,sizeof(one),&one)==0&&sched_getaffinity(0,sizeof(set),&set)==0&&CPU_COUNT(&set)==1&&CPU_ISSET(c,&set));return c;}
static void check_rx(uintptr_t ptr,size_t n){FILE *f=fopen("/proc/self/maps","r");assert(f);char line[1024],perms[5];unsigned long lo,hi;int ok=0;while(fgets(line,sizeof(line),f))if(sscanf(line,"%lx-%lx %4s",&lo,&hi,perms)==3&&lo<=ptr&&ptr+n<=hi){assert(perms[0]=='r'&&perms[1]!='w'&&perms[2]=='x');ok=1;break;}assert(ok&&fclose(f)==0);}
static uint64_t expected(const row4 *x,uint64_t n,unsigned reps){uint64_t out=UINT64_C(14695981039346656037);for(unsigned r=0;r<reps;r++)for(uint64_t i=0;i<n;i++)out=acc(out,x[i].result);return out;}
static uint64_t timed(ternary fn,const row4 *x,uint64_t n,unsigned reps){uint64_t out=UINT64_C(14695981039346656037);for(unsigned r=0;r<reps;r++)for(uint64_t i=0;i<n;i++)out=acc(out,fn(x[i].a,x[i].b,x[i].c));return out;}
static void bench(FILE *f,ternary fn[6],const char *name,uint64_t n){
 assert(n==8192);static row4 x[8192];read_exact(f,x,n*sizeof(*x));for(uint64_t i=0;i<n;i++)for(int a=0;a<6;a++)assert(fn[a](x[i].a,x[i].b,x[i].c)==x[i].result);
 uint64_t warm=expected(x,n,1),want[6];for(int a=0;a<6;a++){want[a]=expected(x,n,reps_by_arm[a]);assert(timed(fn[a],x,n,1)==warm);}
 for(int round=0;round<6;round++)for(int slot=0;slot<6;slot++){
  int a=(base_order[slot]+round)%6;unsigned reps=reps_by_arm[a];uint64_t w0=ns(CLOCK_MONOTONIC_RAW),c0=ns(CLOCK_PROCESS_CPUTIME_ID),observed=timed(fn[a],x,n,reps),c1=ns(CLOCK_PROCESS_CPUTIME_ID),w1=ns(CLOCK_MONOTONIC_RAW);
  if(observed!=want[a]||c1<=c0||w1<=w0){fprintf(stderr,"BENCH_REFUSAL %s %s checksum=%016" PRIx64 " expected=%016" PRIx64 " cpu0=%" PRIu64 " cpu1=%" PRIu64 "\n",name,arms[a],observed,want[a],c0,c1);exit(3);}
  printf("TIME %s %d %d %s %" PRIu64 " %" PRIu64 " %" PRIu64 " %016" PRIx64 "\n",name,round,slot,arms[a],n*reps,c1-c0,w1-w0,observed);fflush(stdout);
 }
}
int main(int argc,char **argv){
 assert(argc==10);caps();int cpu=pin_cpu();assert(fesetround(FE_TONEAREST)==0&&fegetround()==FE_TONEAREST);_mm_setcsr(_mm_getcsr()&~((1u<<15)|(1u<<6)|(3u<<13)));unsigned ctrl=_mm_getcsr()&~63u;assert(!(ctrl&((1u<<15)|(1u<<6)|(3u<<13))));
 void *h[6];ternary fn[6];for(int j=0;j<6;j++){h[j]=dlopen(argv[j+1],RTLD_NOW|RTLD_LOCAL);assert(h[j]);dlerror();fn[j]=(ternary)dlsym(h[j],"binary64_mixed_bits");assert(fn[j]&&dlerror()==NULL);}
 size_t off=(size_t)strtoull(argv[8],NULL,10),len=(size_t)strtoull(argv[9],NULL,10);assert(len==124);uint8_t text[124];FILE *image=fopen(argv[2],"rb");assert(image&&fseek(image,(long)off,SEEK_SET)==0);read_exact(image,text,len);assert(fclose(image)==0);check_rx((uintptr_t)fn[1],len);assert(!memcmp((void *)(uintptr_t)fn[1],text,len));
 FILE *f=fopen(argv[7],"rb");assert(f);char magic[8];read_exact(f,magic,8);assert(!memcmp(magic,"HIA64COA",8));uint64_t n=u64(f);assert(n==285036);skip(f,n,32);n=u64(f);assert(n==301124);skip(f,n,24);n=u64(f);assert(n==301072);skip(f,n,24);n=u64(f);assert(n==274734);skip(f,n,16);
 n=u64(f);assert(n==71677);for(uint64_t i=0;i<n;i++){row4 x;read_exact(f,&x,sizeof(x));for(int j=0;j<6;j++)assert(fn[j](x.a,x.b,x.c)==x.result);}
 printf("PASS mixed %" PRIu64 " %" PRIu64 "\n",n,n*6);printf("ENV cpu=%d MXCSR_controls=0x%x RNE FTZ=0 DAZ=0\n",cpu,ctrl);fflush(stdout);
 n=u64(f);bench(f,fn,"normal",n);n=u64(f);bench(f,fn,"wide",n);assert(fgetc(f)==EOF&&fclose(f)==0);assert(!memcmp((void *)(uintptr_t)fn[1],text,len)&&(_mm_getcsr()&~63u)==ctrl&&fegetround()==FE_TONEAREST);check_rx((uintptr_t)fn[1],len);
 for(int j=0;j<6;j++)assert(dlclose(h[j])==0);
 puts("PASS packet_loaded_text_pre_post fp_controls_preserved");return 0;
}
