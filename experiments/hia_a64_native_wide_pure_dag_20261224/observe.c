#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/prctl.h>
#include <assert.h>
typedef uint64_t (*leaf_fn)(uint64_t,uint64_t);
extern uint64_t check_entry(uintptr_t,uint64_t,uint64_t,uint64_t,uint64_t*);
#ifdef PLAN_MODE
extern uint64_t plan_word(uint64_t,uint64_t,uint64_t);
static const uintptr_t funcs[]={(uintptr_t)plan_word};
#define MAGIC "HIAWPLN1"
#else
#include SUBJECT_HEADER
#define MAGIC "HIAWDAG1"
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
 assert(len&&len<=65536&&anchor<len&&off<(1UL<<24));const uint8_t*mapped=(const uint8_t*)((uintptr_t)funcs[0]-anchor);compare_text(argv[0],off,len,mapped);
 FILE*f=fopen(argv[1],"rb");assert(f);uint8_t magic[8];uint64_t rows,subjects;rd(f,magic,8);rd(f,&rows,8);rd(f,&subjects,8);assert(!memcmp(magic,MAGIC,8)&&rows==expect&&subjects==sizeof(funcs)/sizeof(funcs[0]));
 for(uint64_t i=0;i<rows;i++){uint64_t row[5],got=0;rd(f,row,sizeof(row));assert(row[0]<subjects);assert(check_entry((uintptr_t)funcs[row[0]],row[1],row[2],row[3],&got)==1&&got==row[4]);}
 assert(fgetc(f)==EOF&&fclose(f)==0);compare_text(argv[0],off,len,mapped);
 printf("PASS rows=%llu native_calls=%llu full_loaded_text_equal=1 ABI=1\n",(unsigned long long)rows,(unsigned long long)rows);return 0;
}
