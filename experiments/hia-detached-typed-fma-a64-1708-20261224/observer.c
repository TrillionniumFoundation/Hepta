/* Independent AAPCS64 private raw-word caller. HIA machine body comes from stock object. */
#define _GNU_SOURCE
#include <assert.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/prctl.h>
#include <sys/auxv.h>
#include <asm/hwcap.h>
#ifndef TWO
#define TWO 0
#endif
extern void typed_entry0(void);
#if TWO
extern void typed_entry1(void);
#endif
struct fp_context {uint64_t function,left,right,requested_cr,requested_sr,status,bits,before_cr,after_cr,before_sr,after_sr,original_cr,original_sr,restored_cr,restored_sr,before_sp,after_sp,before_x18,after_x18,lr_ok,gpr_ok,fpr_ok,third,fourth,fifth,sixth;};
struct fp_context *fp_context;
extern void observe_fp(struct fp_context *);
_Static_assert(sizeof(struct fp_context)==208,"exact six-word context");
_Static_assert(__builtin_offsetof(struct fp_context,third)==176&&__builtin_offsetof(struct fp_context,sixth)==200,"six-word ABI offsets");
static const uint64_t modes[8][2]={{0,0},{0x00400000,0},{0x00800000,0x1f},{0x00c00000,0x80},{0x01000000,0x08000000},{0x02000000,0x9f},{0x00009f00,0},{0x03c00003,0x0800009f}};
static uint64_t calls[8],observed[8][2],dirty_calls,digest=UINT64_C(14695981039346656037);
static void readn(FILE*f,void*b,size_t n){assert(fread(b,1,n,f)==n);}
static uint64_t u64(FILE*f){uint64_t v;readn(f,&v,8);return v;}
static void cap(int k,rlim_t n){struct rlimit r={n,n},s;assert(!setrlimit(k,&r)&&!getrlimit(k,&s)&&s.rlim_cur==n&&s.rlim_max==n);}
static void test(uintptr_t fn,const uint64_t *r,uint64_t expected,unsigned m,int dirty,unsigned argcwords){
 struct fp_context c={0};c.function=fn;c.left=r[0];c.right=r[1];c.third=r[2];c.fourth=r[3];c.fifth=r[4];c.sixth=r[5];
 if(dirty){if(argcwords>0)c.left|=UINT64_C(0xabc123de00000000);if(argcwords>1)c.right|=UINT64_C(0xf123abc400000000);if(argcwords>2)c.third|=UINT64_C(0x8765432100000000);}
 c.requested_cr=modes[m][0];c.requested_sr=modes[m][1];observe_fp(&c);
 assert(c.status==expected&&c.before_cr==c.after_cr&&c.before_sr==c.after_sr&&c.original_cr==c.restored_cr&&c.original_sr==c.restored_sr);
 assert(c.before_sp==c.after_sp&&c.before_sp%16==0&&c.before_x18==c.after_x18&&c.lr_ok==1&&c.gpr_ok==1&&c.fpr_ok==1);
 if(!calls[m]){observed[m][0]=c.before_cr;observed[m][1]=c.before_sr;}else assert(observed[m][0]==c.before_cr&&observed[m][1]==c.before_sr);
 calls[m]++;if(dirty)dirty_calls++;
}
int main(int argc,char**argv){
 assert(argc==6);cap(RLIMIT_CPU,30);cap(RLIMIT_AS,256UL<<20);cap(RLIMIT_STACK,8UL<<20);cap(RLIMIT_FSIZE,16UL<<20);cap(RLIMIT_NOFILE,32);cap(RLIMIT_CORE,0);
 assert(prctl(PR_SET_DUMPABLE,0)==0&&prctl(PR_GET_DUMPABLE)==0);assert((getauxval(AT_HWCAP)&(HWCAP_FP|HWCAP_ASIMD))==(HWCAP_FP|HWCAP_ASIMD));puts("READY exact guest caps");fflush(stdout);assert(getchar()=='Y');
 uintptr_t fns[2]={(uintptr_t)typed_entry0,0};
#if TWO
 fns[1]=(uintptr_t)typed_entry1;
#endif
 size_t off=strtoull(argv[2],NULL,10),len=strtoull(argv[3],NULL,10),anchor=strtoull(argv[4],NULL,10),other=strtoull(argv[5],NULL,10);static uint8_t linked[65536];assert(len>0&&len<=sizeof(linked)&&anchor<len);
 FILE*f=fopen(argv[0],"rb");assert(f&&fseek(f,(long)off,SEEK_SET)==0);readn(f,linked,len);assert(!fclose(f));const uint8_t*map=(const uint8_t*)(fns[0]-anchor);assert(!memcmp(map,linked,len));
#if TWO
 assert(other<len&&fns[1]==(uintptr_t)map+other);
#else
 assert(other==0);
#endif
 f=fopen(argv[1],"rb");assert(f);char magic[8];readn(f,magic,8);assert(!memcmp(magic,"HIA1708A",8));uint64_t n=u64(f),words=u64(f),results=u64(f),scalar32=u64(f);assert(words<=6&&results==1+TWO&&scalar32<=1&&(!scalar32||words<=3));
 for(uint64_t i=0;i<n;i++){
  uint64_t row[8];readn(f,row,sizeof row);unsigned nmodes=(i<16||i%128==0)?8:1;
  for(unsigned r=0;r<results;r++)for(unsigned m=0;m<nmodes;m++)test(fns[r],row,row[6+r],m,0,words);
  if(scalar32&&words&&i<16)test(fns[0],row,row[6],0,1,words);
  for(unsigned j=0;j<8;j++)digest=(digest^row[j])*UINT64_C(1099511628211);
 }
 assert(fgetc(f)==EOF&&!fclose(f)&&!memcmp(map,linked,len));for(unsigned m=0;m<8;m++)printf("MODE %u %" PRIu64 " %016" PRIx64 " %016" PRIx64 "\n",m,calls[m],observed[m][0],observed[m][1]);
 printf("PASS rows %" PRIu64 " results %" PRIu64 " dirty %" PRIu64 " FNV %016" PRIx64 " ABI_X0_X30_SP_X18_X19_X29_D8_D15_FPCR_FPSR\n",n,results,dirty_calls,digest);return 0;
}
