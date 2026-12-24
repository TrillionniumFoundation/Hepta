#include <stdint.h>
#include <stddef.h>
#include <time.h>
typedef uint64_t (*leaf)(uint64_t,uint64_t);
static uint64_t now(void) {
  struct timespec t;
  if(clock_gettime(CLOCK_THREAD_CPUTIME_ID,&t)) return 0;
  return (uint64_t)t.tv_sec*1000000000u+(uint64_t)t.tv_nsec;
}
uint64_t measure_leaf(leaf f, uint64_t seed, uint64_t n, uint64_t *result) {
  uint64_t x=seed, y=seed^UINT64_C(0x9e3779b97f4a7c15);
  uint64_t start=now();
  for(uint64_t i=0;i<n;i++){y+=UINT64_C(0x9e3779b97f4a7c15);x=f(x,y);}
  uint64_t end=now();*result=x;return end-start;
}
uint64_t measure_portfolio(leaf *f,uint64_t seed,uint64_t n,uint64_t *result) {
  uint64_t x=seed,y=seed^UINT64_C(0xd1b54a32d192ed03);
  uint64_t start=now();
  for(uint64_t i=0;i<n;i++){
    y+=UINT64_C(0x9e3779b97f4a7c15);
    x=f[0](x,y);x=f[1](x,y);x=f[2](x,y);x=f[3](x,y);x=f[4](x,y);x=f[5](x,y);
  }
  uint64_t end=now();*result=x;return end-start;
}
