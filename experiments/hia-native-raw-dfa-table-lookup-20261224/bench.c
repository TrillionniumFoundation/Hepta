#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <assert.h>
#include <dlfcn.h>
#include <time.h>
#include <inttypes.h>
typedef uint64_t(*func)(uint64_t,uint64_t);
static volatile uint64_t sink;
static uint64_t ns(void){struct timespec t;assert(clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t)==0);return (uint64_t)t.tv_sec*1000000000ull+t.tv_nsec;}
static func load(const char *p){void *h=dlopen(p,RTLD_NOW|RTLD_LOCAL);assert(h);func f=(func)dlsym(h,"transition");assert(f);return f;}
int main(int argc,char **argv){assert(argc==4);func fs[2]={load(argv[1]),load(argv[2])};
 FILE *f=fopen(argv[3],"rb");assert(f);uint64_t (*rows)[3]=malloc(20000*sizeof(*rows));assert(rows&&fread(rows,sizeof(*rows),20000,f)==20000&&fgetc(f)==EOF);fclose(f);
 for(unsigned round=0;round<10;round++)for(unsigned j=0;j<2;j++){unsigned k=(round+j)%2;uint64_t t=ns(),sum=0;
  for(unsigned repeat=0;repeat<64;repeat++)for(unsigned i=0;i<20000;i++){uint64_t *v=rows[i];uint64_t x=fs[k](v[0],v[1]);assert(x==v[2]);sum+=(x+1)*(i+1);}
  uint64_t elapsed=ns()-t;sink=sum;printf("%u %u %"PRIu64" %u %"PRIu64"\n",round,k,elapsed,1280000,sum);}
 return 0;
}
