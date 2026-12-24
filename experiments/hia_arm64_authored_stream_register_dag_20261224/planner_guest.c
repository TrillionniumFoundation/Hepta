/* Independent caller only: all output words and register state come from
 * actual HIA native frontier/initial/step/finish target functions.
 * Original dual cap/handshake and complete mapped linked text checks. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/prctl.h>
#include <assert.h>
#include <unistd.h>
extern uint64_t frontier(uint64_t,uint64_t,uint64_t,uint64_t);
extern uint64_t initial(uint64_t);
extern uint64_t step(uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
extern uint64_t finish(uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
#define BAD UINT64_MAX
#define EMPTY ((UINT64_C(1)<<54)-1)
static void cap(int which,rlim_t limit){struct rlimit x={limit,limit},now;assert(setrlimit(which,&x)==0&&getrlimit(which,&now)==0&&now.rlim_cur==limit&&now.rlim_max==limit);}
static void rd(FILE*f,void*buf,size_t n){assert(fread(buf,1,n,f)==n);}
static void wr(const void*buf,size_t n){assert(fwrite(buf,1,n,stdout)==n);}
static void compare_text(const char*path,size_t off,size_t len,const uint8_t*mapped){
 static uint8_t b[65536];assert(len<=sizeof(b));FILE*f=fopen(path,"rb");assert(f&&fseek(f,(long)off,SEEK_SET)==0);rd(f,b,len);assert(fclose(f)==0&&!memcmp(mapped,b,len));}
static uint64_t one_map(unsigned begin){uint64_t m=0;for(unsigned i=0;i<9;i++)m|=(uint64_t)(begin+i)<<(6*i);return m;}
int main(int argc,char**argv){
 assert(argc==6);cap(RLIMIT_CPU,10);cap(RLIMIT_AS,256UL<<20);cap(RLIMIT_STACK,8UL<<20);cap(RLIMIT_FSIZE,16UL<<20);cap(RLIMIT_NOFILE,32);cap(RLIMIT_CORE,0);
 assert(prctl(PR_SET_DUMPABLE,0)==0&&prctl(PR_GET_DUMPABLE)==0);
 puts("ORIGINAL_RESOURCE_GATES_READY");fflush(stdout);assert(getchar()=='Y');alarm(20);
 size_t off=strtoull(argv[2],NULL,10),len=strtoull(argv[3],NULL,10),anchor=strtoull(argv[4],NULL,10),expect=strtoull(argv[5],NULL,10);
 assert(len&&len<=65536&&anchor<len&&off<(1UL<<24));const uint8_t*mapped=(const uint8_t*)((uintptr_t)frontier-anchor);compare_text(argv[0],off,len,mapped);
 FILE*f=fopen(argv[1],"rb");assert(f);uint8_t magic[8];uint64_t count,controls;rd(f,magic,8);rd(f,&count,8);rd(f,&controls,8);
 assert(!memcmp(magic,"HIAASIN1",8)&&count==expect&&count>0&&count<=96&&controls<=1);
 wr("HIAASO01",8);wr(&count,8);wr(&controls,8);
 for(uint64_t g=0;g<count;g++){
  uint64_t in[34];rd(f,in,sizeof(in));uint64_t n=in[0],ret=in[1];assert(n>=1&&n<=32&&ret<n+2);
  for(uint64_t k=n+2;k<34;k++)assert(in[k]==0);
  uint64_t after[32],before[32],state=UINT64_C(1)<<ret;
  for(uint64_t k=n;k>0;k--){after[k-1]=state;state=frontier(n,k,in[k+1],state);assert(state!=BAD);before[k-1]=state;}
  uint64_t lo=initial(0),hi=initial(1),head[]={n,ret,lo,hi};assert(lo!=BAD&&hi!=BAD);wr(head,sizeof(head));
  for(uint64_t k=0;k<n;k++){
   uint64_t ctl=n|((k+1)<<6),r=in[k+2],a=after[k];
   uint64_t word=step(ctl,r,lo,hi,a,0),nl=step(ctl,r,lo,hi,a,1),nh=step(ctl,r,lo,hi,a,2);
   uint64_t row[]={before[k],a,word,nl,nh,step(ctl,r&~UINT64_C(7),lo,hi,a,0),
    step(ctl,r|(UINT64_C(1)<<15),lo,hi,a,0),step(ctl,r,lo|(UINT64_C(1)<<54),hi,a,0),
    step(ctl,r,lo,hi|(UINT64_C(1)<<54),a,0),step(ctl,r,lo,hi,a|(UINT64_C(1)<<63),0),
    step(ctl,r,lo,hi,a,3)};
   wr(row,sizeof(row));assert(word!=BAD&&nl!=BAD&&nh!=BAD);lo=nl;hi=nh;
  }
  uint64_t tail[]={finish(n,ret,lo,hi,0),finish(n,ret,lo,hi,1),finish(n,ret,lo,hi,2),finish(n,ret,lo,hi,3)};wr(tail,sizeof(tail));
 }
 if(controls){
  uint64_t lo=initial(0),hi=initial(1),ctl=1|(UINT64_C(1)<<6),r=1|(UINT64_C(1)<<9),a=UINT64_C(1)<<2;
  uint64_t pl=one_map(0),ph=one_map(9),pa=((UINT64_C(1)<<18)-1)|(UINT64_C(1)<<19),pc=20|(UINT64_C(18)<<6);
  uint64_t raw[]={frontier(0,1,r,a),frontier(33,1,r,a),frontier(1,0,r,a),frontier(1,1,r|(UINT64_C(1)<<15),a),
   frontier(1,1,r,a|(UINT64_C(1)<<63)),initial(2),step(ctl|(UINT64_C(1)<<12),r,lo,hi,a,0),
   step(ctl,r,lo,hi&~UINT64_C(63),a,0),step(ctl,r,EMPTY,EMPTY,a,0),
   step(pc,r,pl,ph,pa,0),step(pc,r,pl,ph,pa,1),step(pc,r,pl,ph,pa,2),
   finish(0,0,lo,hi,0),finish(1,3,lo,hi,0),finish(1,2,lo,hi,0)};
  wr(raw,sizeof(raw));
 }
 assert(fgetc(f)==EOF&&fclose(f)==0);compare_text(argv[0],off,len,mapped);
 wr("TEXTOK01",8);assert(fflush(stdout)==0);return 0;
}
