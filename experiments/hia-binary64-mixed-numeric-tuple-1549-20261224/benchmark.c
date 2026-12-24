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
typedef uint64_t(*valfn)(uint64_t);
typedef uint32_t(*codefn)(uint64_t);
typedef uint32_t(*orderfn)(uint64_t,uint64_t);
typedef struct{valfn fu,fiq,ruv,risv;codefn rus,riss,cls;orderfn ord;} group;
typedef struct{uint64_t a,b,c,d,result[5];} row;
extern void call_batch(void*,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t*);
static const char *arms[7]={"Batch","SeparatePacket","PureHIA","Rust","CXX","ScopedRust","ScopedCXX"};
static group gs[7];static void*batch;
static void *symbol(void*h,const char*n){dlerror();void*p=dlsym(h,n);assert(p&&!dlerror());return p;}
static void resolve(group*g,void*f,void*r,void*o,const char*prefix){char n[80];
 snprintf(n,sizeof n,"%s_u64",prefix);g->fu=(valfn)symbol(f,n);
 snprintf(n,sizeof n,"%s_i64_q32",prefix);g->fiq=(valfn)symbol(f,n);
 snprintf(n,sizeof n,"%s_u64_status",prefix);g->rus=(codefn)symbol(r,n);
 snprintf(n,sizeof n,"%s_u64_value",prefix);g->ruv=(valfn)symbol(r,n);
 snprintf(n,sizeof n,"%s_i64_q32_status",prefix);g->riss=(codefn)symbol(r,n);
 snprintf(n,sizeof n,"%s_i64_q32_value",prefix);g->risv=(valfn)symbol(r,n);
 snprintf(n,sizeof n,"%s_classify",prefix);g->cls=(codefn)symbol(o,n);
 snprintf(n,sizeof n,"%s_partial_order",prefix);g->ord=(orderfn)symbol(o,n);
}
static void evaluate(int arm,const row*r,uint64_t out[5]){
 if(arm==0){call_batch(batch,r->a,r->b,r->c,r->d,out);return;}
 group*g=&gs[arm];out[0]=g->fu(r->a);out[1]=g->fiq(r->b);uint32_t x=g->rus(r->c);out[2]=g->ruv(r->c);uint32_t y=g->riss(r->d);out[3]=g->risv(r->d);uint32_t c=g->cls(r->c),o=g->ord(r->c,r->d);out[4]=x|((uint64_t)y<<2)|((uint64_t)c<<4)|((uint64_t)o<<7);
}
static uint64_t now(clockid_t c){struct timespec t;assert(!clock_gettime(c,&t));return 1000000000UL*t.tv_sec+t.tv_nsec;}
static void cap(int k,rlim_t n){struct rlimit r={n,n},s;assert(!setrlimit(k,&r)&&!getrlimit(k,&s)&&s.rlim_cur==n&&s.rlim_max==n);}
static int pin(void){cpu_set_t a,b;assert(!sched_getaffinity(0,sizeof(a),&a));int i;for(i=0;i<CPU_SETSIZE&&!CPU_ISSET(i,&a);i++);assert(i<CPU_SETSIZE);CPU_ZERO(&b);CPU_SET(i,&b);assert(!sched_setaffinity(0,sizeof(b),&b));return i;}
static uint64_t loop(int arm,row*r,size_t n,unsigned reps){uint64_t h=UINT64_C(14695981039346656037),v[5];for(unsigned k=0;k<reps;k++)for(size_t j=0;j<n;j++){if(arm<0)memcpy(v,r[j].result,40);else evaluate(arm,&r[j],v);for(int l=0;l<5;l++)h=(h^v[l])*UINT64_C(1099511628211);}return h;}
int main(int argc,char**argv){
 // 1 batch, 8 separate packet libs, 2 pure libs, 6 compiler libs, fixture, packets
 assert(argc==20);cap(RLIMIT_CPU,90);cap(RLIMIT_AS,384UL<<20);cap(RLIMIT_STACK,8UL<<20);cap(RLIMIT_FSIZE,16UL<<20);cap(RLIMIT_NOFILE,64);cap(RLIMIT_CORE,0);int cpu=pin();assert(!fesetround(FE_TONEAREST));_mm_setcsr(0x1f80);printf("ENV cpu %d initial MXCSR %x\n",cpu,_mm_getcsr());
 void*h[17];for(int i=0;i<17;i++){h[i]=dlopen(argv[i+1],RTLD_NOW|RTLD_LOCAL);assert(h[i]);}batch=symbol(h[0],"mixed_batch");
 gs[1]=(group){(valfn)symbol(h[1],"hw_u64"),(valfn)symbol(h[2],"hw_i64_q32"),(valfn)symbol(h[4],"hw_u64_value"),(valfn)symbol(h[6],"hw_i64_q32_value"),(codefn)symbol(h[3],"hw_u64_status"),(codefn)symbol(h[5],"hw_i64_q32_status"),(codefn)symbol(h[7],"hw_classify"),(orderfn)symbol(h[8],"hw_partial_order")};
 gs[2]=(group){(valfn)symbol(h[9],"u64_to_binary64_bits"),(valfn)symbol(h[9],"i64_q32_to_binary64_bits"),(valfn)symbol(h[9],"binary64_rne_u64_value"),(valfn)symbol(h[9],"binary64_rne_i64_q32_bits"),(codefn)symbol(h[9],"binary64_rne_u64_status"),(codefn)symbol(h[9],"binary64_rne_i64_q32_status"),(codefn)symbol(h[10],"binary64_classify"),(orderfn)symbol(h[10],"binary64_partial_order")};
 resolve(&gs[3],h[11],h[12],h[13],"ref");resolve(&gs[4],h[14],h[15],h[16],"ref");resolve(&gs[5],h[11],h[12],h[13],"scope");resolve(&gs[6],h[14],h[15],h[16],"scope");
 FILE*pf=fopen(argv[19],"rb");char magic[8];uint64_t len;uint8_t bytes[2048];assert(pf&&fread(magic,1,8,pf)==8&&!memcmp(magic,"HIAMIXB1",8)&&fread(&len,8,1,pf)==1&&len<2048&&fread(bytes,1,len,pf)==len&&!memcmp(batch,bytes,len)&&!fclose(pf));
 FILE*f=fopen(argv[18],"rb");assert(f&&fread(magic,1,8,f)==8&&!memcmp(magic,"HIAMXF01",8));uint64_t n;assert(fread(&n,8,1,f)==1&&n<300000);static row rows[300000],sample[8192];static uint64_t idx[300000];assert(fread(rows,sizeof(row),n,f)==n&&fgetc(f)==EOF&&!fclose(f));uint64_t v[5],modes[]={0x1f80,0x3f80,0x5f80,0x7f80,0x9fc0,0x1f9f,0xdfff,0,0x6000},modecalls=0;
 for(uint64_t j=0;j<n;j++)for(int a=0;a<7;a++){
  _mm_setcsr(0x1f80);evaluate(a,&rows[j],v);assert(!memcmp(v,rows[j].result,40));if(a<3||a>=5){assert(_mm_getcsr()==0x1f80);
  if(j<1024||j%1024==0)for(size_t m=0;m<sizeof(modes)/sizeof(modes[0]);m++){_mm_setcsr((unsigned)modes[m]);evaluate(a,&rows[j],v);assert(!memcmp(v,rows[j].result,40)&&_mm_getcsr()==modes[m]);modecalls++;}}
 }
 printf("PASS all_rows %lu all_arm_tuples %lu mode_tuples %lu\n",n,n*7,modecalls);
 for(int cat=0;cat<2;cat++){
  uint64_t total=0;for(uint64_t j=0;j<n;j++)if((int)((rows[j].result[4]&15)!=0)==cat)idx[total++]=j;assert(total>=8192);for(size_t j=0;j<8192;j++)sample[j]=rows[idx[j*total/8192]];printf("STRATUM %d %lu 8192\n",cat,total);
  unsigned reps[7]={64,64,16,64,64,64,64};uint64_t want[7];for(int a=0;a<7;a++){_mm_setcsr(0x1f80);want[a]=loop(-1,sample,8192,reps[a]);assert(loop(a,sample,8192,1)==loop(-1,sample,8192,1));}
  for(int round=0;round<7;round++)for(int slot=0;slot<7;slot++){int a=(round+slot)%7;_mm_setcsr(0x1f80);uint64_t w0=now(CLOCK_MONOTONIC_RAW),c0=now(CLOCK_PROCESS_CPUTIME_ID),got=loop(a,sample,8192,reps[a]),c1=now(CLOCK_PROCESS_CPUTIME_ID),w1=now(CLOCK_MONOTONIC_RAW);assert(got==want[a]&&c1>c0&&w1>w0&&(_mm_getcsr()&~63u)==0x1f80);printf("TIME %d %d %d %s %u %lu %lu %016" PRIx64 "\n",cat,round,slot,arms[a],8192*reps[a],c1-c0,w1-w0,got);fflush(stdout);}
 }
 assert(!memcmp(batch,bytes,len));puts("PASS all tuple checksums and batch loaded bytes pre/post");return 0;
}
