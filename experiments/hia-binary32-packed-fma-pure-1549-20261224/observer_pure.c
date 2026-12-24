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
extern uint64_t packed_binary32_fma(uint64_t,uint64_t,uint64_t);
#else
#include <dlfcn.h>
#include <xmmintrin.h>
#endif
typedef uint64_t(*fn)(uint64_t,uint64_t,uint64_t);
static void cap(int k,rlim_t n){struct rlimit r={n,n},s;assert(!setrlimit(k,&r)&&!getrlimit(k,&s)&&s.rlim_cur==n&&s.rlim_max==n);}
static void readn(FILE*f,void*b,size_t n){assert(fread(b,1,n,f)==n);}
static uint64_t u64(FILE*f){uint64_t v;readn(f,&v,8);return v;}
static uint64_t env0(void){
#if defined(__aarch64__)
 uint64_t v;__asm__ volatile("mrs %0,fpcr":"=r"(v));return v;
#else
 return _mm_getcsr();
#endif
}
static uint64_t env1(void){
#if defined(__aarch64__)
 uint64_t v;__asm__ volatile("mrs %0,fpsr":"=r"(v));return v;
#else
 return 0;
#endif
}
int main(int argc,char**argv){
 cap(RLIMIT_CPU,30);cap(RLIMIT_AS,256UL<<20);cap(RLIMIT_STACK,8UL<<20);cap(RLIMIT_FSIZE,16UL<<20);cap(RLIMIT_NOFILE,32);cap(RLIMIT_CORE,0);const char*image,*fixture;size_t off,len,anchor;fn call;
#if defined(__aarch64__)
 assert(argc==5);assert(prctl(PR_SET_DUMPABLE,0)==0);puts("READY exact guest caps");fflush(stdout);assert(getchar()=='Y');image=argv[0];fixture=argv[1];off=strtoull(argv[2],NULL,10);len=strtoull(argv[3],NULL,10);anchor=strtoull(argv[4],NULL,10);call=packed_binary32_fma;
#else
 assert(argc==6);image=argv[1];fixture=argv[2];off=strtoull(argv[3],NULL,10);len=strtoull(argv[4],NULL,10);anchor=strtoull(argv[5],NULL,10);void*h=dlopen(image,RTLD_NOW|RTLD_LOCAL);assert(h);call=(fn)dlsym(h,"packed_binary32_fma");assert(call);
#endif
 static uint8_t linked[65536];assert(len>0&&len<=sizeof(linked)&&anchor<len);FILE*f=fopen(image,"rb");assert(f&&fseek(f,(long)off,SEEK_SET)==0);readn(f,linked,len);assert(!fclose(f));const uint8_t*map=(const uint8_t*)((uintptr_t)call-anchor);assert(!memcmp(map,linked,len));f=fopen(fixture,"rb");assert(f);char magic[8];readn(f,magic,8);assert(!memcmp(magic,"HIA32FMA",8));uint64_t n=u64(f),digest=UINT64_C(14695981039346656037);uint64_t cr=env0(),sr=env1();
 for(uint64_t i=0;i<n;i++){uint64_t row[4];readn(f,row,sizeof row);uint64_t v=call(row[0],row[1],row[2]);if(v!=row[3]){fprintf(stderr,"row %" PRIu64 " actual %016" PRIx64 " expected %016" PRIx64 "\n",i,v,row[3]);return 3;}assert(env0()==cr&&env1()==sr);for(int j=0;j<4;j++)digest=(digest^row[j])*UINT64_C(1099511628211);}
 assert(fgetc(f)==EOF&&!fclose(f)&&!memcmp(map,linked,len));printf("PASS rows %" PRIu64 " FNV %016" PRIx64 " original_env %016" PRIx64 " %016" PRIx64 "\n",n,digest,cr,sr);return 0;
}
