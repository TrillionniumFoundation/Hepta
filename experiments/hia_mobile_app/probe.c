#include "probe.h"
#include "identity.h"
#include "mix_bytes.h"

enum { GUARD=16, EXTENT=257+2*GUARD };
/* Fixed protocol, including at most 314 bytes of writable output encoded in hex. */
_Static_assert(512+2*314+sizeof(HIA_SOURCE)+sizeof(HIA_ARM64)+sizeof(HIA_TARGET)<HIA_CAPACITY,
               "receipt capacity");
static const char hex[] = "0123456789abcdef";

static void append(char **p, const char *s) {
    while (*s) *(*p)++ = *s++;
}
static void digits(char **p, uint32_t n, int count) {
    for (int i=count-1; i>=0; --i) *(*p)++ = hex[(n>>(4*i)) & 15];
}
static int decode(const char *s, uint8_t key[8]) {
    if (!s) return 0;
    for (int i=0; i<16; ++i) {
        unsigned v=0;
        while (v<16 && s[i]!=hex[v]) ++v;
        if (v==16) return 0;
        if (!(i&1)) key[i/2]=(uint8_t)(16*v);
        else key[i/2]|=(uint8_t)v;
    }
    return s[16]==0;
}

int hia_probe(const char *challenge, char out[HIA_CAPACITY]) {
    static const uint16_t lengths[][2] = {{0,0},{1,1},{3,6},{8,3},{16,16},{35,31},{256,257}};
    uint8_t key[8], input[EXTENT], output[EXTENT], src[EXTENT], expect[EXTENT];
    if (!decode(challenge,key)) return -1;
    char *p=out;
    append(&p,"{\"schema\":\"hia.app.v1\",\"target\":\"" HIA_TARGET "\",\"source\":\"" HIA_SOURCE
              "\",\"arm64\":\"" HIA_ARM64 "\",\"challenge\":\"");
    append(&p,challenge);
    append(&p,"\",\"cases\":[");
    for (unsigned c=0; c<sizeof(lengths)/sizeof(lengths[0]); ++c) {
        const unsigned n=lengths[c][0], m=lengths[c][1];
        const uint32_t mask=0xa5200000u | key[(c+2)%8];
        uint32_t sum=0xffffffe0u+key[(c+4)%8];
        const uint32_t seed=sum;
        for (unsigned i=0; i<EXTENT; ++i) {
            input[i]=src[i]=0x5a;
            output[i]=expect[i]=0xa5;
        }
        for (unsigned i=0; i<n; ++i)
            input[GUARD+i]=src[GUARD+i]=(uint8_t)(key[(i+c)%8]+197*i+c);
        for (unsigned i=0; i<m; ++i)
            output[GUARD+i]=expect[GUARD+i]=(uint8_t)(key[(i+1)%8]^i^c);
        for (unsigned i=0; i<n && i<m; ++i) {
            expect[GUARD+i]=(uint8_t)(expect[GUARD+i]+(src[GUARD+i]^(uint8_t)mask));
            sum+=expect[GUARD+i];
        }
        uint64_t value=mix_bytes(input+GUARD,n,output+GUARD,m,mask,seed);
        if (value!=sum) return -2;
        for (unsigned j=0; j<EXTENT; ++j)
            if (input[j]!=src[j] || output[j]!=expect[j]) return -3;
        if (c) append(&p,",");
        append(&p,"\"");
        digits(&p,(uint32_t)value,8);
        append(&p,":");
        for (unsigned j=0; j<m; ++j) digits(&p,output[GUARD+j],2);
        append(&p,"\"");
    }
    /* These two invalid descriptors must return before accessing memory. */
    if (mix_bytes(0,1,output+GUARD,1,0,0)!=(UINT64_C(2)<<32) ||
        mix_bytes(input+GUARD,1,input+GUARD,1,0,0)!=(UINT64_C(4)<<32)) return -4;
    for (unsigned j=0; j<EXTENT; ++j)
        if (input[j]!=src[j] || output[j]!=expect[j]) return -5;
    append(&p,"],\"abi\":[2,4]}");
    *p=0;
    return (int)(p-out);
}
