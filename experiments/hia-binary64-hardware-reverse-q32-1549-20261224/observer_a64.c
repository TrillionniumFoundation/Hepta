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
extern uint64_t hw_u64_status(uint64_t,uint64_t),hw_u64_value(uint64_t,uint64_t),hw_u64_q32_status(uint64_t,uint64_t),hw_u64_q32_value(uint64_t,uint64_t),hw_i64_q32_status(uint64_t,uint64_t),hw_i64_q32_value(uint64_t,uint64_t);
extern uint64_t packet_units(uint64_t,uint64_t),packet_unit(uint64_t,uint64_t,uint64_t);
struct fp_context {
 uint64_t function,left,right,requested_cr,requested_sr,status,bits,before_cr,after_cr,before_sr,after_sr,
 original_cr,original_sr,restored_cr,restored_sr,before_sp,after_sp,before_x18,after_x18,lr_ok,gpr_ok,fpr_ok;
};
struct fp_context *fp_context;
extern void observe_fp(struct fp_context *);
_Static_assert(sizeof(struct fp_context)==176,"exact retained assembly context");
static fpfn functions[6]={hw_u64_status,hw_u64_value,hw_u64_q32_status,hw_u64_q32_value,hw_i64_q32_status,hw_i64_q32_value};
static const char *names[6]={"u64_status","u64_value","u64_q32_status","u64_q32_value","i64_q32_status","i64_q32_value"};
typedef struct {uint64_t cr,sr;} mode;
static mode modes[8]={
 {0,0},{UINT64_C(0x00400000),0},{UINT64_C(0x00800000),UINT64_C(0x1f)},
 {UINT64_C(0x00c00000),UINT64_C(0x80)},{UINT64_C(0x01000000),UINT64_C(0x08000000)},
 {UINT64_C(0x02000000),UINT64_C(0x9f)},{UINT64_C(0x00009f00),0},{UINT64_C(0x03c00003),UINT64_C(0x0800009f)}
};
static uint64_t cr_observed[8],sr_observed[8],mode_calls[8],base_calls[6],canary_calls[6],digest[6];
static void read_exact(FILE *f,void *b,size_t n){assert(fread(b,1,n,f)==n);}
static uint64_t u64(FILE *f){uint64_t v;read_exact(f,&v,8);return v;}
static void cap(int k,rlim_t n){struct rlimit r={n,n},now;assert(setrlimit(k,&r)==0&&getrlimit(k,&now)==0&&now.rlim_cur==n&&now.rlim_max==n);}
static void update(int op,uint64_t x){digest[op]=(digest[op]^x)*UINT64_C(1099511628211);}
static void check_row(int op,uint64_t j,uint64_t a,uint64_t b,uint64_t want) {
 int sample=j<512||j%1024==0;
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
 assert(prctl(PR_SET_DUMPABLE,0)==0&&prctl(PR_GET_DUMPABLE)==0);puts("READY exact guest caps");fflush(stdout);assert(getchar()=='Y');
 size_t off=strtoull(argv[3],NULL,10),len=strtoull(argv[4],NULL,10),anchor=strtoull(argv[5],NULL,10);
 static uint8_t text[65536],packets[6][256];uint64_t lengths[6]={0};assert(len>0&&len<=sizeof(text)&&anchor<len);
 FILE *self=fopen(argv[0],"rb");assert(self&&fseek(self,(long)off,SEEK_SET)==0);read_exact(self,text,len);assert(fclose(self)==0);
 const uint8_t *mapped=(const uint8_t *)((uintptr_t)packet_units-anchor);assert(!memcmp(mapped,text,len));
 FILE *pkt=fopen(argv[2],"rb");assert(pkt);char magic[8];read_exact(pkt,magic,8);assert(!memcmp(magic,"HIAIQPKT",8));
 uint64_t calls=0;
 for(uint64_t t=0;t<2;t++)for(uint64_t op=0;op<6;op++){
  uint64_t n=u64(pkt);assert(packet_units(t,op)==n);if(t){assert(n*4<=256);lengths[op]=n*4;}calls++;
  for(uint64_t i=0;i<n;i++){
   uint64_t v=packet_unit(t,op,i);calls++;
   if(!t){uint8_t e;read_exact(pkt,&e,1);assert(v==e);}
   else {uint32_t e;read_exact(pkt,&e,4);assert(v==e);memcpy(packets[op]+4*i,&e,4);}
  }
  assert(packet_unit(t,op,n)==UINT64_MAX&&packet_unit(t,op,n+1)==UINT64_MAX&&packet_unit(t,op,UINT64_MAX)==UINT64_MAX);calls+=3;
 }
 const uint64_t bad[6][2]={{2,0},{UINT64_MAX,0},{0,6},{1,6},{0,UINT64_MAX},{UINT64_MAX,UINT64_MAX}};
 for(int i=0;i<6;i++){assert(packet_units(bad[i][0],bad[i][1])==0&&packet_unit(bad[i][0],bad[i][1],0)==UINT64_MAX);calls+=2;}
 assert(fgetc(pkt)==EOF&&fclose(pkt)==0);
 for(int op=0;op<6;op++){assert(!memcmp((void *)(uintptr_t)functions[op],packets[op],lengths[op]));digest[op]=UINT64_C(14695981039346656037);}
 FILE *f=fopen(argv[1],"rb");assert(f);read_exact(f,magic,8);assert(!memcmp(magic,"HIAIQRVS",8));
 uint64_t n=u64(f);assert(n==126054);for(uint64_t i=0;i<n;i++){uint64_t x=u64(f);for(int op=0;op<6;op++)check_row(op,i,x,UINT64_C(0x137b00000000)+i,u64(f));}
 assert(fgetc(f)==EOF&&fclose(f)==0&&!memcmp(mapped,text,len));
 for(int op=0;op<6;op++)assert(!memcmp((void *)(uintptr_t)functions[op],packets[op],lengths[op]));
 for(int m=0;m<8;m++)printf("MODE %d %016" PRIx64 " %016" PRIx64 " %016" PRIx64 " %016" PRIx64 " %" PRIu64 "\n",m,modes[m].cr,modes[m].sr,cr_observed[m],sr_observed[m],mode_calls[m]);
 for(int op=0;op<6;op++)printf("PASS %s %" PRIu64 " %" PRIu64 " %016" PRIx64 "\n",names[op],base_calls[op],canary_calls[op],digest[op]);
 printf("PASS producer %" PRIu64 " all_loaded_pre_post exact_ABI_env\n",calls);return 0;
}
