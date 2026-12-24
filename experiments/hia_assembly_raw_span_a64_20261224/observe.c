/* Explicit capped guest for exact pure raw UTF-8 coordinate/range core. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/prctl.h>
#include <assert.h>
#include <unistd.h>
#ifdef NDEBUG
#error qualification requires active assertions
#endif
extern uint64_t raw_start(void),raw_step(uint64_t,uint64_t,uint64_t),raw_query(uint64_t),raw_finish(uint64_t,uint64_t);
extern uint64_t span_field(uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t),declared_line_matches(uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
extern uint64_t check_entry(uintptr_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t*);
static const uintptr_t funcs[]={(uintptr_t)raw_start,(uintptr_t)raw_step,(uintptr_t)raw_query,(uintptr_t)raw_finish,(uintptr_t)span_field,(uintptr_t)declared_line_matches};
static uint64_t calls;
static uint64_t fn(unsigned f,uint64_t a,uint64_t b,uint64_t c,uint64_t d,uint64_t e,uint64_t g){
 uint64_t got=0;assert(f<6&&check_entry(funcs[f],a,b,c,d,e,g,&got)==1);calls++;return got;
}
static void cap(int which,rlim_t limit){struct rlimit x={limit,limit},now;assert(setrlimit(which,&x)==0&&getrlimit(which,&now)==0&&now.rlim_cur==limit&&now.rlim_max==limit);}
static void rd(FILE*f,void*buf,size_t n){assert(fread(buf,1,n,f)==n);}
static void compare_text(const char*path,size_t off,size_t len,const uint8_t*mapped){
 static uint8_t b[65536];assert(len<=sizeof(b));FILE*f=fopen(path,"rb");assert(f&&fseek(f,(long)off,SEEK_SET)==0);rd(f,b,len);assert(fclose(f)==0&&!memcmp(mapped,b,len));
}
int main(int argc,char**argv){
 assert(argc==6);cap(RLIMIT_CPU,10);cap(RLIMIT_AS,256UL<<20);cap(RLIMIT_STACK,8UL<<20);cap(RLIMIT_FSIZE,16UL<<20);cap(RLIMIT_NOFILE,32);cap(RLIMIT_CORE,0);
 assert(prctl(PR_SET_DUMPABLE,0)==0&&prctl(PR_GET_DUMPABLE)==0);
 alarm(20);puts("READY exact guest caps");fflush(stdout);assert(getchar()=='Y');
 size_t off=strtoull(argv[2],NULL,10),len=strtoull(argv[3],NULL,10),anchor=strtoull(argv[4],NULL,10),expect=strtoull(argv[5],NULL,10);
 assert(len&&len<=65536&&anchor<len&&off<(1UL<<24));const uint8_t*mapped=(const uint8_t*)((uintptr_t)funcs[0]-anchor);compare_text(argv[0],off,len,mapped);
 FILE*f=fopen(argv[1],"rb");assert(f);uint8_t magic[8];uint64_t rows,controls;rd(f,magic,8);rd(f,&rows,8);rd(f,&controls,8);
 assert(!memcmp(magic,"HIARAW01",8)&&rows==expect&&controls<=64);
 uint64_t accepted=0,queries=0,range_rows=0,range_accepted=0,geometry_accepted=0;
 static uint8_t src[1048577],seen[1048578];
 static uint64_t pos[1048578];
 for(uint64_t r=0;r<rows;r++){
  uint64_t h[4];rd(f,h,32);uint64_t n=h[0],ok=h[1],nq=h[2],nr=h[3];assert(n<=sizeof(src)&&ok<=1&&nq<=n+1&&(!nq||ok)&&(!nr||ok)&&nr<=20000);
  rd(f,src,n);memset(seen,0,n+1);uint64_t q[2]={UINT64_MAX,0};if(nq)rd(f,q,16);
  uint64_t state=fn(0,0,0,0,0,0,0);assert(state==1);
  for(uint64_t i=0;i<=n;i++){
   if(i==q[0]){
    assert(state);uint64_t actual=fn(2,state,0,0,0,0,0);assert(actual==q[1]);
    pos[i]=actual;seen[i]=1;queries++;nq--;
    if(nq){rd(f,q,16);assert(q[0]>i&&q[0]<=n);}else q[0]=UINT64_MAX;
   }
   if(i==n||!state)break;
   state=fn(1,state,src[i],i,0,0,0);
  }
  assert(nq==0);uint64_t status=state?fn(3,state,n,0,0,0,0):0;assert((status!=0)==ok);accepted+=ok;
  for(uint64_t j=0;j<nr;j++){
   uint64_t span[8];rd(f,span,64);uint64_t start=span[0],end=span[1],declared=span[2],valid=span[3];
   assert(valid<=1);assert(start>n||seen[start]);assert(end>n||seen[end]);
   uint64_t first=start<=n?pos[start]:0,last=end<=n?pos[end]:0;
   assert(fn(5,n,start,end,first,last,declared)==valid);range_accepted+=valid;
   for(uint64_t k=1;k<=4;k++)assert(fn(4,n,start,end,first,last,k)==span[3+k]);
   range_rows++;geometry_accepted+=(span[4]!=0);
  }
 }
 for(uint64_t i=0;i<controls;i++){uint64_t row[8];rd(f,row,64);assert(fn(row[0],row[1],row[2],row[3],row[4],row[5],row[6])==row[7]);}
 assert(fgetc(f)==EOF&&fclose(f)==0);compare_text(argv[0],off,len,mapped);
 alarm(0);printf("PASS streams=%llu accepted=%llu queries=%llu ranges=%llu range_accepted=%llu geometry_accepted=%llu native_calls=%llu controls=%llu full_loaded_text_equal=1 ABI=1\n",(unsigned long long)rows,(unsigned long long)accepted,(unsigned long long)queries,(unsigned long long)range_rows,(unsigned long long)range_accepted,(unsigned long long)geometry_accepted,(unsigned long long)calls,(unsigned long long)controls);return 0;
}
