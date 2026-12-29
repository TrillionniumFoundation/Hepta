/* Copyright 2026 TrillionniumFoundation
 * SPDX-License-Identifier: Apache-2.0
 *
 * Append to the pinned finite AArch64 runtime prefix and its ADAPTER.
 * Transport one borrowed-buffer call per lowercase hex line. No HIA parsing,
 * instruction selection, container construction or expected answers here.
 */
#if !defined(__aarch64__)
#error "Linux AArch64 test caller required"
#endif

extern hepta_u64 f0(const hepta_u8 *, hepta_size, hepta_u8 *, hepta_size,
                    hepta_u8 *, hepta_size);

enum { MAX_INPUT = 65536, MAX_OUTPUT = 8192, WORK_BYTES = 4096, GUARD = 16 };
static _Alignas(16) hepta_u8 source[MAX_INPUT];
static _Alignas(16) hepta_u8 result[MAX_OUTPUT + 2 * GUARD];
static _Alignas(16) hepta_u8 workspace[WORK_BYTES + 2 * GUARD];
static char line[16 + 2 * MAX_OUTPUT + 1];
static const char digits[] = "0123456789abcdef";

static long read_chunk(hepta_u8 *p, hepta_size n) {
    register long x0 __asm__("x0") = 0;
    register hepta_u8 *x1 __asm__("x1") = p;
    register hepta_size x2 __asm__("x2") = n;
    register long x8 __asm__("x8") = 63;
    __asm__ volatile("svc 0" : "+r"(x0) : "r"(x1), "r"(x2), "r"(x8) : "memory");
    return x0;
}

static void send_line(hepta_size n) {
    register long x0 __asm__("x0") = 1;
    register const char *x1 __asm__("x1") = line;
    register hepta_size x2 __asm__("x2") = n;
    register long x8 __asm__("x8") = 64;
    __asm__ volatile("svc 0" : "+r"(x0) : "r"(x1), "r"(x2), "r"(x8) : "memory");
    if (x0 != (long)n) hepta_exit(41);
}

static void one(hepta_size bytes) {
    memset(result, 0xa5, sizeof(result));
    memset(workspace, 0x5a, sizeof(workspace));
    hepta_u64 status = f0(source, bytes, result + GUARD, MAX_OUTPUT,
                         workspace + GUARD, WORK_BYTES);
    for (hepta_size i = 0; i < GUARD; ++i) {
        if (result[i] != 0xa5 || result[GUARD + MAX_OUTPUT + i] != 0xa5 ||
            workspace[i] != 0x5a || workspace[GUARD + WORK_BYTES + i] != 0x5a)
            hepta_exit(42);
    }
    for (hepta_size i = 0; i < 16; ++i)
        line[i] = digits[(status >> (60 - 4 * i)) & 15];
    hepta_size used = 16;
    if (status <= MAX_OUTPUT) {
        for (hepta_size i = 0; i < status; ++i) {
            hepta_u8 b = result[GUARD + i];
            line[used++] = digits[b >> 4];
            line[used++] = digits[b & 15];
        }
    }
    line[used++] = '\n';
    send_line(used);
}

static void run_batch(void) {
    hepta_u8 chunk[4096];
    hepta_size bytes = 0;
    unsigned high = 0;
    int pending = 0;
    for (;;) {
        long n = read_chunk(chunk, sizeof(chunk));
        if (n < 0 || n > (long)sizeof(chunk)) hepta_exit(43);
        if (n == 0) break;
        for (long i = 0; i < n; ++i) {
            unsigned ch = chunk[i];
            if (ch == '\n') {
                if (pending) hepta_exit(44);
                one(bytes);
                bytes = 0;
                continue;
            }
            unsigned digit;
            if ('0' <= ch && ch <= '9') digit = ch - '0';
            else if ('a' <= ch && ch <= 'f') digit = ch - 'a' + 10;
            else hepta_exit(45);
            if (pending) {
                if (bytes == sizeof(source)) hepta_exit(46);
                source[bytes++] = (hepta_u8)((high << 4) | digit);
            } else {
                high = digit;
            }
            pending = !pending;
        }
    }
    if (bytes || pending) hepta_exit(47);
}

__attribute__((noreturn)) void _start(void) {
    if (!memory_primitives_ok()) hepta_exit(48);
    run_batch();
    write_counters();
    hepta_exit(0);
}
