/* Development observer only. Product instructions enter __TEXT through .incbin. */
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <mach/mach.h>
#include <mach/mach_vm.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <unistd.h>

struct target { const unsigned char *start, *end; };
extern const struct target targets[];
extern const size_t target_count;
struct context { uint64_t function, arguments[6], observation[16]; };
struct context *observer_context;
extern void observe_leaf(struct context *);
_Static_assert(offsetof(struct context, observation) == 56, "assembly context layout");
_Static_assert(sizeof(uintptr_t) == 8, "64-bit native observer");
static const unsigned char guard[16] = {
    0x91,0xd3,0x4a,0x68,0x7e,0x39,0xb2,0xc5,0x01,0x83,0xd7,0xf4,0x68,0x9c,0xaa,0xb4};
struct buffer { unsigned char *allocation; size_t size; };

static void fail(const char *message) {
    fprintf(stderr, "observer refusal: %s; errno=%d\n", message, errno);
    exit(74);
}
static void write_all(int descriptor, const void *pointer, size_t size) {
    const unsigned char *bytes = pointer;
    while (size) {
        ssize_t count = write(descriptor, bytes, size);
        if (count < 0 && errno == EINTR) continue;
        if (count <= 0) fail("complete write");
        bytes += count; size -= (size_t)count;
    }
}
static unsigned char *read_file(const char *path, size_t *size) {
    int fd = open(path, O_RDONLY | O_NOFOLLOW | O_CLOEXEC);
    struct stat before, after;
    if (fd < 0 || fstat(fd, &before) || !S_ISREG(before.st_mode) || before.st_nlink != 1
            || before.st_size < 0 || before.st_size > 1048576) fail("bounded ordinary input");
    *size = (size_t)before.st_size;
    unsigned char *result = malloc(*size ? *size : 1);
    if (!result) fail("input allocation");
    size_t cursor = 0;
    while (cursor < *size) {
        ssize_t count = read(fd, result + cursor, *size - cursor);
        if (count < 0 && errno == EINTR) continue;
        if (count <= 0) fail("complete input read");
        cursor += (size_t)count;
    }
    unsigned char extra;
    if (read(fd, &extra, 1) != 0 || fstat(fd, &after) || before.st_size != after.st_size
            || before.st_mtimespec.tv_sec != after.st_mtimespec.tv_sec
            || before.st_mtimespec.tv_nsec != after.st_mtimespec.tv_nsec
            || before.st_ctimespec.tv_sec != after.st_ctimespec.tv_sec
            || before.st_ctimespec.tv_nsec != after.st_ctimespec.tv_nsec || close(fd))
        fail("input changed during read");
    return result;
}
static struct buffer read_buffer(const char *path) {
    struct buffer value;
    unsigned char *raw = read_file(path, &value.size);
    value.allocation = malloc(value.size + 32);
    if (!value.allocation) fail("guarded allocation");
    memcpy(value.allocation, guard, 16);
    memcpy(value.allocation + 16, raw, value.size);
    memcpy(value.allocation + 16 + value.size, guard, 16);
    free(raw);
    return value;
}
static void save_loaded(const char *path, const unsigned char *data, size_t size) {
    int fd = open(path, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0600);
    if (fd < 0) fail("fresh loaded-byte evidence");
    write_all(fd, data, size);
    if (fsync(fd) || fchmod(fd, 0400) || close(fd)) fail("loaded-byte evidence durability");
}
static void loaded_mapping(const unsigned char *code, size_t length, const char *phase) {
    mach_vm_address_t address = (mach_vm_address_t)(uintptr_t)code;
    mach_vm_size_t extent = 0;
    vm_region_basic_info_data_64_t info;
    mach_msg_type_number_t count = VM_REGION_BASIC_INFO_COUNT_64;
    mach_port_t object = MACH_PORT_NULL;
    kern_return_t result = mach_vm_region(mach_task_self(), &address, &extent,
        VM_REGION_BASIC_INFO_64, (vm_region_info_t)&info, &count, &object);
    if (object != MACH_PORT_NULL) mach_port_deallocate(mach_task_self(), object);
    if (result != KERN_SUCCESS || info.protection != (VM_PROT_READ | VM_PROT_EXECUTE)
            || address > (uintptr_t)code || length > extent
            || (uintptr_t)code - address > extent - length) fail("actual code mapping is not RX");
    Dl_info image;
    if (!dladdr(code, &image) || !image.dli_fbase) fail("loaded Mach-O image identity");
    fprintf(stderr, "{\"phase\":\"%s\",\"target\":%" PRIuPTR
        ",\"image_base\":%" PRIuPTR ",\"mapping_address\":%" PRIu64
        ",\"mapping_bytes\":%" PRIu64 ",\"protection\":%d,\"maximum_protection\":%d"
        ",\"loaded_bytes\":%zu,\"complete_bytes_equal\":true"
        ",\"cpu_seconds\":10,\"stack_bytes\":8388608}\n", phase,
        (uintptr_t)code, (uintptr_t)image.dli_fbase, (uint64_t)address, (uint64_t)extent,
        info.protection, info.max_protection, length);
    fflush(stderr);
}
int main(int argc, char **argv) {
    if (argc != 7) fail("index flat source output workspace loaded-evidence arguments required");
    struct rlimit cpu = {10, 10}, stack = {8388608, 8388608}, core = {0, 0};
    if (setrlimit(RLIMIT_CPU, &cpu) || setrlimit(RLIMIT_STACK, &stack)
            || setrlimit(RLIMIT_CORE, &core)) fail("original component resource limits");
    char *end;
    errno = 0;
    unsigned long index = strtoul(argv[1], &end, 10);
    if (errno || !argv[1][0] || *end || argv[1][0] == '-' || index >= target_count)
        fail("target index");
    size_t flat_size;
    unsigned char *flat = read_file(argv[2], &flat_size);
    const unsigned char *code = targets[index].start;
    size_t code_size = (size_t)(targets[index].end - code);
    if (!flat_size || flat_size % 4 || code_size != flat_size || memcmp(code, flat, flat_size))
        fail("actual loaded target differs from frozen flat");
    save_loaded(argv[6], code, code_size);
    loaded_mapping(code, code_size, "before-call");
    struct buffer buffers[3] = {read_buffer(argv[3]), read_buffer(argv[4]), read_buffer(argv[5])};
    struct context context = {0};
    context.function = (uint64_t)(uintptr_t)code;
    for (size_t i = 0; i < 3; i++) {
        context.arguments[2*i] = (uint64_t)(uintptr_t)(buffers[i].allocation + 16);
        context.arguments[2*i+1] = buffers[i].size;
    }
    observe_leaf(&context);
    if (memcmp(code, flat, flat_size)) fail("loaded code changed during call");
    loaded_mapping(code, code_size, "after-call");
    size_t path_size = strlen(argv[6]);
    char *after_path = malloc(path_size + 7);
    if (!after_path) fail("evidence name allocation");
    memcpy(after_path, argv[6], path_size);
    memcpy(after_path + path_size, ".after", 7);
    save_loaded(after_path, code, code_size);
    write_all(STDOUT_FILENO, context.observation, sizeof(context.observation));
    for (size_t i = 0; i < 3; i++) write_all(STDOUT_FILENO, buffers[i].allocation, buffers[i].size + 32);
    for (size_t i = 0; i < 3; i++) free(buffers[i].allocation);
    free(flat); free(after_path);
    return 0;
}
