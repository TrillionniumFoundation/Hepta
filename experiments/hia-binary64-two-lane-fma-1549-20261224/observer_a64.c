/* Test-only AArch64 raw-triple ABI observer for the finite mixed packet.
 * Retained scalar canary caller is adapted only to pass/read X2. */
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
extern void hw_fma_pair(void);
extern uint64_t packet_units(uint64_t,uint64_t),packet_unit(uint64_t,uint64_t,uint64_t);
struct fp_context {
 uint64_t function,left,right,requested_cr,requested_sr,status,bits,before_cr,after_cr,before_sr,after_sr,
 original_cr,original_sr,restored_cr,restored_sr,before_sp,after_sp,before_x18,after_x18,lr_ok,gpr_ok,fpr_ok,third,fourth,fifth,sixth;
};
struct fp_context *fp_context;
extern void observe_fp(struct fp_context *);
_Static_assert(sizeof(struct fp_context)==208,"raw six-in two-out exact observer context");
_Static_assert(__builtin_offsetof(struct fp_context,third)==176,"third input exact offset");
_Static_assert(__builtin_offsetof(struct fp_context,sixth)==200,"sixth input X5 exact offset");
typedef struct{uint64_t cr,sr;} mode;
static mode modes[8]={
 {0,0},{UINT64_C(0x00400000),0},{UINT64_C(0x00800000),UINT64_C(0x1f)},
 {UINT64_C(0x00c00000),UINT64_C(0x80)},{UINT64_C(0x01000000),UINT64_C(0x08000000)},
 {UINT64_C(0x02000000),UINT64_C(0x9f)},{UINT64_C(0x00009f00),0},{UINT64_C(0x03c00003),UINT64_C(0x0800009f)}
};
static uint64_t cr_observed[8],sr_observed[8],mode_calls[8],base_calls,canary_calls,digest=UINT64_C(14695981039346656037);
static void read_exact(FILE *f,void *b,size_t n){assert(fread(b,1,n,f)==n);}
static uint64_t u64(FILE *f){uint64_t v;read_exact(f,&v,8);return v;}
static void cap(int k,rlim_t n){struct rlimit r={n,n},now;assert(setrlimit(k,&r)==0&&getrlimit(k,&now)==0&&now.rlim_cur==n&&now.rlim_max==n);}
static void update(uint64_t x){digest=(digest^x)*UINT64_C(1099511628211);}
static void check_row(uint64_t j,uint64_t a,uint64_t b,uint64_t c,uint64_t d,uint64_t e,uint64_t f,uint64_t want,uint64_t want1){
 int sample=j<1024||j%512==0;
 for(int m=0;m<(sample?8:1);m++){
  struct fp_context ctx={0};ctx.function=(uint64_t)(uintptr_t)hw_fma_pair;ctx.left=a;ctx.right=b;ctx.third=c;ctx.fourth=d;ctx.fifth=e;ctx.sixth=f;ctx.requested_cr=modes[m].cr;ctx.requested_sr=modes[m].sr;
  observe_fp(&ctx);assert(ctx.status==want&&ctx.bits==want1&&ctx.before_cr==ctx.after_cr&&ctx.before_sr==ctx.after_sr&&ctx.original_cr==ctx.restored_cr&&ctx.original_sr==ctx.restored_sr);
  assert(ctx.before_sp==ctx.after_sp&&ctx.before_sp%16==0&&ctx.before_x18==ctx.after_x18&&ctx.lr_ok==1&&ctx.gpr_ok==1&&ctx.fpr_ok==1);
  if(!mode_calls[m]){cr_observed[m]=ctx.before_cr;sr_observed[m]=ctx.before_sr;}
  else assert(cr_observed[m]==ctx.before_cr&&sr_observed[m]==ctx.before_sr);
  mode_calls[m]++;if(m)canary_calls++;else base_calls++;
  update(a);update(b);update(c);update(d);update(e);update(f);update(want);update(want1);update(ctx.before_cr);update(ctx.after_cr);update(ctx.before_sr);update(ctx.after_sr);
 }
}
int main(int argc,char **argv){
 assert(argc==6);cap(RLIMIT_CPU,30);cap(RLIMIT_AS,256UL<<20);cap(RLIMIT_STACK,8UL<<20);cap(RLIMIT_NOFILE,32);cap(RLIMIT_FSIZE,16UL<<20);cap(RLIMIT_CORE,0);
 assert(prctl(PR_SET_DUMPABLE,0)==0&&prctl(PR_GET_DUMPABLE)==0);assert((getauxval(AT_HWCAP)&(HWCAP_FP|HWCAP_ASIMD))==(HWCAP_FP|HWCAP_ASIMD));puts("READY exact guest caps");fflush(stdout);assert(getchar()=='Y');
 const size_t off=(size_t)strtoull(argv[3],NULL,10),len=(size_t)strtoull(argv[4],NULL,10),anchor=(size_t)strtoull(argv[5],NULL,10);
 static uint8_t producer_text[65536],packet[100];assert(len>0&&len<=sizeof(producer_text)&&anchor<len);
 FILE *self=fopen(argv[0],"rb");assert(self&&fseek(self,(long)off,SEEK_SET)==0);read_exact(self,producer_text,len);assert(fclose(self)==0);const uint8_t *mapped=(const uint8_t *)((uintptr_t)packet_units-anchor);assert(!memcmp(mapped,producer_text,len));
 FILE *pkt=fopen(argv[2],"rb");assert(pkt);char magic[8];read_exact(pkt,magic,8);assert(!memcmp(magic,"HIAF2PK1",8));
 uint64_t producer_calls=0;for(uint64_t t=0;t<2;t++){
  uint64_t n=u64(pkt);assert(packet_units(t,0)==n);producer_calls++;assert(n==(t?25:141));
  for(uint64_t i=0;i<n;i++){uint64_t v=packet_unit(t,0,i);producer_calls++;if(!t){uint8_t expected;read_exact(pkt,&expected,1);assert(v==expected);}else{uint32_t expected;read_exact(pkt,&expected,4);assert(v==expected);memcpy(packet+4*i,&expected,4);}}
  uint64_t bad[3]={n,n+1,UINT64_MAX};for(int k=0;k<3;k++){assert(packet_unit(t,0,bad[k])==UINT64_MAX);producer_calls++;}
 }
 uint64_t bad[6][2]={{2,0},{UINT64_MAX,0},{0,1},{1,1},{0,UINT64_MAX},{UINT64_MAX,UINT64_MAX}};for(int t=0;t<6;t++){assert(packet_units(bad[t][0],bad[t][1])==0&&packet_unit(bad[t][0],bad[t][1],0)==UINT64_MAX);producer_calls+=2;}
 assert(fgetc(pkt)==EOF&&fclose(pkt)==0);assert(!memcmp((void *)(uintptr_t)hw_fma_pair,packet,sizeof(packet)));
 FILE *f=fopen(argv[1],"rb");assert(f);read_exact(f,magic,8);assert(!memcmp(magic,"HIAFMA2X",8));uint64_t n=u64(f);assert(n>197526&&n<250000);for(uint64_t j=0;j<n;j++){uint64_t row[8];read_exact(f,row,sizeof(row));check_row(j,row[0],row[1],row[2],row[3],row[4],row[5],row[6],row[7]);}assert(fgetc(f)==EOF&&fclose(f)==0);assert(!memcmp(mapped,producer_text,len)&&!memcmp((void *)(uintptr_t)hw_fma_pair,packet,sizeof(packet)));printf("FEATURE A64 HWCAP 0x%" PRIx64 "\n",(uint64_t)getauxval(AT_HWCAP));
 for(int m=0;m<8;m++)printf("MODE %d %016" PRIx64 " %016" PRIx64 " %016" PRIx64 " %016" PRIx64 " %" PRIu64 "\n",m,modes[m].cr,modes[m].sr,cr_observed[m],sr_observed[m],mode_calls[m]);
 printf("PASS pair %" PRIu64 " %" PRIu64 " %016" PRIx64 "\n",base_calls,canary_calls,digest);
 printf("PASS producer %" PRIu64 " all_loaded_text_pre_post ABI_X0_X1_X30_SP_X18_X19_X29_D8_D15_FPCR_FPSR\n",producer_calls);return 0;
}
