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
 assert(argc==19);void*h[16];for(int i=0;i<16;i++){h[i]=dlopen(argv[i+1],RTLD_LOCAL|RTLD_NOW);assert(h[i]);}
 FILE*fp=fopen(argv[17],"rb");assert(fp);int round=atoi(argv[18]);uint8_t magic[8];uint64_t rows;rd(fp,magic,8);rd(fp,&rows,8);assert(!memcmp(magic,"HIAMCTX1",8)&&rows==48);
 puts("round,case,pair,arm,reps,ns,sum");
 for(uint64_t j=0;j<rows;j++){char name[16];uint64_t m[6],vals[64][3];uint8_t code[4][32];rd(fp,name,16);rd(fp,m,sizeof(m));assert(m[0]<4&&m[5]==64);for(int i=0;i<4;i++){assert(m[1+i]<=32);rd(fp,code[i],m[1+i]);}rd(fp,vals,sizeof(vals));
 fn f[4];for(int i=0;i<4;i++){f[i]=(fn)dlsym(h[i*4+m[0]],name);assert(f[i]&&!memcmp((void*)f[i],code[i],m[1+i]));}
 uint64_t sum=0;for(int i=0;i<64;i++){for(int a=0;a<4;a++)assert(f[a](vals[i][0],vals[i][1])==vals[i][2]);sum+=vals[i][2];}
 uint64_t reps=64*1000;
 for(int pair=0;pair<7;pair++)for(int i=0;i<4;i++){int arm=((pair%2?3-i:i)+pair+round+(int)j)%4;uint64_t total=0,t=ns();for(uint64_t z=0;z<reps;z++){uint64_t k=z&63;total+=f[arm](vals[k][0],vals[k][1]);}uint64_t elapsed=ns()-t;assert(total==sum*1000);printf("%d,%s,%d,%d,%llu,%llu,%016llx\n",round,name,pair,arm,(unsigned long long)reps,(unsigned long long)elapsed,(unsigned long long)total);}
 for(int i=0;i<4;i++)assert(!memcmp((void*)f[i],code[i],m[1+i]));
 }
 assert(fgetc(fp)==EOF&&fclose(fp)==0);return 0;
}
