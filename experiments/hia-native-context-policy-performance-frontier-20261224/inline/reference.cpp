#include <cstdint>
extern "C" uint64_t choose_profile(uint64_t cap,uint64_t w,uint64_t p0,uint64_t p1,uint64_t p2){
 uint64_t p[3]={p0,p1,p2},tw=w&65535,sw=(w>>16)&65535,best=UINT64_MAX,index=3;
 for(uint64_t i=0;i<3;i++){uint64_t b=p[i]&0xffffffffULL,t=p[i]>>32,cost=t*tw+b*sw;if(b<=cap&&cost<best){best=cost;index=i;}}
 return index;
}
