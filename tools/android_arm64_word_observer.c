/* Finite Android arm64 word/checked-arithmetic observer, derived from the
 * unchanged scalar observer's Linux-kernel UAPI and procfs readers.
 * No Bionic, JNI, emulator or application owner participates in this gate.
 */
#if !defined(__aarch64__) || !defined(__ANDROID__) || !defined(__LP64__)
#error "explicit Android AArch64 LP64 target required"
#endif
typedef __UINT8_TYPE__ uint8_t;
typedef __UINT32_TYPE__ uint32_t;
typedef __UINT64_TYPE__ uint64_t;
typedef __UINTPTR_TYPE__ uintptr_t;
typedef __SIZE_TYPE__ size_t;
#define UINT64_C(value) value##ULL
#include "hia_linux_proc_maps.h"
struct target { const unsigned char *code; size_t length; };
struct context { uint64_t function, arguments[6], observation[16]; };
struct context *observer_context;
extern void observe_leaf(struct context *);
extern const unsigned char __hia_text_start[], __hia_text_end[];
extern __attribute__((noreturn)) void hia_case_start(void);
_Static_assert(__builtin_offsetof(struct context, observation) == 56, "assembly offset");
_Static_assert(sizeof(struct context) == 184, "assembly context");
_Static_assert(sizeof(uintptr_t) == 8 && sizeof(long) == 8 && sizeof(size_t) == 8, "Android LP64");
enum {
    SYS_OPENAT = 56, SYS_CLOSE = 57, SYS_READ = 63,
    SYS_WRITE = 64, SYS_EXIT_GROUP = 94, SYS_GETITIMER = 102,
    SYS_SETITIMER = 103, SYS_RT_SIGACTION = 134, SYS_RT_SIGPROCMASK = 135,
    SYS_PRLIMIT64 = 261, SIG_ALARM = 14, SIG_UNBLOCK = 1,
    LIMIT_CPU = 0, LIMIT_STACK = 3, LIMIT_CORE = 4,
    OUTPUT_LIMIT = 1048576, MAX_TEXT_BYTES = 65536, MAPS_LIMIT = 131072
};
static long system_call(long number, long a0, long a1, long a2,
                        long a3, long a4, long a5) {
    register long x0 __asm__("x0") = a0;
    register long x1 __asm__("x1") = a1;
    register long x2 __asm__("x2") = a2;
    register long x3 __asm__("x3") = a3;
    register long x4 __asm__("x4") = a4;
    register long x5 __asm__("x5") = a5;
    register long x8 __asm__("x8") = number;
    __asm__ volatile("svc #0" : "+r"(x0)
                     : "r"(x1), "r"(x2), "r"(x3), "r"(x4), "r"(x5), "r"(x8)
                     : "memory", "cc");
    return x0;
}
static _Noreturn void terminate(int status) {
    (void)system_call(SYS_EXIT_GROUP, status, 0, 0, 0, 0, 0);
    __builtin_trap();
}
static int write_all(long descriptor, const char *data, size_t bytes) {
    size_t steps = 0;
    unsigned interruptions = 0;
    while (bytes) {
        if (++steps > 8192) return -1;
        long result = system_call(SYS_WRITE, descriptor, (long)(uintptr_t)data,
                                  (long)bytes, 0, 0, 0);
        if (result == -4 && ++interruptions <= 8) continue;
        if (result <= 0 || (uint64_t)result > bytes) return -1;
        data += (size_t)result;
        bytes -= (size_t)result;
    }
    return 0;
}
static _Noreturn void fail(const char *reason) {
    static const char prefix[] = "android word observer refusal: ";
    size_t length = 0;
    while (length < 160 && reason[length]) ++length;
    (void)write_all(2, prefix, sizeof(prefix) - 1);
    (void)write_all(2, reason, length);
    (void)write_all(2, "\n", 1);
    terminate(74);
}

struct limit_pair { uint64_t current, maximum; };
struct kernel_timeval { long seconds, microseconds; };
struct kernel_itimerval { struct kernel_timeval interval, value; };
/* AArch64 UAPI includes the restorer field; default disposition uses no handler. */
struct kernel_sigaction { uint64_t handler, flags, restorer, mask; };
_Static_assert(sizeof(struct kernel_sigaction) == 32, "kernel sigaction");
_Static_assert(sizeof(struct kernel_itimerval) == 32, "kernel timer");
static void resource_limit(long resource, uint64_t value) {
    struct limit_pair wanted = {value, value}, actual = {0, 0};
    if (system_call(SYS_PRLIMIT64, 0, resource, (long)(uintptr_t)&wanted, 0, 0, 0)
            || system_call(SYS_PRLIMIT64, 0, resource, 0, (long)(uintptr_t)&actual, 0, 0)
            || actual.current != value || actual.maximum != value)
        fail("finite process resource limit or readback");
}
static void limits(void) {
    resource_limit(LIMIT_CPU, 10);
    resource_limit(LIMIT_STACK, UINT64_C(8388608));
    resource_limit(LIMIT_CORE, 0);
    struct kernel_sigaction action = {0, 0, 0, 0}, observed = {1, 0, 0, 0};
    uint64_t alarm_bit = UINT64_C(1) << (SIG_ALARM - 1), blocked = 0;
    if (system_call(SYS_RT_SIGACTION, SIG_ALARM, (long)(uintptr_t)&action,
                    (long)(uintptr_t)&observed, 8, 0, 0)
            || system_call(SYS_RT_SIGACTION, SIG_ALARM, 0,
                           (long)(uintptr_t)&observed, 8, 0, 0)
            || observed.handler != 0
            || system_call(SYS_RT_SIGPROCMASK, SIG_UNBLOCK,
                           (long)(uintptr_t)&alarm_bit, 0, 8, 0, 0)
            || system_call(SYS_RT_SIGPROCMASK, 0, 0, (long)(uintptr_t)&blocked, 8, 0, 0)
            || (blocked & alarm_bit)) fail("wall alarm disposition or signal mask");
    struct kernel_itimerval timer = {{0, 0}, {20, 0}}, active = {{0, 0}, {0, 0}};
    if (system_call(SYS_SETITIMER, 0, (long)(uintptr_t)&timer, 0, 0, 0, 0)
            || system_call(SYS_GETITIMER, 0, (long)(uintptr_t)&active, 0, 0, 0, 0)
            || active.interval.seconds || active.interval.microseconds
            || active.value.seconds < 0 || active.value.seconds > 20
            || active.value.microseconds < 0 || active.value.microseconds >= 1000000
            || (active.value.seconds == 0 && active.value.microseconds == 0))
        fail("finite wall timer or readback");
}

static char output[4096];
static size_t used, total;
static const char hex[] = "0123456789abcdef";
static void flush(void) {
    if (write_all(1, output, used)) fail("complete observation output");
    used = 0;
}
static void character(char value) {
    if (total >= OUTPUT_LIMIT) fail("observation byte limit");
    ++total;
    output[used++] = value;
    if (used == sizeof(output)) flush();
}
static void literal(const char *value) {
    while (*value) character(*value++);
}
static void decimal(size_t value) {
    char reversed[20];
    size_t count = 0;
    do {
        reversed[count++] = (char)('0' + value % 10);
        value /= 10;
    } while (value);
    while (count) character(reversed[--count]);
}
static void word(uint64_t value) {
    for (int shift = 60; shift >= 0; shift -= 4)
        character(hex[(value >> shift) & 15]);
}

static char mappings[MAPS_LIMIT];
static size_t mapping_snapshot(void) {
    /* AArch64 Linux UAPI: AT_FDCWD=-100, O_RDONLY=0, O_CLOEXEC=02000000.
     * Reading this existing procfs file never changes a mapping or permission.
     */
    static const char path[] = "/proc/self/maps";
    long descriptor = system_call(SYS_OPENAT, -100, (long)(uintptr_t)path,
                                   02000000, 0, 0, 0);
    if (descriptor < 0) fail("readable own process mapping snapshot");
    size_t bytes = 0;
    unsigned steps = 0, interruptions = 0;
    int complete = 0;
    while (bytes < sizeof(mappings) && ++steps <= 512) {
        long count = system_call(SYS_READ, descriptor,
                                 (long)(uintptr_t)(mappings + bytes),
                                 (long)(sizeof(mappings) - bytes), 0, 0, 0);
        if (count == -4 && ++interruptions <= 8) continue;
        if (count == 0) { complete = 1; break; }
        if (count < 0 || (uint64_t)count > sizeof(mappings) - bytes) break;
        bytes += (size_t)count;
    }
    long closed = system_call(SYS_CLOSE, descriptor, 0, 0, 0, 0, 0);
    if (!complete || closed) fail("complete bounded process mapping snapshot");
    return bytes;
}

static void loaded(const struct target *target, size_t index, const char *phase,
                   size_t mapping_bytes) {
    if (!target->length || target->length > MAX_TEXT_BYTES)
        fail("bounded nonempty actual function range");
    struct hia_proc_mapping mapping = {0, 0, {0}};
    uintptr_t address = (uintptr_t)target->code;
    if (!hia_proc_maps_rx_private(mappings, mapping_bytes, address, target->length,
                                 &mapping))
        fail("whole actual function in one readable executable private nonwritable mapping");
    literal("mapping "); decimal(index); character(' '); literal(phase); character(' ');
    word(address); character(' '); word(target->length); character(' ');
    word(mapping.start); character(' '); word(mapping.end); character(' ');
    literal(mapping.permissions); character('\n');
    const volatile unsigned char *actual = target->code;
    literal("text "); decimal(index); character(' '); literal(phase); character(' ');
    for (size_t byte = 0; byte < target->length; ++byte) {
        unsigned char value = actual[byte];
        character(hex[value >> 4]); character(hex[value & 15]);
    }
    character('\n');
}

static unsigned phase;
static size_t invocations;
static struct target whole_text(void) {
    uintptr_t low = (uintptr_t)__hia_text_start, high = (uintptr_t)__hia_text_end;
    if (!low || high <= low || high - low > MAX_TEXT_BYTES) fail("whole HIA text markers");
    struct target result = {__hia_text_start, high - low};
    return result;
}
uint64_t hia_observer_call(uint64_t function, const uint64_t *arguments) {
    if (phase != 1 || invocations >= 1024) fail("finite call phase or denominator");
    struct target text = whole_text();
    if (function < (uintptr_t)text.code || function >= (uintptr_t)text.code + text.length)
        fail("entry inside actual HIA text");
    size_t index = invocations++;
    literal("enter "); decimal(index); character('\n'); flush();
    struct context context;
    volatile unsigned char *zero = (volatile unsigned char *)&context;
    for (size_t i = 0; i < sizeof(context); ++i) zero[i] = 0;
    context.function = function;
    for (size_t i = 0; i < 6; ++i) context.arguments[i] = arguments[i];
    observe_leaf(&context);
    if (context.observation[1] != context.observation[2] || context.observation[1] % 16
            || context.observation[14] != context.observation[15]) fail("SP/x18 ABI");
    for (size_t reg = 19; reg <= 29; ++reg)
        if (context.observation[reg - 16] != (UINT64_C(0x13579bdf24680000) | reg))
            fail("callee-saved integer ABI");
    literal("abi "); decimal(index);
    for (size_t i = 0; i < 16; ++i) { character(' '); word(context.observation[i]); }
    character('\n'); flush();
    return context.observation[0];
}
void hia_observer_finish(uint32_t status) {
    if (status) return;
    if (phase != 1 || !invocations) fail("one active successful caller exit");
    struct target text = whole_text();
    loaded(&text, 0, "after", mapping_snapshot());
    flush();
    phase = 2;
}
int observer_main(void) {
    limits();
    struct target text = whole_text();
    loaded(&text, 0, "before", mapping_snapshot());
    flush();
    phase = 1;
    hia_case_start();
}
