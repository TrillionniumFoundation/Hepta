/* Separate finite borrowed-buffer observer. HIA instructions are prebuilt.
 * Darwin mapping/ABI observations adapt this repository's a699bd035ec66bb185f4975e9060b19835649ded
 * tools/aarch64_darwin_observer/observer.c; no original license notice removed.
 * These observations establish this invocation only, not a refinement proof.
 */
#include <inttypes.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#if defined(__APPLE__) && defined(__aarch64__)
#include <dlfcn.h>
#include <mach/mach.h>
#include <mach/mach_vm.h>
#include <mach/vm_inherit.h>
#include <mach/vm_region.h>
#define MAC_ARM64 1
#else
#define MAC_ARM64 0
#endif

struct target {
    const unsigned char *code, *expected;
    size_t length;
    uint64_t (*call)(const uint64_t *);
};
struct context { uint64_t function, arguments[6], observation[16]; };
struct context *observer_context;
#if MAC_ARM64
extern void observe_leaf(struct context *);
#endif
_Static_assert(offsetof(struct context, observation) == 56, "assembly observation offset");
_Static_assert(sizeof(struct context) == 184, "assembly complete context");
_Static_assert(sizeof(uintptr_t) == 8, "64-bit native ABI");
static void fail(const char *);
static void literal(const char *);
static void decimal(size_t);
static void character(char);
static void word(uint64_t);
#include "hia_arm64_borrowed_observer.h"

static void fail(const char *reason) {
    fprintf(stderr, "scalar observer refusal: %s\n", reason);
    exit(74);
}

#if MAC_ARM64
static void loaded(const struct target *target, size_t index, const char *phase) {
    uintptr_t pointer = (uintptr_t)target->code;
    if (!target->length || target->length > UINTPTR_MAX - pointer)
        fail("bounded whole function address range");
    mach_vm_address_t start = (mach_vm_address_t)pointer;
    mach_vm_size_t size = 0;
    vm_region_basic_info_data_64_t info = {0};
    mach_msg_type_number_t count = VM_REGION_BASIC_INFO_COUNT_64;
    mach_port_t object = MACH_PORT_NULL;
    kern_return_t result = mach_vm_region(mach_task_self(), &start, &size,
        VM_REGION_BASIC_INFO_64, (vm_region_info_t)&info, &count, &object);
    if (object != MACH_PORT_NULL
            && mach_port_deallocate(mach_task_self(), object) != KERN_SUCCESS)
        fail("basic mapping object port release");
    if (result != KERN_SUCCESS || count != VM_REGION_BASIC_INFO_COUNT_64
            || info.protection != (VM_PROT_READ | VM_PROT_EXECUTE)
            || (info.max_protection & info.protection) != info.protection
            || (info.max_protection & ~VM_PROT_ALL) != 0
            || info.shared != FALSE || info.inheritance != VM_INHERIT_COPY
            || !size || size > UINT64_MAX - start
            || start > pointer || target->length > size || pointer - start > size - target->length)
        fail("whole function requires an RX nonshared Mach entry with copy inheritance");
    /* Darwin's extended share mode describes VM objects/pages. It is retained
     * separately from the basic entry's shared flag; no physical-page privacy
     * or equivalence to Linux /proc/maps private mappings is inferred. */
    mach_vm_address_t extended_start = (mach_vm_address_t)pointer;
    mach_vm_size_t extended_size = 0;
    vm_region_extended_info_data_t extended = {0};
    count = VM_REGION_EXTENDED_INFO_COUNT;
    object = MACH_PORT_NULL;
    result = mach_vm_region(mach_task_self(), &extended_start, &extended_size,
        VM_REGION_EXTENDED_INFO, (vm_region_info_t)&extended, &count, &object);
    if (object != MACH_PORT_NULL
            && mach_port_deallocate(mach_task_self(), object) != KERN_SUCCESS)
        fail("extended mapping object port release");
    if (result != KERN_SUCCESS || count != VM_REGION_EXTENDED_INFO_COUNT
            || extended_start != start || extended_size != size
            || extended.protection != info.protection
            || extended.share_mode < SM_COW || extended.share_mode > SM_LARGE_PAGE)
        fail("complete matching Darwin extended mapping observation");
    Dl_info image;
    if (!dladdr(target->code, &image) || !image.dli_fbase) fail("loaded image identity");
    if (!target->length || memcmp(target->code, target->expected, target->length))
        fail("whole actual loaded function differs from emitted bytes");
    printf("mapping %zu %s %" PRIuPTR " %" PRIuPTR " %" PRIu64 " %" PRIu64
           " %d %d %d %d %" PRIu64 " %u\n",
           index, phase, pointer, (uintptr_t)image.dli_fbase, (uint64_t)start, (uint64_t)size,
           info.protection, info.max_protection, info.shared, info.inheritance,
           (uint64_t)info.offset, (unsigned int)extended.share_mode);
    printf("text %zu %s ", index, phase);
    for (size_t byte = 0; byte < target->length; byte++) printf("%02x", target->code[byte]);
    putchar('\n');
}
#endif

#if !MAC_ARM64
#error "This borrowed observer requires actual macOS AArch64"
#endif
static void literal(const char *value) {
    if (fputs(value,stdout)==EOF) fail("complete output");
}
static void decimal(size_t value) {
    if (printf("%zu",value)<0) fail("complete output");
}
static void character(char value) {
    if (putchar(value)==EOF) fail("complete output");
}
static void word(uint64_t value) {
    if (printf("%016" PRIx64,value)<0) fail("complete output");
}

int main(void) {
    struct rlimit cpu = {10, 10}, stack = {8388608, 8388608}, core = {0, 0};
    if (setrlimit(RLIMIT_CPU, &cpu) || setrlimit(RLIMIT_STACK, &stack)
            || setrlimit(RLIMIT_CORE, &core)) fail("finite process resource limits");
#if MAC_ARM64
    for (size_t i = 0; i < sizeof(targets)/sizeof(targets[0]); i++) loaded(&targets[i], i, "before");
#endif
    borrowed_cases();
#if MAC_ARM64
    for (size_t i = 0; i < sizeof(targets)/sizeof(targets[0]); i++) loaded(&targets[i], i, "after");
#endif
    if (fflush(stdout) || ferror(stdout) || ferror(stderr)) fail("complete observation output");
    return 0;
}
