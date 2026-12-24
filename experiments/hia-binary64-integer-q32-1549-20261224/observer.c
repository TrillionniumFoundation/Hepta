/* Exact stock direct machine output observer for complementary conversion.
 * Only this independent test caller is compiled by C. */
#define _GNU_SOURCE
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <inttypes.h>
#include <sys/resource.h>
#if defined(__aarch64__)
#include <sys/prctl.h>
#else
#include <dlfcn.h>
#endif
typedef uint64_t (*ufn)(uint64_t);
typedef uint32_t (*sfn)(uint64_t);
#if defined(__aarch64__)
extern uint64_t u64_to_binary64_bits(uint64_t),i64_bits_to_binary64_bits(uint64_t),u64_q32_to_binary64_bits(uint64_t),i64_q32_to_binary64_bits(uint64_t);
extern uint32_t binary64_rne_u64_status(uint64_t),binary64_rne_u64_q32_status(uint64_t),binary64_rne_i64_q32_status(uint64_t);
extern uint64_t binary64_rne_u64_value(uint64_t),binary64_rne_u64_q32_value(uint64_t),binary64_rne_i64_q32_bits(uint64_t);
static ufn forwards[4]={u64_to_binary64_bits,i64_bits_to_binary64_bits,u64_q32_to_binary64_bits,i64_q32_to_binary64_bits};
static sfn statuses[3]={binary64_rne_u64_status,binary64_rne_u64_q32_status,binary64_rne_i64_q32_status};
static ufn values[3]={binary64_rne_u64_value,binary64_rne_u64_q32_value,binary64_rne_i64_q32_bits};
#else
static ufn forwards[4],values[3];static sfn statuses[3];
static const char *fnames[]={"u64_to_binary64_bits","i64_bits_to_binary64_bits","u64_q32_to_binary64_bits","i64_q32_to_binary64_bits"};
static const char *snames[]={"binary64_rne_u64_status","binary64_rne_u64_q32_status","binary64_rne_i64_q32_status"};
static const char *vnames[]={"binary64_rne_u64_value","binary64_rne_u64_q32_value","binary64_rne_i64_q32_bits"};
static void *get(void *h,const char *n){dlerror();void *v=dlsym(h,n);assert(v&&dlerror()==NULL);return v;}
#endif
static void read_exact(FILE *f,void *b,size_t n){assert(fread(b,1,n,f)==n);}
static uint64_t u64(FILE *f){uint64_t v;read_exact(f,&v,8);return v;}
static void cap(int k,rlim_t n){struct rlimit r={n,n},now;assert(setrlimit(k,&r)==0&&getrlimit(k,&now)==0&&now.rlim_cur==n&&now.rlim_max==n);}
static uint64_t digest(uint64_t h,uint64_t v){return(h^v)*UINT64_C(1099511628211);}
int main(int argc,char **argv){
 cap(RLIMIT_CPU,30);cap(RLIMIT_AS,256UL<<20);cap(RLIMIT_STACK,8UL<<20);cap(RLIMIT_NOFILE,32);cap(RLIMIT_FSIZE,16UL<<20);cap(RLIMIT_CORE,0);
 const char *image,*fixture;size_t file_off,len,anchor_off;
#if defined(__aarch64__)
 assert(argc==5);assert(prctl(PR_SET_DUMPABLE,0)==0&&prctl(PR_GET_DUMPABLE)==0);puts("READY exact guest caps");fflush(stdout);assert(getchar()=='Y');
 image=argv[0];fixture=argv[1];file_off=(size_t)strtoull(argv[2],NULL,10);len=(size_t)strtoull(argv[3],NULL,10);anchor_off=(size_t)strtoull(argv[4],NULL,10);
#else
 assert(argc==6);image=argv[1];fixture=argv[2];file_off=(size_t)strtoull(argv[3],NULL,10);len=(size_t)strtoull(argv[4],NULL,10);anchor_off=(size_t)strtoull(argv[5],NULL,10);
 void *h=dlopen(image,RTLD_NOW|RTLD_LOCAL);assert(h);for(int j=0;j<4;j++)forwards[j]=(ufn)get(h,fnames[j]);for(int j=0;j<3;j++){statuses[j]=(sfn)get(h,snames[j]);values[j]=(ufn)get(h,vnames[j]);}
#endif
 static uint8_t linked[65536];assert(len>0&&len<=sizeof(linked)&&anchor_off<len);FILE *im=fopen(image,"rb");assert(im&&fseek(im,(long)file_off,SEEK_SET)==0);read_exact(im,linked,len);assert(fclose(im)==0);
 const uint8_t *mapped=(const uint8_t *)((uintptr_t)forwards[0]-anchor_off);assert(!memcmp(mapped,linked,len));
 FILE *f=fopen(fixture,"rb");assert(f);char magic[8];read_exact(f,magic,8);assert(!memcmp(magic,"HIA64IQ3",8));
 uint64_t n=u64(f),hf=UINT64_C(14695981039346656037),hr=hf;for(uint64_t i=0;i<n;i++){uint64_t v=u64(f);hf=digest(hf,v);for(int j=0;j<4;j++){uint64_t want=u64(f),actual=forwards[j](v);assert(actual==want);hf=digest(hf,actual);}}
 printf("PASS forward %" PRIu64 " %" PRIu64 " %016" PRIx64 "\n",n,4*n,hf);
 n=u64(f);for(uint64_t i=0;i<n;i++){uint64_t v=u64(f);hr=digest(hr,v);for(int j=0;j<3;j++){uint64_t ws=u64(f),wv=u64(f);uint32_t s=statuses[j](v);uint64_t x=values[j](v);assert((uint64_t)s==ws&&x==wv);hr=digest(hr,s);hr=digest(hr,x);}}
 printf("PASS reverse %" PRIu64 " %" PRIu64 " %016" PRIx64 "\n",n,6*n,hr);
 assert(fgetc(f)==EOF&&fclose(f)==0&&!memcmp(mapped,linked,len));puts("PASS entire_loaded_linked_text_pre_post");return 0;
}
