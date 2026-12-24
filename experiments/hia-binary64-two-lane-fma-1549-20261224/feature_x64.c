#include <stdint.h>
#include <cpuid.h>
int fma_feature_mask(uint32_t c,uint64_t xcr0){uint32_t mask=(1u<<12)|(1u<<26)|(1u<<27)|(1u<<28);return (c&mask)==mask&&(xcr0&6)==6;}
int fma_feature(uint32_t *ecx,uint64_t *xcr0){
 unsigned a,b,c,d;if(!__get_cpuid(1,&a,&b,&c,&d))return 0;*ecx=c;*xcr0=0;
 /* Never execute XGETBV if OSXSAVE not actually present. */
 if(!(c&(1u<<27)))return 0;
 uint32_t low,high;__asm__ volatile("xgetbv":"=a"(low),"=d"(high):"c"(0));*xcr0=((uint64_t)high<<32)|low;return fma_feature_mask(c,*xcr0);
}
