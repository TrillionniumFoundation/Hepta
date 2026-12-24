#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <dlfcn.h>
#include <inttypes.h>
#include <assert.h>
typedef uint64_t (*step_fn)(uint64_t,uint64_t);
typedef uint64_t (*finish_fn)(uint64_t);
typedef struct { step_fn step; finish_fn finish; } parser;
static volatile uint64_t sink;
static uint64_t ns(void){struct timespec t; assert(clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t)==0);return (uint64_t)t.tv_sec*1000000000ull+t.tv_nsec;}
static parser load(const char *path){void *h=dlopen(path,RTLD_NOW|RTLD_LOCAL);assert(h);parser p={ (step_fn)dlsym(h,"raw_step"),(finish_fn)dlsym(h,"raw_finish")};assert(p.step&&p.finish);return p;}
int main(int argc,char **argv){
 assert(argc==6);parser p[3]={load(argv[1]),load(argv[2]),load(argv[3])};FILE *f=fopen(argv[4],"rb");assert(f);uint32_t n=0;assert(fread(&n,4,1,f)==1&&n>0&&n<=256);
 unsigned char **rows=calloc(n,sizeof(*rows));uint32_t *lens=calloc(n,sizeof(*lens));uint64_t *want=calloc(n,sizeof(*want));assert(rows&&lens&&want);
 uint64_t bytes=0;for(uint32_t i=0;i<n;i++){assert(fread(&lens[i],4,1,f)==1&&lens[i]<=4096);rows[i]=malloc(lens[i]);assert(rows[i]&&fread(rows[i],1,lens[i],f)==lens[i]);assert(fread(&want[i],8,1,f)==1);bytes+=lens[i];}assert(fgetc(f)==EOF);fclose(f);
 uint64_t reps=strtoull(argv[5],NULL,10);assert(reps>0&&reps<=10000);
 static const unsigned perms[6][3]={{0,1,2},{0,2,1},{1,0,2},{1,2,0},{2,0,1},{2,1,0}};
 for(unsigned round=0;round<12;round++)for(unsigned slot=0;slot<3;slot++){unsigned k=perms[round%6][slot];uint64_t t=ns(),v=0;for(uint64_t r=0;r<reps;r++)for(uint32_t i=0;i<n;i++){uint64_t state=0;for(uint32_t b=0;b<lens[i];b++)state=p[k].step(state,rows[i][b]);uint64_t d=p[k].finish(state);assert(d==want[i]);v+=(d+1)*(i+1);}uint64_t elapsed=ns()-t;sink=v;printf("%u %u %"PRIu64" %"PRIu64" %"PRIu64"\n",round,k,elapsed,bytes*reps,v);}
 return 0;
}
