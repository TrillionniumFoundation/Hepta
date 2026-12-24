#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <assert.h>
#include <dlfcn.h>
#include <time.h>
#include <inttypes.h>
typedef uint64_t(*func)(uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
static volatile uint64_t sink;
static uint64_t ns(void){struct timespec t;assert(clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t)==0);return (uint64_t)t.tv_sec*1000000000ull+t.tv_nsec;}
static func load(const char *p){void *h=dlopen(p,RTLD_NOW|RTLD_LOCAL);assert(h);func f=(func)dlsym(h,"choose_profile");assert(f);return f;}
int main(int argc,char **argv){assert(argc==6);func fs[4]={load(argv[1]),load(argv[2]),load(argv[3]),load(argv[4])};
 FILE *f=fopen(argv[5],"rb");assert(f);uint64_t (*rows)[6]=malloc(20000*sizeof(*rows));assert(rows&&fread(rows,sizeof(*rows),20000,f)==20000&&fgetc(f)==EOF);fclose(f);
 unsigned round=0;
 for(unsigned a=0;a<4;a++)for(unsigned b=0;b<4;b++)if(b!=a)for(unsigned c=0;c<4;c++)if(c!=a&&c!=b)for(unsigned d=0;d<4;d++)if(d!=a&&d!=b&&d!=c){
  unsigned order[4]={a,b,c,d};
  for(unsigned j=0;j<4;j++){unsigned k=order[j];uint64_t t=ns(),sum=0;
   for(unsigned repeat=0;repeat<32;repeat++)for(unsigned i=0;i<20000;i++){uint64_t *v=rows[i];uint64_t x=fs[k](v[0],v[1],v[2],v[3],v[4]);assert(x==v[5]);sum+=(x+1)*(i+1);}
   uint64_t elapsed=ns()-t;sink=sum;printf("%u %u %"PRIu64" %u %"PRIu64"\n",round,k,elapsed,640000,sum);}
  round++;
 }
 assert(round==24);return 0;
}
