// One ELF library and one complete workload per process.
#define _GNU_SOURCE
#include <dlfcn.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "CHECK %d\n", __LINE__); return 70; } } while (0)
typedef uint64_t (*Task)(const uint8_t *, size_t, uint8_t *, size_t, uint32_t);

static const uint8_t *map(const char *path, size_t *size) {
    int fd = open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    struct stat info;
    if (fd < 0 || fstat(fd, &info) || !S_ISREG(info.st_mode) || info.st_size < 1 ||
        info.st_size > (1ll << 30)) return NULL;
    *size = (size_t)info.st_size;
    void *p = mmap(NULL, *size, PROT_READ, MAP_PRIVATE, fd, 0);
    if (close(fd) || p == MAP_FAILED) return NULL;
    return p;
}

static uint64_t clock_ns(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) return 0;
    return 1000000000ull*t.tv_sec + t.tv_nsec;
}

static uint64_t micros(struct timeval t) {
    return 1000000ull*t.tv_sec + t.tv_usec;
}

// VmHWM belongs to this executable's mm. ru_maxrss may include a parent
// high water value on Linux. Record the former before mapping the oracle.
static long high_water(void) {
    FILE *file = fopen("/proc/self/status", "r");
    if (!file) return -1;
    char line[256];
    long kib = -1;
    while (fgets(line, sizeof(line), file))
        if (sscanf(line, "VmHWM: %ld kB", &kib) == 1) break;
    if (fclose(file)) return -1;
    return kib;
}

int main(int argc, char **argv) {
    CHECK(argc == 5);
    int hist = !strcmp(argv[1], "histogram");
    CHECK(hist || !strcmp(argv[1], "json_marks"));
    void *lib = dlopen(argv[2], RTLD_NOW | RTLD_LOCAL);
    CHECK(lib);
    Task call = (Task)dlsym(lib, argv[1]);
    CHECK(call);
    size_t size, oracle_size;
    const size_t step = hist ? 1048576 : 8191;
    const uint8_t *data = map(argv[3], &size);
    CHECK(data);
    const size_t chunks = (size+step-1)/step;
    const size_t written = hist ? chunks*2048 : size;
    const size_t bytes = written + chunks*sizeof(uint64_t);
    uint8_t *out = malloc(bytes+64);
    CHECK(out);
    memset(out, 0xa5, bytes+64);
    if (hist) memset(out, 0, written);
    volatile uint8_t touch = 0;
    for (size_t i = 0; i < size; i += 4096) touch ^= data[i];
    (void)touch;
    uint32_t state = 0;
    long ready = high_water();
    CHECK(ready > 0);
    struct rusage from, to;
    CHECK(!getrusage(RUSAGE_SELF, &from));
    uint64_t start = clock_ns();
    for (size_t i = 0; i < chunks; ++i) {
        size_t offset = i*step;
        size_t n = size-offset < step ? size-offset : step;
        uint8_t *dest = out + (hist ? i*2048 : offset);
        uint64_t code = call(data+offset, n, dest, hist ? 2048 : n, state);
        memcpy(out + written + 8*i, &code, 8);
        state = hist ? 0 : (uint32_t)code;
    }
    uint64_t end = clock_ns();
    CHECK(!getrusage(RUSAGE_SELF, &to));
    long peak = high_water();
    CHECK(start && end > start && peak >= ready);
    for (size_t i = bytes; i < bytes+64; ++i) CHECK(out[i] == 0xa5);
    const uint8_t *expected = map(argv[4], &oracle_size);
    CHECK(expected && oracle_size == bytes);
    if (memcmp(expected, out, bytes)) {
        for (size_t i = 0; i < bytes; ++i) {
            if (expected[i] != out[i]) {
                fprintf(stderr, "MISMATCH %zu %u %u\n", i, expected[i], out[i]);
                break;
            }
        }
        return 71;
    }
    CHECK(!munmap((void *)expected, bytes));
    CHECK(!munmap((void *)data, size));
    free(out);
    CHECK(!dlclose(lib));
    printf("%" PRIu64 " %" PRIu64 " %" PRIu64 " %ld %ld %ld %ld %ld %ld %zu %zu\n",
           end-start, micros(to.ru_utime)-micros(from.ru_utime),
           micros(to.ru_stime)-micros(from.ru_stime), ready, peak,
           to.ru_minflt-from.ru_minflt, to.ru_majflt-from.ru_majflt,
           to.ru_nvcsw-from.ru_nvcsw, to.ru_nivcsw-from.ru_nivcsw, chunks, bytes);
    return 0;
}
