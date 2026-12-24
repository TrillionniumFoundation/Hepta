#include <stdint.h>
#include <stddef.h>
#include <time.h>
typedef uint64_t (*leaf)(uint64_t,uint64_t);
static uint64_t now(void) {
 struct timespec t;
 if(clock_gettime(CLOCK_THREAD_CPUTIME_ID,&t)) return 0;
 return (uint64_t)t.tv_sec*1000000000u+(uint64_t)t.tv_nsec;
}
uint64_t measure(leaf f,const uint64_t *x,const uint64_t *y,size_t n,size_t loops,uint64_t *result) {
 uint64_t sum=0; uint64_t start=now();
 for(size_t j=0;j<loops;j++)for(size_t i=0;i<n;i++)sum+=f(x[i],y[i]);
 uint64_t end=now();*result=sum;return end-start;
}
