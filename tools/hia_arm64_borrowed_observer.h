/* Finite caller-owned buffers for the separate hosted borrowed-byte profile.
 * Uses the unchanged six-register assembly observer on each OS. No HIA program
 * is implemented here; expected single-byte mutations are frozen fixture data.
 */
#ifndef HIA_ARM64_BORROWED_OBSERVER_H
#define HIA_ARM64_BORROWED_OBSERVER_H
#ifndef COUNT
#define COUNT(array) (sizeof(array) / sizeof((array)[0]))
#endif
struct borrowed_word { uint64_t kind, value; };
struct borrowed_mutation { size_t buffer, index; unsigned value; };
struct borrowed_case {
    size_t target;
    struct borrowed_word arguments[6];
    uint64_t expected;
    size_t writes;
    struct borrowed_mutation mutation;
};
#include "fixture.inc"
_Static_assert(COUNT(targets) == 5 && COUNT(cases) == 23, "frozen borrowed workload");
_Static_assert(BORROWED_BUFFERS == 2 && BORROWED_EXTENT == 4096
               && BORROWED_GUARD == 16 && BORROWED_CAPACITY == 4128, "bounded live buffers");
static _Alignas(16) unsigned char borrowed_buffers[BORROWED_BUFFERS][BORROWED_CAPACITY];

static unsigned char borrowed_initial(size_t buffer, size_t index) {
    if (index < BORROWED_GUARD) return (unsigned char)(0xA0 + buffer);
    if (index >= BORROWED_GUARD + BORROWED_EXTENT) return (unsigned char)(0xD0 + buffer);
    return (unsigned char)(((index-BORROWED_GUARD)*137 + 23 + 67*buffer) & 255);
}
static void borrowed_memory(size_t index, const char *phase) {
    static const char digits[] = "0123456789abcdef";
    literal("memory "); decimal(index); character(' '); literal(phase);
    for (size_t buffer=0; buffer<BORROWED_BUFFERS; ++buffer) {
        character(' '); word((uint64_t)(uintptr_t)&borrowed_buffers[buffer][0]);
        character(' '); word(BORROWED_CAPACITY); character(' ');
        for (size_t offset=0; offset<BORROWED_CAPACITY; ++offset) {
            unsigned char value = ((const volatile unsigned char *)borrowed_buffers[buffer])[offset];
            character(digits[value >> 4]); character(digits[value & 15]);
        }
    }
    character('\n');
}
static uint64_t borrowed_argument(struct borrowed_word arg) {
    if (!arg.kind) return arg.value;
    if (arg.kind > BORROWED_BUFFERS || arg.value > BORROWED_EXTENT)
        fail("bounded frozen caller argument");
    return (uint64_t)(uintptr_t)&borrowed_buffers[arg.kind-1][BORROWED_GUARD+arg.value];
}
static void borrowed_cases(void) {
    for (size_t index=0; index<COUNT(cases); ++index) {
        const struct borrowed_case *test=&cases[index];
        if (test->target>=COUNT(targets) || test->writes>1
                || (test->writes && (test->mutation.buffer>=BORROWED_BUFFERS
                    || test->mutation.index>=BORROWED_EXTENT || test->mutation.value>255)))
            fail("bounded frozen mutation");
        for (size_t buffer=0; buffer<BORROWED_BUFFERS; ++buffer)
            for (size_t at=0; at<BORROWED_CAPACITY; ++at)
                ((volatile unsigned char *)borrowed_buffers[buffer])[at]=borrowed_initial(buffer,at);
        struct context context;
        volatile unsigned char *zero=(volatile unsigned char *)&context;
        for (size_t at=0; at<sizeof(context); ++at) zero[at]=0;
        context.function=(uint64_t)(uintptr_t)targets[test->target].code;
        for (size_t at=0; at<6; ++at) context.arguments[at]=borrowed_argument(test->arguments[at]);
        borrowed_memory(index,"before");
        literal("arguments "); decimal(index);
        for (size_t at=0; at<6; ++at) { character(' '); word(context.arguments[at]); }
        character('\n');
        observe_leaf(&context);
        uint64_t value=context.observation[0];
        literal("case "); decimal(index); character(' '); word(value);
        for (size_t at=0; at<16; ++at) { character(' '); word(context.observation[at]); }
        character('\n');
        borrowed_memory(index,"after");
        if (context.observation[1]!=context.observation[2] || context.observation[1]%16
                || context.observation[14]!=context.observation[15]) fail("SP/x18 ABI");
        for (size_t reg=19; reg<=29; ++reg)
            if (context.observation[reg-16]!=(UINT64_C(0x13579bdf24680000)|reg))
                fail("callee-saved integer ABI");
        if (value!=test->expected) fail("actual borrowed result");
        for (size_t buffer=0; buffer<BORROWED_BUFFERS; ++buffer)
            for (size_t at=0; at<BORROWED_CAPACITY; ++at) {
                unsigned char expected=borrowed_initial(buffer,at);
                if (test->writes && buffer==test->mutation.buffer
                        && at==BORROWED_GUARD+test->mutation.index)
                    expected=(unsigned char)test->mutation.value;
                if (((const volatile unsigned char *)borrowed_buffers[buffer])[at]!=expected)
                    fail("whole live caller buffer or canary changed unexpectedly");
            }
    }
}
#endif
