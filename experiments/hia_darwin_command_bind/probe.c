// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// This caller is only for the frozen probe.hepta.inc integer function.
#include <stdint.h>
#include <string.h>
#include <unistd.h>

extern uint32_t hia_probe(const unsigned char *, size_t, unsigned char *, size_t,
                          unsigned char *, size_t);

static const uint64_t values[] = {0, 1, 2, 11, UINT64_MAX, UINT64_MAX - 7,
                                  UINT64_C(1) << 63, (UINT64_C(1) << 63)-1,
                                  UINT64_C(0x7ba145283077019b)};

static int one(uint64_t a, uint64_t b, unsigned shift, int emit) {
    _Alignas(16) unsigned char src[80], dst[80], work[80];
    unsigned char before[80], d[80], w[80];
    memset(src,  0x35, sizeof src);
    memset(dst,  0xa1, sizeof dst);
    memset(work, 0x5c, sizeof work);
    unsigned char *p = src+16+shift, *q = dst+16+shift, *r = work+16+shift;
    uint64_t init_d[] = {7, 23}, init_w[] = {b, 37, 41};
    memcpy(p,&a,8);
    memcpy(q,init_d,16);
    memcpy(r,init_w,24);
    memcpy(before,src,80);
    memcpy(d,dst,80);
    memcpy(w,work,80);
    uint64_t sum = a+b, diff = a-b;
    memcpy(d+16+shift,&sum,8);
    memcpy(w+16+shift,&diff,8);
    unsigned n = 8+shift, m = 16+shift, k = 24+shift;
    uint32_t ret = hia_probe(p,n,q,m,r,k);
    if (ret != (n | (m << 8) | (k << 16)) ||
        memcmp(src,before,80) || memcmp(dst,d,80) || memcmp(work,w,80))
        return 1;
    if (emit) {
        uint32_t frame[12] = {ret, 0x5aa55aa5};
        memcpy(frame+2,q,16);
        memcpy(frame+6,r,24);
        if (write(1,frame,sizeof frame) != sizeof frame)
            return 2;
    }
    return 0;
}

int main(void) {
    for (unsigned i=0; i<sizeof values/sizeof values[0]; i++)
        for (unsigned j=0; j<sizeof values/sizeof values[0]; j++)
            for (unsigned shift=0; shift<8; shift++)
                if (one(values[i],values[j],shift,0))
                    return 1;
    return one(UINT64_MAX-7,11,0,1);
}
