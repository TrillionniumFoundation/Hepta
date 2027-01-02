/* Qualification observer only; no C compiler participates in HIA emission. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef _WIN32
#include <windows.h>
#else
#include <sys/mman.h>
#include <unistd.h>
#endif

struct Case { uint64_t arguments[6]; uint64_t expected; };
struct Fixture {
    const char *name;
    const unsigned char *text;
    size_t length;
    const unsigned char *unwind;
    unsigned frame;
    void *entry;
    const struct Case *cases;
    size_t count;
};
extern unsigned hia_win64_observe(void *, const uint64_t *, uint64_t *);
#ifdef _WIN32
typedef uint64_t (*CompilerEntry)(uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t);
#else
typedef uint64_t (__attribute__((ms_abi)) *CompilerEntry)(uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t);
#endif
#include "fixtures.h"

static void fail(const char *reason, const char *name) {
    fprintf(stderr, "%s: %s\n", reason, name);
    exit(1);
}

static void *make_exec(const unsigned char *code, size_t length, size_t *size) {
    void *result;
#ifdef _WIN32
    DWORD old;
    *size = length;
    result = VirtualAlloc(NULL, length, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    if (!result) fail("VirtualAlloc", "observer");
    memcpy(result, code, length);
    if (!VirtualProtect(result, length, PAGE_EXECUTE_READ, &old)
            || !FlushInstructionCache(GetCurrentProcess(), result, length))
        fail("RX transition/cache flush", "observer");
#else
    size_t page = (size_t)sysconf(_SC_PAGESIZE);
    *size = (length + page - 1) / page * page;
    result = mmap(NULL, *size, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (result == MAP_FAILED) fail("mmap", "observer");
    memcpy(result, code, length);
    if (mprotect(result, *size, PROT_READ | PROT_EXEC)) fail("RX transition", "observer");
#endif
    if (memcmp(result, code, length)) fail("loaded bytes", "observer");
    return result;
}

static void free_exec(void *code, size_t length) {
#ifdef _WIN32
    (void)length;
    if (!VirtualFree(code, 0, MEM_RELEASE)) fail("VirtualFree", "observer");
#else
    if (munmap(code, length)) fail("munmap", "observer");
#endif
}

static unsigned negative_controls(void) {
    static const unsigned registers[] = {5, 3, 7, 6, 12, 13, 14, 15};
    uint64_t arguments[6] = {0}, result;
    unsigned count = 0, i;
    for (i = 0; i < 18; ++i) {
        unsigned char text[8];
        unsigned reg;
        size_t n = 0, allocation;
        void *code;
        if (i < 8) {
            reg = registers[i];
            text[n++] = (unsigned char)(0x48 | (reg >= 8 ? 5 : 0));
            text[n++] = 0x31;
        } else {
            reg = i - 8 + 6;
            text[n++] = 0x66;
            if (reg >= 8) text[n++] = 0x45;
            text[n++] = 0x0f;
            text[n++] = 0xef;
        }
        text[n++] = (unsigned char)(0xc0 | ((reg & 7) << 3) | (reg & 7));
        text[n++] = 0xc3;
        code = make_exec(text, n, &allocation);
        if (hia_win64_observe(code, arguments, &result) == 0)
            fail("observer accepted nonvolatile register corruption", "negative-control");
        free_exec(code, allocation);
        ++count;
    }
    return count;
}

#ifdef _WIN32
static void check_windows_text_region(const struct Fixture *f) {
    MEMORY_BASIC_INFORMATION memory;
    if (!VirtualQuery(f->entry, &memory, sizeof(memory)) || memory.State != MEM_COMMIT
            || memory.Type != MEM_IMAGE || (memory.Protect & 0xff) != PAGE_EXECUTE_READ
            || (uintptr_t)memory.BaseAddress > (uintptr_t)f->entry
            || (uintptr_t)f->entry - (uintptr_t)memory.BaseAddress > memory.RegionSize
            || f->length > memory.RegionSize - ((uintptr_t)f->entry - (uintptr_t)memory.BaseAddress))
        fail("native image text is not wholly inside a read-execute region", f->name);
}

static unsigned check_unwind(const struct Fixture *f) {
    DWORD64 base = 0;
    PRUNTIME_FUNCTION function = RtlLookupFunctionEntry((DWORD64)(uintptr_t)f->entry + 7, &base, NULL);
    const unsigned offsets[] = {0, 7, (unsigned)f->length - 8, (unsigned)f->length - 1};
    unsigned i;
    if (!function || base + function->BeginAddress != (DWORD64)(uintptr_t)f->entry
            || function->EndAddress - function->BeginAddress != f->length
            || memcmp((void *)(uintptr_t)(base + function->UnwindData), f->unwind, 8))
        fail("OS function-table/unwind binding", f->name);
    for (i = 0; i < 4; ++i) {
        __declspec(align(16)) uint64_t stack[128];
        CONTEXT context, before;
        DWORD64 establisher = 0;
        PVOID handler = NULL;
        DWORD64 initial = (DWORD64)(uintptr_t)stack;
        DWORD64 caller = initial + f->frame;
        unsigned j;
        memset(stack, 0xa5, sizeof(stack));
        stack[f->frame / 8] = (DWORD64)(uintptr_t)f->entry;
        memset(&context, 0, sizeof(context));
        context.ContextFlags = CONTEXT_ALL;
        context.Rip = (DWORD64)(uintptr_t)f->entry + offsets[i];
        context.Rsp = (i == 0 || i == 3) ? caller : initial;
        context.Rbp = 0x12340; context.Rbx = 0x12341;
        context.Rdi = 0x12342; context.Rsi = 0x12343;
        context.R12 = 0x12344; context.R13 = 0x12345;
        context.R14 = 0x12346; context.R15 = 0x12347;
        for (j = 6; j <= 15; ++j) {
            context.FltSave.XmmRegisters[j].Low = UINT64_C(0x123456789abcdef0) + j;
            context.FltSave.XmmRegisters[j].High = -1;
        }
        before = context;
        if (RtlVirtualUnwind(UNW_FLAG_NHANDLER, base, context.Rip, function,
                             &context, &handler, &establisher, NULL) != NULL)
            fail("unexpected unwind handler", f->name);
        if (context.Rip != (DWORD64)(uintptr_t)f->entry || context.Rsp != caller + 8
                || context.Rbp != before.Rbp || context.Rbx != before.Rbx
                || context.Rdi != before.Rdi || context.Rsi != before.Rsi
                || context.R12 != before.R12 || context.R13 != before.R13
                || context.R14 != before.R14 || context.R15 != before.R15
                || memcmp(&context.FltSave.XmmRegisters[6], &before.FltSave.XmmRegisters[6], 10 * sizeof(M128A)))
            fail("prolog/body/epilog virtual unwind", f->name);
    }
    return 4;
}
#endif

static void check_loaded_text(const struct Fixture *f, const char *reason) {
#ifdef _WIN32
    check_windows_text_region(f);
#endif
    if (memcmp(f->entry, f->text, f->length)) fail(reason, f->name);
}

int main(void) {
    size_t i, j, cases = 0, loaded_before = 0, loaded_after = 0;
    unsigned unwind = 0, controls = negative_controls();
    unsigned mapping_before = 0, mapping_after = 0;
    for (i = 0; i < sizeof(fixtures) / sizeof(fixtures[0]); ++i) {
        struct Fixture *f = &fixtures[i];
        size_t allocation = 0;
#ifndef _WIN32
        f->entry = make_exec(f->text, f->length, &allocation);
#endif
        check_loaded_text(f, "linked/loaded HIA bytes differ before calls");
        ++loaded_before;
#ifdef _WIN32
        ++mapping_before;
        unwind += check_unwind(f);
#endif
        for (j = 0; j < f->count; ++j) {
            uint64_t actual = 0;
            const uint64_t *a = f->cases[j].arguments;
            if (hia_win64_observe(f->entry, f->cases[j].arguments, &actual))
                fail("callee changed nonvolatile registers or stack", f->name);
            if (actual != f->cases[j].expected) fail("scalar result differs", f->name);
            if (((CompilerEntry)f->entry)(a[0], a[1], a[2], a[3], a[4], a[5]) != f->cases[j].expected)
                fail("independent compiler ABI call differs", f->name);
            ++cases;
        }
        check_loaded_text(f, "linked/loaded HIA bytes differ after calls");
        ++loaded_after;
#ifdef _WIN32
        ++mapping_after;
        (void)allocation;
#else
        free_exec(f->entry, allocation);
#endif
    }
    printf("{\"functions\":%u,\"cases\":%u,\"abi_observations\":%u,"
           "\"compiler_abi_calls\":%u,"
           "\"unwind_observations\":%u,\"loaded_bytes_match\":true,"
           "\"loaded_text_observations_before\":%u,\"loaded_text_observations_after\":%u,"
           "\"windows_whole_span_rx_before\":%u,\"windows_whole_span_rx_after\":%u,"
           "\"code_pages_read_execute\":true,\"observer_negative_controls\":%u}\n",
           (unsigned)(sizeof(fixtures) / sizeof(fixtures[0])), (unsigned)cases,
           (unsigned)cases, (unsigned)cases, unwind, (unsigned)loaded_before,
           (unsigned)loaded_after, mapping_before, mapping_after, controls);
    return 0;
}
