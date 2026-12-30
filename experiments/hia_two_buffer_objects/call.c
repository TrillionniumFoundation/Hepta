// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// Test caller only, Linux AArch64. No libc or external command invocation.
typedef unsigned long U64;
typedef unsigned int U32;
typedef unsigned char Byte;
enum { MAX_BYTES = 1048576 };
static Byte input[MAX_BYTES], output[MAX_BYTES];
extern U32 f0(const Byte *src, U64 size, Byte *dst, U64 capacity);

static int transfer(long op, void *buffer, U64 length) {
    Byte *p = buffer;
    while (length) {
        register long fd __asm__("x0") = op == 63 ? 0 : 1;
        register Byte *data __asm__("x1") = p;
        register U64 n __asm__("x2") = length;
        register long call __asm__("x8") = op;
        __asm__ volatile("svc #0" : "+r"(fd) : "r"(data), "r"(n), "r"(call) : "memory", "cc");
        if (fd == -4) continue;
        if (fd <= 0 || (U64)fd > length) return 0;
        length -= fd;
        p += fd;
    }
    return 1;
}

void _start(void) {
    U32 shape[2];
    int code = 73;
    if (transfer(63, shape, 8) && shape[0] <= MAX_BYTES && shape[1] <= MAX_BYTES
        && transfer(63, input, shape[0])) {
        for (U64 i = 0; i < shape[1]; i++) output[i] = 0xa5;
        U32 status = f0(input, shape[0], output, shape[1]);
        if (transfer(64, &status, 4) && transfer(64, output, shape[1])
            && transfer(64, input, shape[0])) code = 0;
    }
    register long status __asm__("x0") = code;
    register long exit_group __asm__("x8") = 94;
    __asm__ volatile("svc #0" : : "r"(status), "r"(exit_group) : "memory");
    __builtin_unreachable();
}
