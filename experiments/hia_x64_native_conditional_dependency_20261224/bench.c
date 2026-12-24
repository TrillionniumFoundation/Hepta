#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
#include <dlfcn.h>
#include <time.h>
typedef uint64_t (*fn)(uint64_t,uint64_t,uint64_t,uint64_t);
static uint64_t ns(void){struct timespec t;assert(clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t)==0);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static void rd(FILE*f,void*b,size_t n){assert(fread(b,1,n,f)==n);}
int main(int argc,char**argv){
 assert(argc==13);void*h[10];for(int i=0;i<10;i++){h[i]=dlopen(argv[i+1],RTLD_LOCAL|RTLD_NOW);assert(h[i]);}
 FILE*fp=fopen(argv[11],"rb");assert(fp);int round=atoi(argv[12]);uint8_t magic[8];uint64_t rows;rd(fp,magic,8);rd(fp,&rows,8);assert(!memcmp(magic,"HIADAGB1",8)&&rows==48);
 puts("round,case,ops,pair,arm,reps,ns,sum");
 for(uint64_t j=0;j<rows;j++){char name[16];uint64_t m[5],vals[64][5];uint8_t oldcode[64],newcode[64];rd(fp,name,16);rd(fp,m,sizeof(m));assert(m[0]<4&&m[1]<=64&&m[2]<=64&&m[3]==64&&m[4]>=1&&m[4]<=4);rd(fp,oldcode,m[1]);rd(fp,newcode,m[2]);rd(fp,vals,sizeof(vals));
 fn f[4]={(fn)dlsym(h[m[0]],name),(fn)dlsym(h[4+m[0]],name),(fn)dlsym(h[8],name),(fn)dlsym(h[9],name)};for(int a=0;a<4;a++)assert(f[a]);assert(!memcmp((void*)f[0],oldcode,m[1])&&!memcmp((void*)f[1],newcode,m[2]));
 uint64_t sum=0;for(int i=0;i<64;i++){for(int a=0;a<4;a++)assert(f[a](vals[i][0],vals[i][1],vals[i][2],vals[i][3])==vals[i][4]);sum+=vals[i][4];}
 uint64_t reps=64*1000;
 for(int pair=0;pair<7;pair++)for(int i=0;i<4;i++){int arm=((pair%2?3-i:i)+pair+round+(int)j)%4;uint64_t total=0,t=ns();for(uint64_t z=0;z<reps;z++){uint64_t k=z&63;total+=f[arm](vals[k][0],vals[k][1],vals[k][2],vals[k][3]);}uint64_t elapsed=ns()-t;assert(total==sum*1000);printf("%d,%s,%llu,%d,%d,%llu,%llu,%016llx\n",round,name,(unsigned long long)m[4],pair,arm,(unsigned long long)reps,(unsigned long long)elapsed,(unsigned long long)total);}
 assert(!memcmp((void*)f[0],oldcode,m[1])&&!memcmp((void*)f[1],newcode,m[2]));
 }
 assert(fgetc(fp)==EOF&&fclose(fp)==0);return 0;
}
