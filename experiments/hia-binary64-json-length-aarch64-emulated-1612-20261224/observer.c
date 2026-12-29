// Bounded ordinary scalar AArch64 Linux guest observer. HIA object is linked,
// not compiled by GCC. No installation or owner/service entry.
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/prctl.h>
#include <assert.h>
extern uint64_t decimal_sig(uint64_t);
extern int64_t decimal_exp(uint64_t);
extern uint64_t decimal_last(uint64_t);
extern uint8_t decimal_has_last(uint64_t);
extern uint32_t json_finite_length(uint64_t);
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
 const uint8_t *mapped=(const uint8_t *)((uintptr_t)decimal_sig-symbol_offset);
 assert(!memcmp(mapped,linked_text,text_len));
 FILE *f=fopen(argv[1],"rb");assert(f);
 uint64_t rows;uint8_t magic[8];exact_read(f,magic,8);assert(!memcmp(magic,"HIA64DTO",8));exact_read(f,&rows,8);assert(rows==69364);
 uint64_t refused=0;
 for(uint64_t j=0;j<rows;j++){
  uint64_t bits,wsig,wlast;int64_t wexp;uint8_t whas;uint32_t wlen;
  exact_read(f,&bits,8);exact_read(f,&wsig,8);exact_read(f,&wexp,8);exact_read(f,&wlast,8);exact_read(f,&whas,1);exact_read(f,&wlen,4);
  uint64_t sig=decimal_sig(bits);int64_t exp=decimal_exp(bits);uint64_t last=decimal_last(bits);
  uint8_t has=decimal_has_last(bits);uint32_t len=json_finite_length(bits);
  if(sig!=wsig||exp!=wexp||last!=wlast||has!=whas||len!=wlen){
    fprintf(stderr,"mismatch row=%llu bits=%llx\n",(unsigned long long)j,(unsigned long long)bits);return 2;
  }
  refused+=(len==UINT32_MAX);
 }
 assert(fgetc(f)==EOF&&fclose(f)==0);assert(!memcmp(mapped,linked_text,text_len));
 printf("PASS rows=%llu native_calls=%llu refusals=%llu full_loaded_text_equal=1\n",(unsigned long long)rows,(unsigned long long)(rows*5),(unsigned long long)refused);
 return 0;
}
