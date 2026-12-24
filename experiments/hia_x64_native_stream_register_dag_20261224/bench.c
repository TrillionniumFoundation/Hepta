#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
#include <dlfcn.h>
#include <time.h>
typedef uint64_t (*fn)(uint64_t,uint64_t);
static uint64_t ns(void){struct timespec t;assert(clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t)==0);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static void rd(FILE*f,void*b,size_t n){assert(fread(b,1,n,f)==n);}
int main(int argc,char**argv){
 assert(argc==7);void*cpp=dlopen(argv[3],RTLD_LOCAL|RTLD_NOW),*rust=dlopen(argv[4],RTLD_LOCAL|RTLD_NOW);assert(cpp&&rust);
 FILE*fp=fopen(argv[5],"rb");assert(fp);int round=atoi(argv[6]);uint8_t magic[8];uint64_t rows;rd(fp,magic,8);rd(fp,&rows,8);assert(!memcmp(magic,"HIAREGB1",8)&&rows==48);
 puts("round,case,ops,pair,arm,reps,ns,sum");
 for(uint64_t j=0;j<rows;j++){char name[16];uint64_t m[5],vals[64][3];uint8_t oldcode[1024],newcode[1024];rd(fp,name,16);rd(fp,m,sizeof(m));assert(m[0]<2228&&m[1]<=1024&&m[2]<=1024&&m[3]==64&&m[4]>=1&&m[4]<=32);rd(fp,oldcode,m[1]);rd(fp,newcode,m[2]);rd(fp,vals,sizeof(vals));
 char path[4096],pn[24];assert(snprintf(path,sizeof(path),"%s/module_%llu.so",argv[1],(unsigned long long)m[0])>0);void*h=dlopen(path,RTLD_LOCAL|RTLD_NOW);assert(h);assert(!memcmp(name,"dag_",4));unsigned long n=strtoul(name+4,NULL,10);assert(snprintf(path,sizeof(path),"%s/module_%lu.so",argv[2],n/96*96)>0);void*k=dlopen(path,RTLD_LOCAL|RTLD_NOW);assert(k);snprintf(pn,sizeof(pn),"%s_p",name);fn f[4]={(fn)dlsym(h,pn),(fn)dlsym(k,name),(fn)dlsym(cpp,name),(fn)dlsym(rust,name)};for(int a=0;a<4;a++)assert(f[a]);assert(!memcmp((void*)f[0],oldcode,m[1])&&!memcmp((void*)f[1],newcode,m[2]));
 uint64_t sum=0;for(int i=0;i<64;i++){for(int a=0;a<4;a++)assert(f[a](vals[i][0],vals[i][1])==vals[i][2]);sum+=vals[i][2];}
 uint64_t reps=64*1000;
 for(int pair=0;pair<7;pair++)for(int i=0;i<4;i++){int arm=((pair%2?3-i:i)+pair+round+(int)j)%4;uint64_t total=0,t=ns();for(uint64_t z=0;z<reps;z++){uint64_t k=z&63;total+=f[arm](vals[k][0],vals[k][1]);}uint64_t elapsed=ns()-t;assert(total==sum*1000);printf("%d,%s,%llu,%d,%d,%llu,%llu,%016llx\n",round,name,(unsigned long long)m[4],pair,arm,(unsigned long long)reps,(unsigned long long)elapsed,(unsigned long long)total);}
 assert(!memcmp((void*)f[0],oldcode,m[1])&&!memcmp((void*)f[1],newcode,m[2]));dlclose(h);dlclose(k);
 }
 assert(fgetc(fp)==EOF&&fclose(fp)==0);return 0;
}
