#define main compile_bench_only
#include "bench_compile.c"
#undef main
typedef u (*leaf)(u,u);
typedef struct{char name[16];u n,ret,reps,len[2],start[2],rows[32],v[64][3];uint8_t gold[2][1024];void*h[2];leaf f[2];u sum;}task;
int main(int argc,char**argv){
 assert(argc==7);void*s=dlopen(argv[1],RTLD_LOCAL|RTLD_NOW),*r=dlopen(argv[2],RTLD_LOCAL|RTLD_NOW);assert(s&&r);
 back=(f5)dlsym(s,"back_step");emit=(f6)dlsym(s,"emit_part");frontier=(f4)dlsym(r,"frontier");init=(f0)dlsym(r,"initial");step=(f5)dlsym(r,"step");finish=(f4)dlsym(r,"finish");assert(back&&emit&&frontier&&init&&step&&finish);
 FILE*fp=fopen(argv[5],"rb");assert(fp);uint8_t magic[8],buf[1024];u groups;readn(fp,magic,8);readn(fp,&groups,8);assert(!memcmp(magic,"HIAMACR1",8)&&groups==6);int phase=atoi(argv[6]);puts("phase,group,pair,arm,mask,native_compile_queries,compile_cpu_ns,total_cpu_ns,invocations,budget_ns,checksum");
 for(u g=0;g<groups;g++){
  u header[6];readn(fp,header,sizeof(header));assert(header[0]==g);task t[8]={0};
  for(int i=0;i<8;i++){
   task*v=&t[i];u meta[7];readn(fp,v->name,16);readn(fp,meta,sizeof(meta));v->n=meta[0];v->ret=meta[1];v->reps=meta[2];v->len[0]=meta[3];v->len[1]=meta[4];v->start[0]=meta[5];v->start[1]=meta[6];
   assert(v->n>=1&&v->n<=32&&v->reps>=64&&v->reps%64==0&&v->len[0]<=1024&&v->len[1]<=1024);
   readn(fp,v->rows,v->n*8);readn(fp,v->gold[0],v->len[0]);readn(fp,v->gold[1],v->len[1]);readn(fp,v->v,sizeof(v->v));
   for(int a=0;a<2;a++){char fn[24],path[4096];snprintf(path,sizeof(path),"%s/module_%llu.so",argv[3+a],(unsigned long long)v->start[a]);v->h[a]=dlopen(path,RTLD_LOCAL|RTLD_NOW);assert(v->h[a]);snprintf(fn,sizeof(fn),"%s%s",v->name,a?"":"_p");v->f[a]=(leaf)dlsym(v->h[a],fn);assert(v->f[a]&&!memcmp((void*)v->f[a],v->gold[a],v->len[a]));}
   for(int j=0;j<64;j++){assert(v->f[0](v->v[j][0],v->v[j][1])==v->v[j][2]&&v->f[1](v->v[j][0],v->v[j][1])==v->v[j][2]);v->sum+=v->v[j][2];}
  }
  for(int pair=0;pair<7;pair++)for(int k=0;k<4;k++){
   int arm=((pair%2?3-k:k)+pair+phase+g)%4;u mask=header[arm+1],calls=0,compile=0,visits=0,checksum=0,begin=now();
   for(int i=0;i<8;i++){
    task*v=&t[i];int a=(mask>>i)&1;u c=0,start=now(),len=a?compile_reg(v->n,v->ret,v->rows,buf,&c):compile_stack(v->n,v->ret,v->rows,buf,&c);compile+=now()-start;calls+=c;assert(len==v->len[a]&&!memcmp(buf,v->gold[a],len));
    u acc=0;for(u j=0;j<v->reps;j++){u z=j&63;acc+=v->f[a](v->v[z][0],v->v[z][1]);}assert(acc==v->sum*(v->reps/64));checksum+=acc;visits+=v->reps;
   }
   u elapsed=now()-begin;
   printf("%d,%llu,%d,%d,%llu,%llu,%llu,%llu,%llu,%llu,%016llx\n",phase,(unsigned long long)g,pair,arm,(unsigned long long)mask,(unsigned long long)calls,(unsigned long long)compile,(unsigned long long)elapsed,(unsigned long long)visits,(unsigned long long)header[5],(unsigned long long)checksum);
  }
  for(int i=0;i<8;i++)for(int a=0;a<2;a++){assert(!memcmp((void*)t[i].f[a],t[i].gold[a],t[i].len[a]));dlclose(t[i].h[a]);}
 }assert(fgetc(fp)==EOF&&!fclose(fp));return 0;
}
