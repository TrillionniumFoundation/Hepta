/* Fixed mathematical reference for three portable flow functions. */
#include <stdint.h>
#include <stdio.h>
extern uint32_t flow_mix(uint32_t,uint32_t);
extern uint32_t flow_exchange(uint32_t,uint32_t,uint32_t);
extern uint32_t flow_saturate(uint32_t,uint32_t);
static uint32_t value(uint32_t i) {
    static const uint32_t edges[] = {0,1,2,31,32,127,255,0x7fffffff,0x80000000,0xfffffffe,0xffffffff};
    if (i < sizeof(edges)/sizeof(edges[0])) return edges[i];
    return (uint32_t)(i * 2654435761u) ^ (i << 16);
}
int main(void) {
    uint64_t ledger=0;
    for (uint32_t i=0;i<64;++i) {
        for (uint32_t j=0;j<64;++j) {
            uint32_t a=value(i), b=value(j), n=value((7*i+j)%64);
            uint64_t sum=(uint64_t)a+b;
            uint32_t m=flow_mix(a,b),x=flow_exchange(a,b,n),s=flow_saturate(a,b);
            if (m!=(a<b?a*b:a^b)) return 1;
            if (x!=((n&1u)?b:a)) return 2;
            if (s!=(sum>UINT32_MAX?UINT32_MAX:(uint32_t)sum)) return 3;
            ledger=ledger*257u+m+3ULL*x+5ULL*s;
        }
    }
    printf("12288 %016llx\n",(unsigned long long)ledger);
    return 0;
}
