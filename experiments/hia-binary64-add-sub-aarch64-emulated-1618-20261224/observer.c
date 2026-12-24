// Bounded pure binary64 bitpattern add/sub AArch64 guest observer.
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/prctl.h>
#include <assert.h>
extern uint64_t binary64_add_bits(uint64_t,uint64_t);
extern uint64_t binary64_sub_bits(uint64_t,uint64_t);
static void exact_read(FILE *f,void *buf,size_t n){assert(fread(buf,1,n,f)==n);}
static void check_limit(int which,rlim_t expected){
 struct rlimit x={expected,expected},now;
 assert(setrlimit(which,&x)==0&&getrlimit(which,&now)==0&&now.rlim_cur==expected&&now.rlim_max==expected);
}
int main(int argc,char **argv){
 assert(argc==5);
 check_limit(RLIMIT_CPU,30);check_limit(RLIMIT_AS,256UL<<20);check_limit(RLIMIT_STACK,8UL<<20);
 check_limit(RLIMIT_FSIZE,16UL<<20);check_limit(RLIMIT_NOFILE,32);check_limit(RLIMIT_CORE,0);
 assert(prctl(PR_SET_DUMPABLE,0)==0&&prctl(PR_GET_DUMPABLE)==0);
 puts("READY exact guest caps");fflush(stdout);assert(getchar()=='Y');
 size_t file_offset=(size_t)strtoull(argv[2],NULL,10),text_len=(size_t)strtoull(argv[3],NULL,10),symbol_offset=(size_t)strtoull(argv[4],NULL,10);
 assert(text_len>0&&text_len<=65536&&symbol_offset<text_len&&file_offset<(1UL<<24));
 static uint8_t linked_text[65536];FILE *self=fopen(argv[0],"rb");assert(self&&fseek(self,(long)file_offset,SEEK_SET)==0);exact_read(self,linked_text,text_len);assert(fclose(self)==0);
 const uint8_t *mapped=(const uint8_t *)((uintptr_t)binary64_add_bits-symbol_offset);
 assert(!memcmp(mapped,linked_text,text_len));
 FILE *f=fopen(argv[1],"rb");assert(f);uint64_t rows;uint8_t magic[8];exact_read(f,magic,8);assert(!memcmp(magic,"HIA64ADD",8));exact_read(f,&rows,8);assert(rows==285036);
 for(uint64_t j=0;j<rows;j++){
  uint64_t a,b,wadd,wsub;exact_read(f,&a,8);exact_read(f,&b,8);exact_read(f,&wadd,8);exact_read(f,&wsub,8);
  uint64_t add=binary64_add_bits(a,b);uint64_t sub=binary64_sub_bits(a,b);
  if(add!=wadd||sub!=wsub){fprintf(stderr,"mismatch row=%llu input=%llx,%llx\n",(unsigned long long)j,(unsigned long long)a,(unsigned long long)b);return 2;}
 }
 assert(fgetc(f)==EOF&&fclose(f)==0);assert(!memcmp(mapped,linked_text,text_len));
 printf("PASS rows=%llu native_calls=%llu full_loaded_text_equal=1\n",(unsigned long long)rows,(unsigned long long)(rows*2));
 return 0;
}
