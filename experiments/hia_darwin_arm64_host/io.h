/* Copyright 2026 TrillionniumFoundation
 * SPDX-License-Identifier: Apache-2.0
 * Local Darwin stdio ABI. HIA owns parsing, admission and machine emission.
 */
#ifndef HIA_DARWIN_IO_H
#define HIA_DARWIN_IO_H

#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>

#if !defined(__APPLE__) || !defined(__aarch64__)
#error "requires macOS on arm64"
#endif

typedef uint8_t byte;
typedef uint32_t component(const byte *,uint64_t,byte *,uint64_t,byte *,uint64_t);
enum { MIB=1u<<20 };
static unsigned long long load64(const byte *s) {
    uint64_t v;
    memcpy(&v,s,sizeof v);
    return v;
}
static int send_bytes(const byte *s,size_t n) {
    return (fwrite(s,1,n,stdout)==n && fflush(stdout)==0)?0:4;
}
#endif
