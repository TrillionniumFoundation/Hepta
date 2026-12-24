#define _POSIX_C_SOURCE 200809L
#include <assert.h>
#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
typedef uint64_t u;
typedef u (*f0)(void);
typedef u (*f4)(u,u,u,u);
typedef u (*f5)(u,u,u,u,u);
typedef u (*f6)(u,u,u,u,u,u);
static f5 back,step;static f6 emit;static f4 frontier,finish;static f0 init;
static u now(void){struct timespec t;assert(!clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t));return (u)t.tv_sec*1000000000+t.tv_nsec;}
static void readn(FILE*f,void*p,size_t n){assert(fread(p,1,n,f)==n);}
static u compile_stack(u n,u ret,u*rows,uint8_t*out,u*calls){
 u live=1ULL<<ret,count=0,q=0;
 for(u i=n;i;i--){live=back(n,ret,i,rows[i-1],live);assert(live!=UINT64_MAX);count++;}
 for(u i=0;i<=n+1;i++){u row=(i==0||i==n+1)?0:rows[i-1];u len=emit(n,ret,i,row,live,0);assert(len<=28);count++;for(u j=1;j<=len;j++){u b=emit(n,ret,i,row,live,j);assert(b<=255&&q<1024);out[q++]=b;count++;}}
 *calls=count;return q;
}
static u compile_reg(u n,u ret,u*rows,uint8_t*out,u*calls){
 u after[33]={0},need=1ULL<<ret,count=0,q=0;
 for(u slot=n;slot;slot--){after[slot]=need;need=frontier(n,slot,rows[slot-1],need);assert(need!=UINT64_MAX);count++;}
 u m=init();count++;
 for(u i=1;i<=n;i++){u ctrl=n|(i<<6),row=rows[i-1],len=step(ctrl,row,m,after[i],0),next=step(ctrl,row,m,after[i],256);assert(len<=7&&next!=UINT64_MAX);count+=2;for(u j=1;j<=len;j++){u b=step(ctrl,row,m,after[i],j);assert(b<=255&&q<1024);out[q++]=b;count++;}m=next;}
 u len=finish(n,ret,m,0);assert(len==1||len==4);count++;for(u j=1;j<=len;j++){u b=finish(n,ret,m,j);assert(b<=255&&q<1024);out[q++]=b;count++;}
 *calls=count;return q;
}
int main(int argc,char**argv){
 assert(argc==5);void*s=dlopen(argv[1],RTLD_LOCAL|RTLD_NOW),*r=dlopen(argv[2],RTLD_LOCAL|RTLD_NOW);assert(s&&r);
 back=(f5)dlsym(s,"back_step");emit=(f6)dlsym(s,"emit_part");frontier=(f4)dlsym(r,"frontier");init=(f0)dlsym(r,"initial");step=(f5)dlsym(r,"step");finish=(f4)dlsym(r,"finish");assert(back&&emit&&frontier&&init&&step&&finish);
 FILE*f=fopen(argv[3],"rb");assert(f);uint8_t magic[8],buf[1024],gold[2][1024];u ncase;readn(f,magic,8);readn(f,&ncase,8);assert(!memcmp(magic,"HIACPLT1",8)&&ncase==48);int phase=atoi(argv[4]);puts("phase,case,ops,repeat,arm,reps,native_queries_each,cpu_ns,checksum");
 for(u z=0;z<ncase;z++){
  char name[16];u meta[4],rows[32],queries[2];readn(f,name,16);readn(f,meta,sizeof(meta));assert(meta[0]>=1&&meta[0]<=32&&meta[1]<=meta[0]+1&&meta[2]<=1024&&meta[3]<=1024);readn(f,rows,8*meta[0]);readn(f,gold[0],meta[2]);readn(f,gold[1],meta[3]);
  assert(compile_stack(meta[0],meta[1],rows,buf,&queries[0])==meta[2]&&!memcmp(buf,gold[0],meta[2]));assert(compile_reg(meta[0],meta[1],rows,buf,&queries[1])==meta[3]&&!memcmp(buf,gold[1],meta[3]));
  for(int pair=0;pair<7;pair++)for(int k=0;k<2;k++){
   int arm=(pair+phase+(int)z+k)&1;u acc=0,calls=0,reps=64,t=now();
   for(u j=0;j<reps;j++){u c=0,len=arm?compile_reg(meta[0],meta[1],rows,buf,&c):compile_stack(meta[0],meta[1],rows,buf,&c);assert(len==meta[arm+2]&&c==queries[arm]);calls+=c;acc+=buf[0]+buf[len-1]+len;}
   u elapsed=now()-t;assert(calls==queries[arm]*reps&&acc==(gold[arm][0]+gold[arm][meta[arm+2]-1]+meta[arm+2])*reps&&!memcmp(buf,gold[arm],meta[arm+2]));
   printf("%d,%s,%llu,%d,%d,%llu,%llu,%llu,%llu\n",phase,name,(unsigned long long)meta[0],pair,arm,(unsigned long long)reps,(unsigned long long)queries[arm],(unsigned long long)elapsed,(unsigned long long)acc);
  }
 }assert(fgetc(f)==EOF&&!fclose(f));return 0;
}
