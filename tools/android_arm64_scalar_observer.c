/* Finite Android/Linux AArch64 integer observation without libc or an NDK.
 * HIA functions arrive as separately emitted objects. No ABI proof is implied.
 * Linux v6.6 UAPI: asm-generic/{unistd,signal,resource}.h and arm64/asm/signal.h.
 */
#if !defined(__aarch64__) || !defined(__linux__) || !defined(__LP64__)
#error "Linux AArch64 LP64 syscall ABI required"
#endif
typedef __UINT8_TYPE__ uint8_t;
typedef __UINT32_TYPE__ uint32_t;
typedef __UINT64_TYPE__ uint64_t;
typedef __UINTPTR_TYPE__ uintptr_t;
typedef __SIZE_TYPE__ size_t;
#define UINT64_C(value) value##ULL
#define COUNT(array) (sizeof(array) / sizeof((array)[0]))
#include "android_arm64_scalar_maps.h"
struct target {
    const unsigned char *code, *expected;
    size_t length;
    uint64_t (*call)(const uint64_t *);
};
struct test_case { size_t target; uint64_t arguments[6], expected; };
struct context { uint64_t function, arguments[6], observation[16]; };
struct context *observer_context;
extern void observe_leaf(struct context *);
_Static_assert(__builtin_offsetof(struct context, observation) == 56, "assembly offset");
_Static_assert(sizeof(struct context) == 184, "assembly context");
_Static_assert(sizeof(uintptr_t) == 8 && sizeof(long) == 8 && sizeof(size_t) == 8,
               "LP64 widths");
#include "fixture.inc"
_Static_assert(COUNT(targets) == 11 && COUNT(cases) == 868, "frozen finite workload");
enum {
    SYS_OPENAT = 56, SYS_CLOSE = 57, SYS_READ = 63, SYS_WRITE = 64,
    SYS_EXIT_GROUP = 94, SYS_GETITIMER = 102,
    SYS_SETITIMER = 103, SYS_RT_SIGACTION = 134, SYS_RT_SIGPROCMASK = 135,
    SYS_PRLIMIT64 = 261, SIG_ALARM = 14, SIG_UNBLOCK = 1,
    LIMIT_CPU = 0, LIMIT_STACK = 3, LIMIT_CORE = 4,
    OUTPUT_LIMIT = 1048576, MAX_TEXT_BYTES = 65536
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
    static const char prefix[] = "android scalar observer refusal: ";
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

/* One successful read captures each bounded maps snapshot. A separate EOF
 * check rejects a truncated read; it is never concatenated with the snapshot.
 * Only this process's own mappings are inspected. No permissions are changed.
 */
static char maps_bytes[65536];
static long maps_read(long descriptor, char *data, size_t bytes) {
    for (unsigned interruptions = 0; interruptions <= 8; ++interruptions) {
        long result = system_call(SYS_READ, descriptor, (long)(uintptr_t)data,
                                  (long)bytes, 0, 0, 0);
        if (result != -4) return result;
    }
    return -4;
}
static void mappings(const char *phase) {
    static const char path[] = "/proc/self/maps";
    /* asm-generic UAPI: AT_FDCWD=-100, O_RDONLY=0, O_CLOEXEC=02000000. */
    long descriptor = system_call(SYS_OPENAT, -100, (long)(uintptr_t)path,
                                  02000000, 0, 0, 0);
    if (descriptor < 0) fail("own mapping snapshot open");
    long bytes = maps_read(descriptor, maps_bytes, sizeof(maps_bytes));
    char extra;
    long more = maps_read(descriptor, &extra, 1);
    long closed = system_call(SYS_CLOSE, descriptor, 0, 0, 0, 0, 0);
    if (bytes <= 0 || (uint64_t)bytes > sizeof(maps_bytes) || more != 0 || closed != 0)
        fail("one complete bounded own mapping read and close");
    struct hia_map_target ranges[COUNT(targets)];
    struct hia_map_row selected[COUNT(targets)];
    for (size_t i = 0; i < COUNT(targets); ++i) {
        ranges[i].address = (uint64_t)(uintptr_t)targets[i].code;
        ranges[i].length = targets[i].length;
    }
    if (!hia_maps_select(maps_bytes, (size_t)bytes, ranges, COUNT(targets), selected))
        fail("whole actual function in one private RX nonwritable mapping");
    for (size_t i = 0; i < COUNT(targets); ++i) {
        literal("map "); decimal(i); character(' '); literal(phase); character(' ');
        word(ranges[i].address); character(' '); word(ranges[i].length); character(' ');
        word(selected[i].start); character(' '); word(selected[i].end); character(' ');
        word(selected[i].offset); literal(" r-xp\n");
    }
}

static void loaded(const struct target *target, size_t index, const char *phase) {
    if (!target->length || target->length > MAX_TEXT_BYTES)
        fail("bounded nonempty actual function range");
    const volatile unsigned char *actual = target->code;
    literal("text "); decimal(index); character(' '); literal(phase); character(' ');
    for (size_t byte = 0; byte < target->length; ++byte) {
        unsigned char value = actual[byte];
        if (value != target->expected[byte]) fail("actual function differs from emitted text");
        character(hex[value >> 4]); character(hex[value & 15]);
    }
    character('\n');
}

int observer_main(void) {
    limits();
    mappings("before");
    for (size_t i = 0; i < COUNT(targets); ++i) loaded(&targets[i], i, "before");
    for (size_t index = 0; index < COUNT(cases); ++index) {
        const struct test_case *test = &cases[index];
        if (test->target >= COUNT(targets)) fail("frozen target index");
        struct context context;
        /* Byte-wise volatile stores need no libc memset and permit aliasing. */
        volatile unsigned char *zero = (volatile unsigned char *)&context;
        for (size_t i = 0; i < sizeof(context); ++i) zero[i] = 0;
        context.function = (uint64_t)(uintptr_t)targets[test->target].code;
        for (size_t i = 0; i < 6; ++i) context.arguments[i] = test->arguments[i];
        observe_leaf(&context);
        uint64_t value = context.observation[0];
        if (context.observation[1] != context.observation[2] || context.observation[1] % 16
                || context.observation[14] != context.observation[15]) fail("SP/x18 ABI");
        for (size_t reg = 19; reg <= 29; ++reg)
            if (context.observation[reg - 16] != (UINT64_C(0x13579bdf24680000) | reg))
                fail("callee-saved integer ABI");
        if (value != test->expected) fail("actual scalar return");
        literal("case "); decimal(index); character(' '); word(value);
        for (size_t i = 0; i < 16; ++i) { character(' '); word(context.observation[i]); }
        character('\n');
    }
    for (size_t i = 0; i < COUNT(targets); ++i) loaded(&targets[i], i, "after");
    mappings("after");
    flush();
    return 0;
}
