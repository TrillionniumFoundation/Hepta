#define _GNU_SOURCE
#include <stdint.h>
#include <inttypes.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <dlfcn.h>
#include <sys/mman.h>
#include <assert.h>
typedef uint64_t (*fn)(uint64_t);
static volatile uint64_t keep;
static uint64_t ns(clockid_t clock){struct timespec t; assert(clock_gettime(clock,&t)==0);return (uint64_t)t.tv_sec*1000000000u+(uint64_t)t.tv_nsec;}
static uint64_t mix(uint64_t *s){uint64_t x=*s;x^=x<<13;x^=x>>7;x^=x<<17;return *s=x;}
static fn load(void **h,const char *path,const char *symbol){*h=dlopen(path,RTLD_NOW|RTLD_LOCAL);if(!*h){fprintf(stderr,"%s\n",dlerror());exit(1);}void *p=dlsym(*h,symbol);assert(p);fn f;memcpy(&f,&p,sizeof(f));return f;}
static uint64_t run(fn f,uint64_t *inputs,size_t n,size_t repeat){uint64_t sum=0;for(size_t j=0;j<repeat;j++)for(size_t i=0;i<n;i++)sum+=f(inputs[i]);keep=sum;return sum;}
static void *map_text(const char *path,size_t extent) {
 FILE *file=fopen(path,"rb");assert(file);unsigned char bytes[64];assert(extent<=sizeof(bytes));
 assert(fread(bytes,1,extent,file)==extent&&fgetc(file)==EOF);fclose(file);
 void *mem=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 assert(mem!=MAP_FAILED);memcpy(mem,bytes,extent);assert(mprotect(mem,4096,PROT_READ|PROT_EXEC)==0);return mem;
}
int main(int argc,char **argv){
 enum {N=262144,REPS=8,TRIALS=9};
 uint64_t *inputs=malloc(sizeof(uint64_t)*N);assert(inputs);
 uint64_t s=0x5a37c339740cf451ull;
 for(size_t i=0;i<N;i++)inputs[i]=mix(&s);
 uint64_t edges[]={0,1,9,10,11,19,20,21,UINT64_MAX,UINT64_MAX-1,UINT64_MAX-5,UINT64_MAX-6,1ull<<63,(1ull<<63)-1};
 memcpy(inputs,edges,sizeof(edges));
 void *h0,*hc,*hr;fn fs[4]={load(&h0,"./ordinary-direct.so","f0"),0,load(&hc,"./cpp_div10.so","cpp_div10"),load(&hr,"./rust_div10.so","rust_div10")};
 void *mem=map_text("explicit-plan.bin",21);memcpy(&fs[1],&mem,sizeof(fn));
 void *cm=NULL,*rm=NULL;
 if(argc==2 && strcmp(argv[1],"--isolated-text")==0){
   cm=map_text("cpp_div10.text.bin",21);rm=map_text("rust_div10.text.bin",24);
   memcpy(&fs[2],&cm,sizeof(fn));memcpy(&fs[3],&rm,sizeof(fn));
 }
 for(size_t a=0;a<4;a++)for(size_t i=0;i<N;i++)if(fs[a](inputs[i])!=inputs[i]/10u){fprintf(stderr,"mismatch arm%zu row%zu\n",a,i);return 3;}
 const char *names[]={"hia_ordinary_direct","hia_explicit_machine_plan","cpp_O3","rust_O3"};
 for(size_t a=0;a<4;a++)run(fs[a],inputs,N,2);
 puts("{\"validated_values_per_arm\":262144,\"calls_per_trial\":2097152,\"trials\":[");
 uint64_t expected=run(fs[2],inputs,N,REPS);
 int first=1;
 for(size_t trial=0;trial<TRIALS;trial++){
   for(size_t j=0;j<4;j++){
     size_t a=(trial%2==0?(trial+j)%4:(trial+4-j)%4);
     uint64_t startp=ns(CLOCK_PROCESS_CPUTIME_ID),startw=ns(CLOCK_MONOTONIC);
     uint64_t sum=run(fs[a],inputs,N,REPS);
     uint64_t w=ns(CLOCK_MONOTONIC)-startw,p=ns(CLOCK_PROCESS_CPUTIME_ID)-startp;
     assert(sum==expected);
     printf("%s{\"trial\":%zu,\"arm\":\"%s\",\"process_cpu_ns\":%"PRIu64",\"wall_ns\":%"PRIu64",\"checksum\":%"PRIu64"}",first?"":",",trial,names[a],p,w,sum);first=0;
   }
 }
 puts("]}");
 munmap(mem,4096);if(cm)munmap(cm,4096);if(rm)munmap(rm,4096);dlclose(h0);dlclose(hc);dlclose(hr);free(inputs);return 0;
}
