/* Copyright 2026 TrillionniumFoundation
 * SPDX-License-Identifier: Apache-2.0
 * Match the 16 HIA component ABIs of hia_cross_native.
 */
#include "io.h"
extern component hia_route,hia_frontend,hia_flow,hia_buffer,hia_mutable,hia_win;
extern component hia_xreg,hia_areg,hia_wreg,hia_xcheck,hia_acheck,hia_guide;
extern component hia_rollback,hia_wbuf,hia_wmut,hia_wback;

static component *const kernel[]={
    NULL,NULL,NULL,hia_flow,hia_buffer,hia_mutable,hia_win,
    hia_xreg,hia_areg,hia_wreg,hia_xcheck,hia_acheck,hia_guide,
    hia_rollback,hia_wbuf,hia_wmut,hia_wback
};
static byte input[MIB],routed[MIB],tagged[8+MIB],result[MIB],scratch[3*MIB];

int main(int argc,char **argv) {
    (void)argv;
    if (argc!=1) return 64;
    size_t n=fread(input,1,MIB,stdin);
    if (ferror(stdin)) return 4;
    if (n==MIB) return 2;
    uint32_t k=hia_route(input,n,routed,MIB,scratch,MIB);
    if (k<16 || k>MIB) return 2;
    uint64_t mode=load64(routed);
    const byte *payload=routed+16;
    n=k-16;
    if (mode==0) return send_bytes(payload,n);
    if (mode>=sizeof kernel/sizeof kernel[0] || !kernel[mode]) return 2;
    if (mode<=6 || mode>=13) {
        memset(scratch,0,MIB);
        k=hia_frontend(payload,n,tagged+8,MIB,scratch,MIB);
        if (k==0 || k>MIB) return 2;
        if (mode==6 || mode>=14) {
            payload=tagged+8;
            n=k;
        } else {
            memcpy(tagged,routed+8,8);
            payload=tagged;
            n=k+8;
        }
    }
    memset(scratch,0,sizeof scratch);
    k=kernel[mode](payload,n,result,MIB,scratch,sizeof scratch);
    if (k==0 || k>MIB) return 2;
    return send_bytes(result,k);
}
