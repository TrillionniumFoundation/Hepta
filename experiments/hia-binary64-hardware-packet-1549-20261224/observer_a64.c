/* Test-only AArch64 observer: exact existing ABI observer assembly is reused
 * byte-for-byte. Its first returned register slot is the new raw-u64 bits,
 * not the historic pair status; the second slot is checked unchanged.
 */
#define _GNU_SOURCE
#include <assert.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/prctl.h>
typedef uint64_t (*fpfn)(uint64_t,uint64_t);
extern uint64_t fp_add_bits(uint64_t,uint64_t),fp_sub_bits(uint64_t,uint64_t),fp_mul_bits(uint64_t,uint64_t),fp_div_bits(uint64_t,uint64_t),fp_sqrt_bits(uint64_t,uint64_t);
extern uint64_t packet_units(uint64_t,uint64_t),packet_unit(uint64_t,uint64_t,uint64_t);
struct fp_context {
 uint64_t function,left,right,requested_cr,requested_sr,status,bits,before_cr,after_cr,before_sr,after_sr,
 original_cr,original_sr,restored_cr,restored_sr,before_sp,after_sp,before_x18,after_x18,lr_ok,gpr_ok,fpr_ok;
};
struct fp_context *fp_context;
extern void observe_fp(struct fp_context *);
_Static_assert(sizeof(struct fp_context)==176,"exact retained assembly context");
static fpfn functions[5]={fp_add_bits,fp_sub_bits,fp_mul_bits,fp_div_bits,fp_sqrt_bits};
static const char *names[5]={"add","sub","mul","div","sqrt"};
typedef struct {uint64_t cr,sr;} mode;
static mode modes[8]={
 {0,0},{UINT64_C(0x00400000),0},{UINT64_C(0x00800000),UINT64_C(0x1f)},
 {UINT64_C(0x00c00000),UINT64_C(0x80)},{UINT64_C(0x01000000),UINT64_C(0x08000000)},
 {UINT64_C(0x02000000),UINT64_C(0x9f)},{UINT64_C(0x00009f00),0},{UINT64_C(0x03c00003),UINT64_C(0x0800009f)}
};
static uint64_t cr_observed[8],sr_observed[8],mode_calls[8],base_calls[5],canary_calls[5],digest[5];
static void read_exact(FILE *f,void *b,size_t n){assert(fread(b,1,n,f)==n);}
static uint64_t u64(FILE *f){uint64_t v;read_exact(f,&v,8);return v;}
static void cap(int k,rlim_t n){struct rlimit r={n,n},now;assert(setrlimit(k,&r)==0&&getrlimit(k,&now)==0&&now.rlim_cur==n&&now.rlim_max==n);}
static void update(int op,uint64_t x){digest[op]=(digest[op]^x)*UINT64_C(1099511628211);}
static void check_row(int op,uint64_t j,uint64_t a,uint64_t b,uint64_t want) {
 int sample=j<(op==4?38:1444)||j%1024==0;
 for(int m=0;m<(sample?8:1);m++){
  struct fp_context c={0};c.function=(uint64_t)(uintptr_t)functions[op];c.left=a;c.right=b;c.requested_cr=modes[m].cr;c.requested_sr=modes[m].sr;
  observe_fp(&c);
  /* Original assembly captures immediate X0 and X1 before observer work. */
  assert(c.status==want&&c.bits==b&&c.before_cr==c.after_cr&&c.before_sr==c.after_sr&&c.original_cr==c.restored_cr&&c.original_sr==c.restored_sr);
  assert(c.before_sp==c.after_sp&&c.before_sp%16==0&&c.before_x18==c.after_x18&&c.lr_ok==1&&c.gpr_ok==1&&c.fpr_ok==1);
  if(!mode_calls[m]){cr_observed[m]=c.before_cr;sr_observed[m]=c.before_sr;}
  else assert(cr_observed[m]==c.before_cr&&sr_observed[m]==c.before_sr);
  mode_calls[m]++;if(m)canary_calls[op]++;else base_calls[op]++;
  update(op,a);update(op,b);update(op,want);update(op,c.before_cr);update(op,c.after_cr);update(op,c.before_sr);update(op,c.after_sr);
 }
}
int main(int argc,char **argv){
 assert(argc==6);cap(RLIMIT_CPU,30);cap(RLIMIT_AS,256UL<<20);cap(RLIMIT_STACK,8UL<<20);cap(RLIMIT_NOFILE,32);cap(RLIMIT_FSIZE,16UL<<20);cap(RLIMIT_CORE,0);
 assert(prctl(PR_SET_DUMPABLE,0)==0&&prctl(PR_GET_DUMPABLE)==0);
 puts("READY exact guest caps");fflush(stdout);assert(getchar()=='Y');
 const size_t off=(size_t)strtoull(argv[3],NULL,10),len=(size_t)strtoull(argv[4],NULL,10),anchor=(size_t)strtoull(argv[5],NULL,10);
 static uint8_t producer_text[65536],packets[5][68];assert(len>0&&len<=sizeof(producer_text)&&anchor<len);
 FILE *self=fopen(argv[0],"rb");assert(self&&fseek(self,(long)off,SEEK_SET)==0);read_exact(self,producer_text,len);assert(fclose(self)==0);
 const uint8_t *mapped=(const uint8_t *)((uintptr_t)packet_units-anchor);assert(!memcmp(mapped,producer_text,len));
 FILE *pkt=fopen(argv[2],"rb");assert(pkt);char magic[8];read_exact(pkt,magic,8);assert(!memcmp(magic,"HIA64PKT",8));
 uint64_t producer_calls=0;
 for(uint64_t t=0;t<2;t++)for(uint64_t op=0;op<5;op++){
  uint64_t n=packet_units(t,op);producer_calls++;assert(n==(t?17:82));
  for(uint64_t i=0;i<n;i++){
   uint64_t v=packet_unit(t,op,i);producer_calls++;
   if(!t){uint8_t expected;read_exact(pkt,&expected,1);assert(v==expected);}
   else {uint32_t expected;read_exact(pkt,&expected,4);assert(v==expected);memcpy(packets[op]+4*i,&expected,4);}
  }
  uint64_t invalid[3]={n,n+1,UINT64_MAX};for(int k=0;k<3;k++){assert(packet_unit(t,op,invalid[k])==UINT64_MAX);producer_calls++;}
 }
 const uint64_t bad[6][2]={{2,0},{UINT64_MAX,0},{0,5},{1,5},{0,UINT64_MAX},{UINT64_MAX,UINT64_MAX}};
 for(int i=0;i<6;i++){assert(packet_units(bad[i][0],bad[i][1])==0&&packet_unit(bad[i][0],bad[i][1],0)==UINT64_MAX);producer_calls+=2;}
 assert(producer_calls==547&&fgetc(pkt)==EOF&&fclose(pkt)==0);
 for(int op=0;op<5;op++){assert(!memcmp((void *)(uintptr_t)functions[op],packets[op],68));digest[op]=UINT64_C(14695981039346656037);}
 FILE *f=fopen(argv[1],"rb");assert(f);read_exact(f,magic,8);assert(!memcmp(magic,"HIA64COA",8));
 uint64_t n=u64(f);assert(n==285036);for(uint64_t i=0;i<n;i++){uint64_t a=u64(f),b=u64(f),aa=u64(f),ss=u64(f);check_row(0,i,a,b,aa);check_row(1,i,a,b,ss);}
 n=u64(f);assert(n==301124);for(uint64_t i=0;i<n;i++){uint64_t a=u64(f),b=u64(f),v=u64(f);check_row(2,i,a,b,v);}
 n=u64(f);assert(n==301072);for(uint64_t i=0;i<n;i++){uint64_t a=u64(f),b=u64(f),v=u64(f);check_row(3,i,a,b,v);}
 n=u64(f);assert(n==274734);for(uint64_t i=0;i<n;i++){uint64_t a=u64(f),v=u64(f);check_row(4,i,a,0,v);}
 assert(fclose(f)==0);assert(!memcmp(mapped,producer_text,len));for(int op=0;op<5;op++)assert(!memcmp((void *)(uintptr_t)functions[op],packets[op],68));
 for(int m=0;m<8;m++)printf("MODE %d %016" PRIx64 " %016" PRIx64 " %016" PRIx64 " %016" PRIx64 " %" PRIu64 "\n",m,modes[m].cr,modes[m].sr,cr_observed[m],sr_observed[m],mode_calls[m]);
 for(int op=0;op<5;op++)printf("PASS %s %" PRIu64 " %" PRIu64 " %016" PRIx64 "\n",names[op],base_calls[op],canary_calls[op],digest[op]);
 printf("PASS producer %" PRIu64 " all_loaded_text_pre_post ABI_X30_SP_X18_X19_X29_D8_D15_FPCR_FPSR\n",producer_calls);return 0;
}
