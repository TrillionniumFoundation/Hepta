/* Copyright 2026 TrillionniumFoundation
 * SPDX-License-Identifier: Apache-2.0
 * Known successful memory examples only, in fixed source order.
 */
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>

typedef uint8_t u8;
typedef uint32_t native(const u8 *,uint64_t,u8 *,uint64_t,u8 *,uint64_t);
extern native hia_route,hia_frontend,hia_flow,hia_buffer,hia_mutable,hia_win;
extern native hia_xreg,hia_areg,hia_wreg,hia_xcheck,hia_acheck,hia_guide;
extern native hia_rollback,hia_wbuf,hia_wmut,hia_wback;
static native *const tests[]={
    hia_route,hia_frontend,hia_flow,hia_buffer,hia_mutable,hia_win,
    hia_xreg,hia_areg,hia_wreg,hia_xcheck,hia_acheck,hia_guide,
    hia_rollback,hia_wbuf,hia_wmut,hia_wback
};

enum { CAP=1048576, GUARD=32, INPUT=97 };
static u8 src[INPUT+2*GUARD],dst[CAP+2*GUARD],scratch[CAP+2*GUARD];
static int same(const u8 *data,size_t n,u8 v) {
    for(size_t i=0;i<n;++i) if(data[i]!=v) return 0;
    return 1;
}
static int edges(const u8 *data,size_t n) {
    return same(data,GUARD,0xd6)&&same(data+n+GUARD,GUARD,0xd6);
}
int main(int argc,char **argv) {
    if(argc!=3) return 64;
    unsigned long idx=strtoul(argv[1],NULL,10);
    if(idx>=16) return 64;
    const int loan=!strcmp(argv[2],"loan");
    memset(src,0xd6,sizeof src);
    memset(dst,0xd6,sizeof dst);
    memset(scratch,0xd6,sizeof scratch);
    u8 *s=src+GUARD,*d=dst+GUARD,*w=scratch+GUARD;
    for(unsigned i=0;i<INPUT;i++) s[i]=(u8)(137*i+5);
    memset(d,0xa5,CAP);
    memset(w,0,CAP);
    uint32_t n=tests[idx](s,INPUT,d,CAP,w,CAP);
    if(n>CAP||!edges(src,INPUT)||!edges(dst,CAP)||!edges(scratch,CAP)) return 1;
    for(unsigned i=0;i<INPUT;i++) {
        if(s[i]!=(u8)(137*i+5)) return 2;
        const unsigned expect=loan?(i<8?(i==7?123u:0u):s[i]):0u;
        if(w[i]!=expect) return 3;
    }
    if(!same(w+INPUT,CAP-INPUT,0)||!same(d+n,CAP-n,0xa5)) return 4;
    return fwrite(d,1,n,stdout)==n?0:5;
}
