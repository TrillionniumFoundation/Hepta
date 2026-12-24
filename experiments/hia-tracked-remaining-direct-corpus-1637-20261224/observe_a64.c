#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/prctl.h>
#include <assert.h>
#ifndef HIA_SYMBOL
#error HIA_SYMBOL
#endif
#define HIA_STR_(x) #x
#define HIA_STR(x) HIA_STR_(x)
#define FNAME observed_native_export
#ifndef ARITY
#error ARITY
#endif
#if ARITY == 0
extern uint64_t FNAME(void) __asm__(HIA_STR(HIA_SYMBOL));
#elif ARITY == 1
extern uint64_t FNAME(uint64_t) __asm__(HIA_STR(HIA_SYMBOL));
#elif ARITY == 2
extern uint64_t FNAME(uint64_t,uint64_t) __asm__(HIA_STR(HIA_SYMBOL));
#elif ARITY == 3
extern uint64_t FNAME(uint64_t,uint64_t,uint64_t) __asm__(HIA_STR(HIA_SYMBOL));
#else
#error arity
#endif
static void cap(int which,rlim_t limit){struct rlimit x={limit,limit},now;assert(setrlimit(which,&x)==0&&getrlimit(which,&now)==0&&now.rlim_cur==limit&&now.rlim_max==limit);}
static void rd(FILE*f,void*buf,size_t n){assert(fread(buf,1,n,f)==n);}
static void compare_text(const char*path,size_t off,size_t len,const uint8_t*mapped){
 static uint8_t b[65536];assert(len<=sizeof(b));FILE*f=fopen(path,"rb");assert(f&&fseek(f,(long)off,SEEK_SET)==0);rd(f,b,len);assert(fclose(f)==0&&!memcmp(mapped,b,len));}
int main(int argc,char**argv){
 assert(argc==6);cap(RLIMIT_CPU,10);cap(RLIMIT_AS,256UL<<20);cap(RLIMIT_STACK,8UL<<20);cap(RLIMIT_FSIZE,16UL<<20);cap(RLIMIT_NOFILE,32);cap(RLIMIT_CORE,0);
 assert(prctl(PR_SET_DUMPABLE,0)==0&&prctl(PR_GET_DUMPABLE)==0);
 puts("READY exact guest caps");fflush(stdout);assert(getchar()=='Y');
 size_t off=strtoull(argv[2],NULL,10),len=strtoull(argv[3],NULL,10),anchor=strtoull(argv[4],NULL,10),expect=strtoull(argv[5],NULL,10);
 assert(len&&len<=65536&&anchor<len&&off<(1UL<<24));const uint8_t*mapped=(const uint8_t*)((uintptr_t)FNAME-anchor);compare_text(argv[0],off,len,mapped);
 FILE*f=fopen(argv[1],"rb");assert(f);uint8_t magic[8];uint64_t rows,arity;rd(f,magic,8);rd(f,&rows,8);rd(f,&arity,8);assert(!memcmp(magic,"HIAORIG1",8)&&rows==expect&&arity==ARITY);
 uint64_t raw_hash=14695981039346656037ULL;
 for(uint64_t i=0;i<rows;i++){
 uint64_t want,got;
#if ARITY == 0
 rd(f,&want,8);got=FNAME();
#elif ARITY == 1
 uint64_t x;rd(f,&x,8);rd(f,&want,8);got=FNAME(x);
#elif ARITY == 2
 uint64_t x,y;rd(f,&x,8);rd(f,&y,8);rd(f,&want,8);got=FNAME(x,y);
#else
 uint64_t x,y,z;rd(f,&x,8);rd(f,&y,8);rd(f,&z,8);rd(f,&want,8);got=FNAME(x,y,z);
#endif
 assert((got&RESULT_MASK)==want);raw_hash=(raw_hash^got)*1099511628211ULL;}
 assert(fgetc(f)==EOF&&fclose(f)==0);compare_text(argv[0],off,len,mapped);
 printf("PASS rows=%llu native_calls=%llu full_loaded_text_equal=1 raw_fnv=%016llx\n",(unsigned long long)rows,(unsigned long long)rows,(unsigned long long)raw_hash);return 0;
}
