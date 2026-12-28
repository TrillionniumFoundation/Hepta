/* Temporary shell probe, with no file or network operations. */
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>

typedef uint64_t pair(uint64_t, uint64_t);
extern pair hia_p0000, hia_p0001, hia_p0100, hia_p0101, hia_p0200, hia_p0201,
            hia_p0300, hia_p0301, hia_p0400, hia_p0401, hia_p0500, hia_p0501;
static pair *const functions[] = {
    hia_p0000, hia_p0001, hia_p0100, hia_p0101, hia_p0200, hia_p0201,
    hia_p0300, hia_p0301, hia_p0400, hia_p0401, hia_p0500, hia_p0501
};
static const uint32_t edges[] = {0,1,2,0x7fffffff,0x80000000,0x80000001,0xfffffffe,UINT32_MAX};
static const uint64_t xhigh[] = {0,UINT32_MAX,0,0xa5a5a5a5};
static const uint64_t yhigh[] = {0,0,UINT32_MAX,0x5a5a5a5a};

static uint64_t next(uint64_t x) {
    x ^= x << 13;
    x ^= x >> 7;
    return x ^ (x << 17);
}

static uint64_t expected(unsigned slot, uint32_t x, uint32_t y) {
    const unsigned take[] = {x==y, x!=y, x<y, x<=y, x>y, x>=y};
    return (take[slot/2] ^ (slot&1)) ? x : y;
}

int main(void) {
    uint64_t hash = UINT64_C(0xcbf29ce484222325), per_slot[12];
    for (unsigned s = 0; s < 12; ++s) {
        uint64_t state = UINT64_C(0x41eedd8811223344);
        uint64_t local = UINT64_C(0xcbf29ce484222325);
        for (unsigned i = 0; i < 256 + 65536; ++i) {
            uint64_t x, y;
            if (i < 256) {
                x = (xhigh[i>>6] << 32) | edges[(i>>3)&7];
                y = (yhigh[i>>6] << 32) | edges[i&7];
            } else {
                x = next(state);
                state = next(x);
                y = (i&15) ? state : ((state & UINT64_C(0xffffffff00000000)) | (uint32_t)x);
            }
            const uint64_t actual = functions[s](x,y), want = expected(s,(uint32_t)x,(uint32_t)y);
            if (actual != want) {
                fprintf(stderr, "slot=%u index=%u actual=%" PRIx64 " expected=%" PRIx64 "\n",s,i,actual,want);
                return 1;
            }
            hash = (hash ^ actual) * UINT64_C(0x100000001b3);
            local = (local ^ actual) * UINT64_C(0x100000001b3);
        }
        per_slot[s] = local;
    }
    printf("{\"selectors\":12,\"calls\":789504,\"checksum\":\"%016" PRIx64 "\",\"per_slot\":[",hash);
    for (unsigned s=0; s<12; ++s)
        printf("%s\"%016" PRIx64 "\"",s ? "," : "",per_slot[s]);
    puts("]}");
    return ferror(stdout) ? 2 : 0;
}
