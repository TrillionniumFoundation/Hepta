#define _GNU_SOURCE
#include <assert.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#if defined(__aarch64__)
#include <sys/prctl.h>
extern uint64_t packet_units(uint64_t,uint64_t),packet_unit(uint64_t,uint64_t,uint64_t);
extern void mixed_batch(void);
#else
#include <dlfcn.h>
#include <xmmintrin.h>
#endif
struct fp_context {uint64_t function,a,b,c,d,requested_cr,requested_sr,results[5],before_cr,after_cr,before_sr,after_sr,original_cr,original_sr,restored_cr,restored_sr,before_sp,after_sp,before_x18,after_x18,lr_ok,gpr_ok,fpr_ok;};
struct fp_context *fp_context;
_Static_assert(sizeof(struct fp_context)==216,"exact context layout");
extern void observe_fp(struct fp_context*);
typedef struct {uint64_t cr,sr;} mode;
#if defined(__aarch64__)
static mode modes[8]={{0,0},{0x400000,0},{0x800000,0x1f},{0xc00000,0x80},{0x01000000,0x08000000},{0x02000000,0x9f},{0x9f00,0},{0x03c00003,0x0800009f}};
#else
static mode modes[9]={{0x1f80,0},{0x3f80,0},{0x5f80,0},{0x7f80,0},{0x9fc0,0},{0x1f9f,0},{0xdfff,0},{0,0},{0x6000,0}};
#endif
static void readn(FILE*f,void*b,size_t n){assert(fread(b,1,n,f)==n);}
static uint64_t u64(FILE*f){uint64_t v;readn(f,&v,8);return v;}
static void cap(int k,rlim_t n){struct rlimit r={n,n},now;assert(setrlimit(k,&r)==0&&getrlimit(k,&now)==0&&now.rlim_cur==n&&now.rlim_max==n);}
static uint64_t mix(uint64_t h,uint64_t v){return(h^v)*UINT64_C(1099511628211);}
int main(int argc,char**argv){
 cap(RLIMIT_CPU,30);cap(RLIMIT_AS,256UL<<20);cap(RLIMIT_STACK,8UL<<20);cap(RLIMIT_FSIZE,16UL<<20);cap(RLIMIT_NOFILE,32);cap(RLIMIT_CORE,0);
 const uint8_t *producer=NULL;size_t extent=0;uint64_t pcalls=0;void *fn=NULL;const char *fixture,*packetfile;
#if defined(__aarch64__)
 assert(argc==6);assert(prctl(PR_SET_DUMPABLE,0)==0);puts("READY exact guest caps");fflush(stdout);assert(getchar()=='Y');fixture=argv[1];packetfile=argv[2];size_t off=strtoull(argv[3],NULL,10);extent=strtoull(argv[4],NULL,10);size_t anchor=strtoull(argv[5],NULL,10);assert(extent>0&&extent<65536&&anchor<extent);
 static uint8_t linked[65536];FILE*self=fopen(argv[0],"rb");assert(self&&fseek(self,(long)off,SEEK_SET)==0);readn(self,linked,extent);assert(!fclose(self));producer=(const uint8_t*)((uintptr_t)packet_units-anchor);assert(!memcmp(producer,linked,extent));fn=(void*)(uintptr_t)mixed_batch;
#else
 assert(argc==4);fixture=argv[2];packetfile=argv[3];void*h=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);assert(h);fn=dlsym(h,"mixed_batch");assert(fn);
 unsigned char state[512] __attribute__((aligned(16)));__asm__ volatile("fxsave %0":"=m"(state));uint32_t mask;memcpy(&mask,state+28,4);if(!mask)mask=0xffbf;for(size_t i=0;i<sizeof(modes)/sizeof(modes[0]);i++)assert((modes[i].cr&~mask)==0);
#endif
 static uint8_t packet[2][2048];uint64_t lens[2];FILE*pf=fopen(packetfile,"rb");char magic[8];assert(pf);readn(pf,magic,8);assert(!memcmp(magic,"HIAMIXB1",8));
 for(int t=0;t<2;t++){
  uint64_t n=u64(pf);lens[t]=n*(t?4:1);assert(lens[t]<=2048);readn(pf,packet[t],lens[t]);
#if defined(__aarch64__)
  assert(packet_units(t,0)==n);pcalls++;
  for(uint64_t j=0;j<n;j++){uint64_t want;if(!t)want=packet[t][j];else {uint32_t w;memcpy(&w,packet[t]+j*4,4);want=w;}assert(packet_unit(t,0,j)==want);pcalls++;}
  assert(packet_unit(t,0,n)==UINT64_MAX&&packet_unit(t,0,n+1)==UINT64_MAX&&packet_unit(t,0,UINT64_MAX)==UINT64_MAX);pcalls+=3;
#endif
 }
 assert(fgetc(pf)==EOF&&!fclose(pf));
#if defined(__aarch64__)
 uint64_t bad[6][2]={{2,0},{UINT64_MAX,0},{0,1},{1,1},{0,UINT64_MAX},{UINT64_MAX,UINT64_MAX}};
 for(int i=0;i<6;i++){assert(packet_units(bad[i][0],bad[i][1])==0&&packet_unit(bad[i][0],bad[i][1],0)==UINT64_MAX);pcalls+=2;}
 const int target=1;
#else
 const int target=0;
#endif
 assert(!memcmp(fn,packet[target],lens[target]));FILE*f=fopen(fixture,"rb");assert(f);readn(f,magic,8);assert(!memcmp(magic,"HIAMXF01",8));uint64_t n=u64(f);assert(n>0&&n<300000);uint64_t base=0,extra=0,digest=UINT64_C(14695981039346656037);uint64_t modecr[9]={0},modesr[9]={0},mc[9]={0};
 for(uint64_t j=0;j<n;j++){
  uint64_t row[9];readn(f,row,sizeof(row));size_t nm=(j<1024||j%1024==0)?sizeof(modes)/sizeof(modes[0]):1;
  for(size_t m=0;m<nm;m++){struct fp_context c={0};c.function=(uint64_t)(uintptr_t)fn;c.a=row[0];c.b=row[1];c.c=row[2];c.d=row[3];c.requested_cr=modes[m].cr;c.requested_sr=modes[m].sr;observe_fp(&c);
   if(memcmp(c.results,row+4,40)){fprintf(stderr,"row %lu mode %zu\n",j,m);for(int k=0;k<5;k++)fprintf(stderr,"%d %016" PRIx64 " != %016" PRIx64 "\n",k,c.results[k],row[k+4]);return 5;}
   assert(c.before_cr==c.after_cr&&c.before_sr==c.after_sr&&c.original_cr==c.restored_cr&&c.original_sr==c.restored_sr&&c.before_sp==c.after_sp&&c.before_sp%16==0&&c.gpr_ok==1);
#if defined(__aarch64__)
   assert(c.before_x18==c.after_x18&&c.lr_ok==1&&c.fpr_ok==1);
#else
   assert(c.before_cr==modes[m].cr);
#endif
   if(!mc[m]){modecr[m]=c.before_cr;modesr[m]=c.before_sr;}else assert(modecr[m]==c.before_cr&&modesr[m]==c.before_sr);mc[m]++;if(m)extra++;else base++;for(int k=0;k<9;k++)digest=mix(digest,row[k]);digest=mix(digest,c.before_cr);digest=mix(digest,c.before_sr);
  }
 }
 assert(fgetc(f)==EOF&&!fclose(f)&&!memcmp(fn,packet[target],lens[target]));
#if defined(__aarch64__)
 assert(!memcmp(producer,linked,extent));
#else
 (void)producer;(void)extent;
#endif
 for(size_t m=0;m<sizeof(modes)/sizeof(modes[0]);m++)printf("MODE %zu %016" PRIx64 " %016" PRIx64 " %016" PRIx64 " %016" PRIx64 " %" PRIu64 "\n",m,modes[m].cr,modes[m].sr,modecr[m],modesr[m],mc[m]);
 printf("PASS tuple %" PRIu64 " %" PRIu64 " %016" PRIx64 " producer %" PRIu64 "\n",base,extra,digest,pcalls);return 0;
}
