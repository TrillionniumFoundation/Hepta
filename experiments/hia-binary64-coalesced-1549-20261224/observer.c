// Exact arithmetic correctness and paired native benchmark, same raw ABI.
// All timed arms execute identical preverified input rows.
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
typedef uint64_t (*unary)(uint64_t);
typedef uint64_t (*binary)(uint64_t,uint64_t);
typedef uint64_t (*ternary)(uint64_t,uint64_t,uint64_t);
typedef struct {uint64_t a,b,c,result;} row4;
static const char *arms[3]={"HIA","Rust","CXX"};
static const int permutations[6][3]={{0,1,2},{0,2,1},{1,0,2},{1,2,0},{2,0,1},{2,1,0}};
static void read_exact(FILE *f,void *b,size_t n) { assert(fread(b,1,n,f)==n); }
static uint64_t u64(FILE *f) { uint64_t v;read_exact(f,&v,8);return v; }
static void *symbol(void *h,const char *n) { dlerror();void *p=dlsym(h,n);assert(p && dlerror()==NULL);return p; }
static uint64_t ns(clockid_t clock) {struct timespec t;assert(clock_gettime(clock,&t)==0);return UINT64_C(1000000000)*(uint64_t)t.tv_sec+(uint64_t)t.tv_nsec;}
static uint64_t mix_acc(uint64_t a,uint64_t b) {return (a^b)*UINT64_C(1099511628211);}
static void caps(void) {
 struct rlimit r;
 const int limits[]={RLIMIT_CPU,RLIMIT_AS,RLIMIT_STACK,RLIMIT_NOFILE,RLIMIT_FSIZE,RLIMIT_CORE};
 const rlim_t vals[]={60,384UL<<20,8UL<<20,32,64UL<<20,0};
 for(size_t i=0;i<sizeof(limits)/sizeof(limits[0]);i++) {
   struct rlimit x={vals[i],vals[i]};assert(setrlimit(limits[i],&x)==0&&getrlimit(limits[i],&r)==0&&r.rlim_cur==vals[i]&&r.rlim_max==vals[i]);
 }
}
static int pin_cpu(void) {
 cpu_set_t cp,one;assert(sched_getaffinity(0,sizeof(cp),&cp)==0);int selected=-1;
 for(int j=0;j<CPU_SETSIZE;j++)if(CPU_ISSET(j,&cp)){selected=j;break;}
 assert(selected>=0);CPU_ZERO(&one);CPU_SET(selected,&one);assert(sched_setaffinity(0,sizeof(one),&one)==0);
 assert(sched_getaffinity(0,sizeof(cp),&cp)==0&&CPU_COUNT(&cp)==1&&CPU_ISSET(selected,&cp));return selected;
}
static void verify_rx(uintptr_t base,size_t n) {
 FILE *f=fopen("/proc/self/maps","r");assert(f);char line[1024],perms[5];unsigned long lo,hi;int found=0;
 while(fgets(line,sizeof(line),f))if(sscanf(line,"%lx-%lx %4s",&lo,&hi,perms)==3&&lo<=base&&base+n<=hi){assert(perms[0]=='r'&&perms[1]!='w'&&perms[2]=='x');found=1;break;}
 assert(found&&fclose(f)==0);
}
static void check_mixed(FILE *f,ternary fn[3],uint64_t n) {
 for(uint64_t j=0;j<n;j++){row4 x;read_exact(f,&x,sizeof(x));for(int a=0;a<3;a++)assert(fn[a](x.a,x.b,x.c)==x.result);}
}
static uint64_t expected(const row4 *x,uint64_t n,unsigned reps) {
 uint64_t out=UINT64_C(14695981039346656037);for(unsigned r=0;r<reps;r++)for(uint64_t i=0;i<n;i++)out=mix_acc(out,x[i].result);return out;
}
static uint64_t timed(ternary fn,const row4 *x,uint64_t n,unsigned reps) {
 uint64_t out=UINT64_C(14695981039346656037);for(unsigned r=0;r<reps;r++)for(uint64_t i=0;i<n;i++)out=mix_acc(out,fn(x[i].a,x[i].b,x[i].c));return out;
}
static void bench(FILE *f,ternary fn[3],const char *name,uint64_t n) {
 assert(n==8192);static row4 x[8192];read_exact(f,x,n*sizeof(*x));
 for(uint64_t i=0;i<n;i++)for(int a=0;a<3;a++)assert(fn[a](x[i].a,x[i].b,x[i].c)==x[i].result);
 const unsigned reps_by_arm[3]={32,2048,2048};uint64_t want_by_arm[3],warm=expected(x,n,1);for(int a=0;a<3;a++)want_by_arm[a]=expected(x,n,reps_by_arm[a]);
 for(int a=0;a<3;a++)assert(timed(fn[a],x,n,1)==warm);
 for(int round=0;round<6;round++)for(int o=0;o<3;o++){
   int a=permutations[round][o];unsigned reps=reps_by_arm[a];uint64_t want=want_by_arm[a];uint64_t w0=ns(CLOCK_MONOTONIC_RAW),c0=ns(CLOCK_PROCESS_CPUTIME_ID);
   uint64_t observed=timed(fn[a],x,n,reps);
   uint64_t c1=ns(CLOCK_PROCESS_CPUTIME_ID),w1=ns(CLOCK_MONOTONIC_RAW);
   if(!(observed==want&&c1>c0&&w1>w0)){fprintf(stderr,"TIMING_FAILURE corpus=%s arm=%s observed=%016" PRIx64 " want=%016" PRIx64 " cpu0=%" PRIu64 " cpu1=%" PRIu64 " wall0=%" PRIu64 " wall1=%" PRIu64 "\n",name,arms[a],observed,want,c0,c1,w0,w1);exit(3);}
   printf("TIME %s %d %d %s %" PRIu64 " %" PRIu64 " %" PRIu64 " %016" PRIx64 "\n",name,round,o,arms[a],n*reps,c1-c0,w1-w0,observed);
   fflush(stdout);
 }
}
int main(int argc,char **argv) {
 assert(argc==8);caps();int cpu=pin_cpu();assert(fesetround(FE_TONEAREST)==0&&fegetround()==FE_TONEAREST);
 unsigned csr=_mm_getcsr();_mm_setcsr(csr&~((1u<<15)|(1u<<6)|(3u<<13)));unsigned ctrl=_mm_getcsr()&~63u;
 assert(!(ctrl&((1u<<15)|(1u<<6)|(3u<<13))));
 void *h[3];for(int i=0;i<3;i++){h[i]=dlopen(argv[i+1],RTLD_NOW|RTLD_LOCAL);assert(h[i]);}
 binary add=(binary)symbol(h[0],"binary64_add_bits"),sub=(binary)symbol(h[0],"binary64_sub_bits"),mul=(binary)symbol(h[0],"binary64_mul_bits"),divfn=(binary)symbol(h[0],"binary64_div_bits");unary sq=(unary)symbol(h[0],"binary64_sqrt_bits");ternary mixed[3];for(int i=0;i<3;i++)mixed[i]=(ternary)symbol(h[i],"binary64_mixed_bits");
 size_t file_offset=(size_t)strtoull(argv[5],NULL,10),len=(size_t)strtoull(argv[6],NULL,10),anchor_offset=(size_t)strtoull(argv[7],NULL,10);
 assert(len>0&&len<=1048576&&anchor_offset<len);
 static uint8_t expected_text[1048576];FILE *image=fopen(argv[1],"rb");assert(image&&fseek(image,(long)file_offset,SEEK_SET)==0);read_exact(image,expected_text,len);assert(fclose(image)==0);
 const uint8_t *mapped=(const uint8_t *)((uintptr_t)add-anchor_offset);verify_rx((uintptr_t)mapped,len);assert(memcmp(mapped,expected_text,len)==0);
 FILE *f=fopen(argv[4],"rb");assert(f);char magic[8];read_exact(f,magic,8);assert(!memcmp(magic,"HIA64COA",8));
 uint64_t n=u64(f);assert(n==285036);
 for(uint64_t i=0;i<n;i++){uint64_t a=u64(f),b=u64(f),x=u64(f),y=u64(f);assert(add(a,b)==x&&sub(a,b)==y);}
 printf("PASS add_sub %" PRIu64 " %" PRIu64 "\n",n,2*n);
 n=u64(f);assert(n==301124);for(uint64_t i=0;i<n;i++){uint64_t a=u64(f),b=u64(f),x=u64(f);assert(mul(a,b)==x);}printf("PASS mul %" PRIu64 " %" PRIu64 "\n",n,n);
 n=u64(f);assert(n==301072);for(uint64_t i=0;i<n;i++){uint64_t a=u64(f),b=u64(f),x=u64(f);assert(divfn(a,b)==x);}printf("PASS div %" PRIu64 " %" PRIu64 "\n",n,n);
 n=u64(f);assert(n==274734);for(uint64_t i=0;i<n;i++){uint64_t a=u64(f),x=u64(f);assert(sq(a)==x);}printf("PASS sqrt %" PRIu64 " %" PRIu64 "\n",n,n);
 n=u64(f);assert(n>0&&n<=100000);check_mixed(f,mixed,n);printf("PASS mixed %" PRIu64 " %" PRIu64 "\n",n,3*n);
 printf("ENV cpu=%d mxcsr_controls=0x%x rounding=RNE FTZ=0 DAZ=0\n",cpu,ctrl);fflush(stdout);
 n=u64(f);bench(f,mixed,"normal",n);n=u64(f);bench(f,mixed,"wide",n);
 assert(fgetc(f)==EOF&&fclose(f)==0);assert(!memcmp(mapped,expected_text,len)&&(_mm_getcsr()&~63u)==ctrl&&fegetround()==FE_TONEAREST);verify_rx((uintptr_t)mapped,len);
 for(int i=0;i<3;i++)assert(dlclose(h[i])==0);
 puts("PASS loaded_text_pre_post fp_controls_preserved");return 0;
}
