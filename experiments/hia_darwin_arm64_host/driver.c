/* Copyright 2026 TrillionniumFoundation
 * SPDX-License-Identifier: Apache-2.0
 * I/O, storage and calls only. No subprocesses or runtime code loading.
 */
#include "io.h"
extern component hia_compiler,hia_join,hia_darwin;
static byte request[8*MIB+1],plan[MIB],scratch[MIB],elf[MIB],meta[MIB];
static byte image[14*MIB];

int main(int argc,char **argv) {
    (void)argv;
    if (argc!=1) return 64;
    const size_t n=fread(request,1,sizeof request,stdin);
    if (ferror(stdin)) return 4;
    if (n==sizeof request) return 2;
    const uint32_t mode=hia_darwin(request,n,plan,MIB,scratch,MIB);
    if (mode!=1 && mode!=3 && mode!=16 && mode!=35 && mode!=48) return 2;
    const int apple=mode>32;
    const uint32_t count=mode-(apple?32:0);
    const size_t start=apple?320:8192;
    size_t cursor=start;
    byte lengths[8+16*8]="HIAMETA1";
    for (uint32_t i=0;i<count;i++) {
        uint64_t at=load64(plan+16*i),size=load64(plan+16*i+8);
        if (at>n || size>n-at || size>MIB) return 2;
        memset(elf,0,sizeof elf);
        memset(scratch,0,sizeof scratch);
        uint32_t used=hia_compiler(request+at,size,elf,MIB,scratch,MIB);
        if (used==0 || used>MIB) return 2;
        if (count==1) return send_bytes(elf,used);
        if (cursor>sizeof image-MIB) return 2;
        uint64_t section=hia_join(elf,used,image+cursor,MIB,scratch,MIB);
        if (section==0 || section>786432 || (section&3)) return 2;
        memcpy(lengths+8+8*i,&section,sizeof section);
        cursor+=section;
    }
    if (apple) {
        uint32_t size=hia_darwin(lengths,8+8*count,meta,MIB,scratch,MIB);
        if (size<start || size>1024 || size-start>sizeof image-cursor) return 2;
        memcpy(image,meta,start);
        memcpy(image+cursor,meta+start,size-start);
        return send_bytes(image,cursor+size-start);
    }
    if (hia_join(lengths+8,8*count,image,MIB,scratch,MIB)!=start) return 2;
    uint64_t nbytes=load64(image+128);
    if (nbytes<cursor || nbytes>sizeof image) return 2;
    return send_bytes(image,nbytes);
}
