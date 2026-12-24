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
typedef void *fn;
typedef struct{uint64_t a,b,want;} row;
static uint32_t call(fn f,int op,row x){if(!f)return (uint32_t)x.want;return op?((uint32_t(*)(uint64_t,uint64_t))f)(x.a,x.b):((uint32_t(*)(uint64_t))f)(x.a);}
static const char *names[2]={"classify","partial_order"};
static const char *pure[2]={"binary64_classify","binary64_partial_order"};
static const char *arms[6]={"PureHIA","PacketHIA","Rust","CXX","ScopedRust","ScopedCXX"};
static uint64_t ns(clockid_t c){struct timespec t;assert(!clock_gettime(c,&t));return 1000000000UL*t.tv_sec+t.tv_nsec;}
static void cap(int k,rlim_t n){struct rlimit r={n,n},s;assert(!setrlimit(k,&r)&&!getrlimit(k,&s)&&s.rlim_cur==n&&s.rlim_max==n);}
static int pin(void){cpu_set_t a,b;assert(!sched_getaffinity(0,sizeof(a),&a));int i;for(i=0;i<CPU_SETSIZE&&!CPU_ISSET(i,&a);i++);assert(i<CPU_SETSIZE);CPU_ZERO(&b);CPU_SET(i,&b);assert(!sched_setaffinity(0,sizeof(b),&b));return i;}
static fn symbol(void *h,const char *n){dlerror();fn f=dlsym(h,n);assert(f&&!dlerror());return f;}
static uint64_t loop(fn f,row *r,size_t n,int op,unsigned reps){uint64_t h=UINT64_C(14695981039346656037);for(unsigned k=0;k<reps;k++)for(size_t j=0;j<n;j++)h=(h^call(f,op,r[j]))*UINT64_C(1099511628211);return h;}
int main(int argc,char **argv){
 assert(argc==8);cap(RLIMIT_CPU,90);cap(RLIMIT_AS,384UL<<20);cap(RLIMIT_STACK,8UL<<20);cap(RLIMIT_FSIZE,16UL<<20);cap(RLIMIT_NOFILE,48);cap(RLIMIT_CORE,0);int cpu=pin();assert(!fesetround(FE_TONEAREST));_mm_setcsr(0x1f80);printf("ENV cpu %d initial MXCSR %x\n",cpu,_mm_getcsr());
 void *h[5];for(int i=0;i<5;i++){h[i]=dlopen(argv[i+1],RTLD_NOW|RTLD_LOCAL);assert(h[i]);}
 fn f[2][6];char buf[64];for(int op=0;op<2;op++){f[op][0]=symbol(h[0],pure[op]);snprintf(buf,sizeof buf,"hw_%s",names[op]);f[op][1]=symbol(h[op+3],buf);snprintf(buf,sizeof buf,"ref_%s",names[op]);f[op][2]=symbol(h[1],buf);f[op][3]=symbol(h[2],buf);snprintf(buf,sizeof buf,"scope_%s",names[op]);f[op][4]=symbol(h[1],buf);f[op][5]=symbol(h[2],buf);}
 FILE *pf=fopen(argv[7],"rb");char magic[8];uint64_t len[2];uint8_t text[2][128];assert(pf&&fread(magic,1,8,pf)==8&&!memcmp(magic,"HIAIQPKT",8));for(int op=0;op<2;op++)assert(fread(&len[op],8,1,pf)==1&&len[op]<128&&fread(text[op],1,len[op],pf)==len[op]&&!memcmp(f[op][1],text[op],len[op]));assert(!fclose(pf));
 FILE *in=fopen(argv[6],"rb");assert(in&&fread(magic,1,8,in)==8&&!memcmp(magic,"HIACMPO1",8));static row rows[300000],sample[8192];static uint64_t idx[300000];
 for(int op=0;op<2;op++){
  uint64_t n;assert(fread(&n,8,1,in)==1&&n>0&&n<300000&&fread(rows,sizeof(row),n,in)==n);
  for(uint64_t i=0;i<n;i++)for(int a=0;a<6;a++){_mm_setcsr(0x1f80);assert(call(f[op][a],op,rows[i])==rows[i].want);if(a==0||a==1||a>=4)assert(_mm_getcsr()==0x1f80);}
  printf("PASS %s all_rows %lu calls %lu\n",names[op],n,n*6);
  for(int category=0;category<2;category++){
   uint64_t total=0;for(uint64_t i=0;i<n;i++)if((int)(rows[i].want==(op?3:2))==category)idx[total++]=i;assert(total>0);uint64_t m=total<8192?total:8192;for(uint64_t i=0;i<m;i++)sample[i]=rows[idx[i*total/m]];
   unsigned reps[6];uint64_t want[6];for(int a=0;a<6;a++){reps[a]=(unsigned)((a==0?500000UL:2000000UL)/m);if(!reps[a])reps[a]=1;_mm_setcsr(0x1f80);want[a]=loop(NULL,sample,m,op,reps[a]);assert(loop(f[op][a],sample,m,op,1)==loop(NULL,sample,m,op,1));}
   printf("STRATUM %s %d %lu %lu\n",names[op],category,total,m);
   for(int round=0;round<6;round++)for(int slot=0;slot<6;slot++){
    int a=(round+slot)%6;_mm_setcsr(0x1f80);uint64_t w0=ns(CLOCK_MONOTONIC_RAW),c0=ns(CLOCK_PROCESS_CPUTIME_ID),got=loop(f[op][a],sample,m,op,reps[a]),c1=ns(CLOCK_PROCESS_CPUTIME_ID),w1=ns(CLOCK_MONOTONIC_RAW);
    assert(got==want[a]&&c1>c0&&w1>w0&&(_mm_getcsr()&~63u)==0x1f80);printf("TIME %s %d %d %d %s %lu %lu %lu %016" PRIx64 "\n",names[op],category,round,slot,arms[a],m*reps[a],c1-c0,w1-w0,got);fflush(stdout);
   }
  }
 }
 assert(fgetc(in)==EOF&&!fclose(in));for(int op=0;op<2;op++){assert(!memcmp(f[op][1],text[op],len[op]));}puts("PASS all expected checksums and packet loaded bytes pre/post");return 0;
}
