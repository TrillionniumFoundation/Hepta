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
static uint64_t call(fn f,int op,uint64_t x){return op&1?((uint64_t(*)(uint64_t))f)(x):((uint32_t(*)(uint64_t))f)(x);}
typedef struct{uint64_t x,v[6];} row;
static const char *names[6]={"u64_status","u64_value","u64_q32_status","u64_q32_value","i64_q32_status","i64_q32_value"};
static const char *pure[6]={"binary64_rne_u64_status","binary64_rne_u64_value","binary64_rne_u64_q32_status","binary64_rne_u64_q32_value","binary64_rne_i64_q32_status","binary64_rne_i64_q32_bits"};
static const char *arms[6]={"PureHIA","PacketHIA","Rust","CXX","ScopedRust","ScopedCXX"};
static const unsigned reps[6]={32,256,256,256,256,256};
static uint64_t clockns(clockid_t c){struct timespec t;assert(!clock_gettime(c,&t));return 1000000000UL*t.tv_sec+t.tv_nsec;}
static uint64_t hash(uint64_t h,uint64_t x){return(h^x)*UINT64_C(1099511628211);}
static fn sym(void *h,const char *n){dlerror();fn p=(fn)dlsym(h,n);assert(p&&!dlerror());return p;}
static void cap(int k,rlim_t n){struct rlimit r={n,n},s;assert(!setrlimit(k,&r)&&!getrlimit(k,&s)&&s.rlim_cur==n&&s.rlim_max==n);}
static int pin(void){cpu_set_t a,b;assert(!sched_getaffinity(0,sizeof(a),&a));int i;for(i=0;i<CPU_SETSIZE&&!CPU_ISSET(i,&a);i++);assert(i<CPU_SETSIZE);CPU_ZERO(&b);CPU_SET(i,&b);assert(!sched_setaffinity(0,sizeof(b),&b));return i;}
static uint64_t loop(fn f,row *r,size_t n,int op,unsigned rr){uint64_t h=UINT64_C(14695981039346656037);for(unsigned j=0;j<rr;j++)for(size_t i=0;i<n;i++)h=hash(h,f?call(f,op,r[i].x):r[i].v[op]);return h;}
int main(int argc,char **argv){
 assert(argc==12);cap(RLIMIT_CPU,90);cap(RLIMIT_AS,384UL<<20);cap(RLIMIT_STACK,8UL<<20);cap(RLIMIT_FSIZE,16UL<<20);cap(RLIMIT_NOFILE,48);cap(RLIMIT_CORE,0);int cpu=pin();assert(!fesetround(FE_TONEAREST));_mm_setcsr(0x1f80);printf("ENV cpu %d initial MXCSR %x\n",cpu,_mm_getcsr());
 void *h[9];for(int i=0;i<9;i++){h[i]=dlopen(argv[i+1],RTLD_NOW|RTLD_LOCAL);assert(h[i]);}
 fn f[6][6];char b[64];for(int op=0;op<6;op++){f[op][0]=sym(h[0],pure[op]);snprintf(b,sizeof b,"hw_%s",names[op]);f[op][1]=sym(h[op+3],b);snprintf(b,sizeof b,"ref_%s",names[op]);f[op][2]=sym(h[1],b);f[op][3]=sym(h[2],b);snprintf(b,sizeof b,"scope_%s",names[op]);f[op][4]=sym(h[1],b);f[op][5]=sym(h[2],b);}
 uint8_t packets[6][256];uint64_t lengths[6];char pmagic[8];FILE *pf=fopen(argv[11],"rb");assert(pf&&fread(pmagic,1,8,pf)==8&&!memcmp(pmagic,"HIAIQPKT",8));for(int op=0;op<6;op++){assert(fread(&lengths[op],8,1,pf)==1&&lengths[op]<256&&fread(packets[op],1,lengths[op],pf)==lengths[op]&&!memcmp((void*)f[op][1],packets[op],lengths[op]));}assert(!fclose(pf));
 FILE *in=fopen(argv[10],"rb");assert(in);char magic[8];uint64_t n;assert(fread(magic,1,8,in)==8&&!memcmp(magic,"HIAIQRVS",8)&&fread(&n,8,1,in)==1&&n==126054);
 static row rows[126054],sample[8192];assert(fread(rows,sizeof(row),n,in)==n&&fgetc(in)==EOF&&!fclose(in));for(int op=0;op<6;op++)for(int a=0;a<6;a++)for(uint64_t j=0;j<n;j++){_mm_setcsr(0x1f80);assert(call(f[op][a],op,rows[j].x)==rows[j].v[op]);if(a==0||a==1||a>=4)assert(_mm_getcsr()==0x1f80);}
 printf("PASS all_rows %lu calls %lu\n",n,n*36);for(int op=0;op<6;op++)for(int category=0;category<2;category++){
  uint64_t idx[126054],total=0;for(uint64_t j=0;j<n;j++)if((rows[j].v[op&~1]!=0)==category)idx[total++]=j;assert(total>=8192);for(size_t j=0;j<8192;j++)sample[j]=rows[idx[j*total/8192]];uint64_t want[6];for(int a=0;a<6;a++){_mm_setcsr(0x1f80);want[a]=loop(NULL,sample,8192,op,reps[a]);assert(loop(f[op][a],sample,8192,op,1)==loop(NULL,sample,8192,op,1));}
 for(int round=0;round<6;round++)for(int slot=0;slot<6;slot++){
  int a=(round+slot)%6;_mm_setcsr(0x1f80);uint64_t w0=clockns(CLOCK_MONOTONIC_RAW),c0=clockns(CLOCK_PROCESS_CPUTIME_ID),got=loop(f[op][a],sample,8192,op,reps[a]),c1=clockns(CLOCK_PROCESS_CPUTIME_ID),w1=clockns(CLOCK_MONOTONIC_RAW);
  assert(got==want[a]&&c1>c0&&w1>w0&&(_mm_getcsr()&~63u)==0x1f80);printf("TIME %s %s %d %d %s %u %lu %lu %016" PRIx64 "\n",names[op],category?"refusal":"valid",round,slot,arms[a],8192*reps[a],c1-c0,w1-w0,got);fflush(stdout);
 }}
 for(int op=0;op<6;op++){assert(!memcmp((void*)f[op][1],packets[op],lengths[op]));}puts("PASS all expected checksums and packet loaded bytes pre/post");return 0;
}
