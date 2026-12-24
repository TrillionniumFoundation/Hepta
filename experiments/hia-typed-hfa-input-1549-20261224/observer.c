/* Independent actual physical typed C caller, not the HIA wrapper emitter. */
#define _GNU_SOURCE
#include <assert.h>
#include <inttypes.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/prctl.h>
#if defined(__aarch64__)
#include <sys/auxv.h>
#include <asm/hwcap.h>
#else
#include <cpuid.h>
#include <xmmintrin.h>
#endif
#if WIDTH==32
typedef float EL; typedef struct { EL a,b; } FP;
#else
typedef double EL; typedef struct { EL a,b; } FP;
#endif
_Static_assert(sizeof(FP)==2*sizeof(EL)&&_Alignof(FP)==sizeof(EL)&&offsetof(FP,b)==sizeof(EL),"exact homogeneous aggregate input/output");
#if ARITY==1
extern FP typed_entry(FP);
#elif ARITY==2
extern FP typed_entry(FP,FP);
#else
extern FP typed_entry(FP,FP,FP);
#endif
extern uint64_t entry0(void);
struct ctx{uint64_t a[6],result[2],sp0,sp1,ok;};extern void abi_probe(struct ctx *);
_Static_assert(sizeof(struct ctx)==88,"exact ABI probe context");
static void cap(int k,rlim_t n){struct rlimit r={n,n},s;assert(!setrlimit(k,&r)&&!getrlimit(k,&s)&&s.rlim_cur==n&&s.rlim_max==n);}
static void readn(FILE*f,void*p,size_t n){assert(fread(p,1,n,f)==n);}
static uint64_t u64(FILE*f){uint64_t v;readn(f,&v,8);return v;}
static FP frombits(const uint64_t *v){FP f;memcpy(&f,v,sizeof f);return f;}
__attribute__((noinline)) static void typed_call(const uint64_t *r,uint64_t *result){
 FP ret;
#if ARITY==1
 ret=typed_entry(frombits(r));
#elif ARITY==2
 ret=typed_entry(frombits(r),frombits(r+2));
#else
 ret=typed_entry(frombits(r),frombits(r+2),frombits(r+4));
#endif
 result[0]=result[1]=0;memcpy(result,&ret,sizeof ret);
}
struct env{uint64_t a,b;};
static struct env current(void){struct env e;
#if defined(__aarch64__)
 __asm__ volatile("mrs %0,fpcr":"=r"(e.a));__asm__ volatile("mrs %0,fpsr":"=r"(e.b));
#else
 e.a=_mm_getcsr();unsigned short cw,sw;__asm__ volatile("fnstcw %0":"=m"(cw));__asm__ volatile("fnstsw %0":"=m"(sw));e.b=(uint64_t)cw|((uint64_t)sw<<16);
#endif
 return e;}
static int equal(struct env a,struct env b){return a.a==b.a&&a.b==b.b;}
static void restore(struct env e){
#if defined(__aarch64__)
 __asm__ volatile("msr fpsr,%0; msr fpcr,%1; isb"::"r"(e.b),"r"(e.a):"memory");
#else
 _mm_setcsr((unsigned)e.a);
#endif
}
static void mode(struct env original,unsigned i){
#if defined(__aarch64__)
 static const uint64_t tbl[8][2]={{0,0},{0x00400000,0},{0x00800000,0x1f},{0x00c00000,0x80},{0x01000000,0x08000000},{0x02000000,0x9f},{0x00009f00,0},{0x03c00003,0x0800009f}};struct env e={(original.a&~UINT64_C(0x03c09f03))|tbl[i][0],(original.b&~UINT64_C(0x0800009f))|tbl[i][1]};restore(e);
#else
 static const unsigned tbl[8]={0,0x2000,0x401f,0x6020,0x8000,0x8021,0x403f,0x6001};_mm_setcsr(((unsigned)original.a&~0xe03fU)|tbl[i]|0x1f80U);
#endif
}
int main(int argc,char**argv){assert(argc==7);cap(RLIMIT_CPU,30);cap(RLIMIT_AS,256UL<<20);cap(RLIMIT_STACK,8UL<<20);cap(RLIMIT_FSIZE,16UL<<20);cap(RLIMIT_NOFILE,32);cap(RLIMIT_CORE,0);assert(prctl(PR_SET_DUMPABLE,0)==0);
#if defined(__aarch64__)
 uint64_t feature=getauxval(AT_HWCAP);assert((feature&(HWCAP_FP|HWCAP_ASIMD))==(HWCAP_FP|HWCAP_ASIMD));
#else
 unsigned a,b,c,d;assert(__get_cpuid(1,&a,&b,&c,&d)&&(d&bit_SSE2));uint64_t feature=d;
#endif
 puts("READY exact guest caps");fflush(stdout);assert(getchar()=='Y');static uint8_t raw[65536],adapter[256];size_t ro=strtoull(argv[2],NULL,10),rn=strtoull(argv[3],NULL,10),anchor=strtoull(argv[4],NULL,10),ao=strtoull(argv[5],NULL,10),an=strtoull(argv[6],NULL,10);assert(rn>0&&rn<=sizeof raw&&an>0&&an<=sizeof adapter&&anchor<rn);FILE*f=fopen(argv[0],"rb");assert(f&&!fseek(f,(long)ro,SEEK_SET));readn(f,raw,rn);assert(!fseek(f,(long)ao,SEEK_SET));readn(f,adapter,an);assert(!fclose(f));const uint8_t*mr=(const uint8_t*)((uintptr_t)entry0-anchor),*ma=(const uint8_t*)(uintptr_t)typed_entry;assert(!memcmp(mr,raw,rn)&&!memcmp(ma,adapter,an));
 f=fopen(argv[1],"rb");assert(f);char magic[8];readn(f,magic,8);assert(!memcmp(magic,"HIAHFIN2",8));uint64_t count=u64(f),digest=UINT64_C(14695981039346656037),calls[8]={0},probes=0;struct env modes[8]={{0,0}};
 for(uint64_t i=0;i<count;i++){uint64_t row[8];readn(f,row,64);unsigned nm=(i<16||i%128==0)?8:1;for(unsigned m=0;m<nm;m++){struct env original=current();mode(original,m);struct env before=current();uint64_t result[2];typed_call(row,result);assert(result[0]==row[6]&&result[1]==row[7]&&equal(before,current()));if(!calls[m])modes[m]=before;else assert(equal(modes[m],before));calls[m]++;if(i<16||i%128==0){struct ctx c={0};memcpy(c.a,row,48);abi_probe(&c);assert(c.ok==1&&c.result[0]==row[6]&&c.result[1]==row[7]&&c.sp0==c.sp1&&(c.sp0&15)==0&&equal(before,current()));probes++;}restore(original);assert(equal(original,current()));}for(unsigned j=0;j<8;j++)digest=(digest^row[j])*UINT64_C(1099511628211);}
 assert(fgetc(f)==EOF&&!fclose(f)&&!memcmp(mr,raw,rn)&&!memcmp(ma,adapter,an));for(unsigned m=0;m<8;m++)printf("MODE %u %" PRIu64 " %016" PRIx64 " %016" PRIx64 "\n",m,calls[m],modes[m].a,modes[m].b);printf("PASS rows %" PRIu64 " probes %" PRIu64 " FNV %016" PRIx64 " FEATURE %016" PRIx64 "\n",count,probes,digest,feature);return 0;}
