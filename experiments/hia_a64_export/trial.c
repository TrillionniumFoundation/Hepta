/* Freestanding AAPCS64 caller, independent of the assembler. The complete
 * result table is sent to stdout, including any unexpected values. */
typedef unsigned char byte;
#if defined(SUM)
extern byte combine(byte, byte);
#define COUNT 65536
#define VALUE(i) combine((byte)((i) >> 8), (byte)(i))
#elif defined(ADJUST)
extern byte adjust(byte);
#define COUNT 256
#define VALUE(i) adjust((byte)(i))
#elif defined(AFFINE)
extern byte affine(byte);
#define COUNT 256
#define VALUE(i) affine((byte)(i))
#else
#error "choose a reviewed table"
#endif

static byte results[COUNT];

__attribute__((noreturn)) void _start(void) {
    for (unsigned i = 0; i < COUNT; i++) {
        results[i] = VALUE(i);
    }
    unsigned pos = 0;
    while (pos < COUNT) {
        register long fd __asm__("x0") = 1;
        register byte *buffer __asm__("x1") = results + pos;
        register long size __asm__("x2") = COUNT - pos;
        register long write_call __asm__("x8") = 64;
        __asm__ volatile("svc #0" : "+r"(fd) : "r"(buffer), "r"(size), "r"(write_call) : "memory", "cc");
        if (fd <= 0 || fd > size) break;
        pos += (unsigned)fd;
    }
    register long status __asm__("x0") = (pos != COUNT);
    register long exit_call __asm__("x8") = 93;
    __asm__ volatile("svc #0" : : "r"(status), "r"(exit_call) : "memory", "cc");
    __builtin_unreachable();
}
