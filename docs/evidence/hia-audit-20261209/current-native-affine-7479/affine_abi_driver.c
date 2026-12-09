#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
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

#define MAX_VARIANTS 24
typedef uint8_t (*scalar_fn)(uint8_t);
typedef uint64_t (*buffer_fn)(const uint8_t*, uint64_t, uint8_t*, uint64_t, uint8_t*, uint64_t);
struct variant {
    const char *label;
    int buffer;
    scalar_fn scalar;
    buffer_fn bytes;
    void *handle;
    void *mapping;
    size_t mapped_bytes;
};
static uint64_t clock_ns(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &t)) abort();
    return (uint64_t)t.tv_sec * UINT64_C(1000000000) + (uint64_t)t.tv_nsec;
}
static uint64_t number(const char *text) {
    char *end = NULL;
    errno = 0;
    unsigned long long value = strtoull(text, &end, 10);
    if (errno || !text[0] || !end || *end) exit(2);
    return (uint64_t)value;
}
static uint64_t random_word(uint64_t *state) {
    *state ^= *state << 13;
    *state ^= *state >> 7;
    *state ^= *state << 17;
    return *state;
}
static uint8_t expected_after(uint8_t x, uint64_t count) {
    unsigned a = 3, b = 1, result_a = 1, result_b = 0;
    while (count) {
        if (count & 1) {
            result_b = (a * result_b + b) & 255;
            result_a = (a * result_a) & 255;
        }
        b = (a * b + b) & 255;
        a = (a * a) & 255;
        count >>= 1;
    }
    return (uint8_t)((result_a * x + result_b) & 255);
}
static int load(struct variant *v, const char *kind, const char *path, const char *symbol) {
    if (!strcmp(kind, "so")) {
        v->handle = dlopen(path, RTLD_NOW | RTLD_LOCAL);
        if (!v->handle) { fprintf(stderr, "dlopen: %s\n", dlerror()); return 3; }
        void *entry = dlsym(v->handle, symbol);
        if (!entry) { fprintf(stderr, "dlsym: %s\n", dlerror()); return 4; }
        if (v->buffer) v->bytes = (buffer_fn)entry;
        else v->scalar = (scalar_fn)entry;
    } else if (!strcmp(kind, "flat") && v->buffer && !strcmp(symbol, "entry0")) {
        int fd = open(path, O_RDONLY | O_CLOEXEC | O_NONBLOCK);
        struct stat info;
        if (fd < 0 || fstat(fd, &info) || !S_ISREG(info.st_mode)
                || info.st_size < 1 || info.st_size > (4 << 20)) return 3;
        // The parent supplies an immutable sealed memfd, never an unchecked
        // mutable file, for each measured artifact.
        int seals = fcntl(fd, F_GET_SEALS);
        if (seals < 0 || (seals & 15) != 15) return 3;
        v->mapped_bytes = (size_t)info.st_size;
        v->mapping = mmap(NULL, v->mapped_bytes, PROT_READ | PROT_EXEC, MAP_PRIVATE, fd, 0);
        if (close(fd) || v->mapping == MAP_FAILED) return 3;
        v->bytes = (buffer_fn)v->mapping;
    } else return 2;
    return 0;
}
static int correct(struct variant *v) {
    for (unsigned x = 0; x < 256; ++x) {
        const uint8_t wanted = (uint8_t)(3u * x + 1u);
        if (!v->buffer) {
            if (v->scalar((uint8_t)x) != wanted) return 0;
        } else {
            uint8_t input[32], output[32], workspace[32];
            memset(input, 0x5a, sizeof input);
            memset(output, 0xa5, sizeof output);
            memset(workspace, 0x69, sizeof workspace);
            input[0] = (uint8_t)x;
            uint64_t got = v->bytes(input, 1, output, 1, workspace, 0);
            if (got != wanted || output[0] != wanted || input[0] != (uint8_t)x) return 0;
            for (unsigned i = 1; i < sizeof input; ++i)
                if (input[i] != 0x5a || output[i] != 0xa5) return 0;
            for (unsigned i = 0; i < sizeof workspace; ++i)
                if (workspace[i] != 0x69) return 0;
        }
    }
    return 1;
}
int main(int argc, char **argv) {
    // rounds, calls, warmup, order seed, then label/abi/kind/path/symbol tuples.
    if (argc < 10 || (argc - 5) % 5) return 2;
    unsigned count = (unsigned)(argc - 5) / 5;
    uint64_t rounds = number(argv[1]), calls = number(argv[2]), warmup = number(argv[3]);
    uint64_t rng = number(argv[4]);
    if (!count || count > MAX_VARIANTS || !rounds || rounds > 1000
            || !calls || calls > UINT64_C(1000000000) || warmup > calls || !rng) return 2;
    struct rlimit no_core = {0, 0};
    if (setrlimit(RLIMIT_CORE, &no_core)) return 2;
    struct variant variants[MAX_VARIANTS] = {0};
    for (unsigned i = 0; i < count; ++i) {
        struct variant *v = &variants[i];
        v->label = argv[5 + i*5];
        const char *abi = argv[6 + i*5];
        if (!strcmp(abi, "buffer")) v->buffer = 1;
        else if (strcmp(abi, "scalar")) return 2;
        int code = load(v, argv[7 + i*5], argv[8 + i*5], argv[9 + i*5]);
        if (code) return code;
        if (!correct(v)) {
            fprintf(stderr, "SEMANTIC_MISMATCH %s\n", v->label);
            return 5;
        }
    }
    fprintf(stderr, "{\"semantic_inputs_per_variant\":256,\"variants\":%u,"
                    "\"buffer_guard_checks\":true}\n", count);
    puts("round,position,variant,abi,calls,elapsed_ns,result");
    for (uint64_t round = 0; round < rounds; ++round) {
        unsigned order[MAX_VARIANTS];
        for (unsigned i = 0; i < count; ++i) order[i] = i;
        for (unsigned i = count - 1; i > 0; --i) {
            unsigned j = (unsigned)(random_word(&rng) % (i + 1));
            unsigned temporary = order[i]; order[i] = order[j]; order[j] = temporary;
        }
        for (unsigned position = 0; position < count; ++position) {
            unsigned index = order[position];
            struct variant *v = &variants[index];
            uint8_t input = 17, output = 0, workspace = 0;
            uint8_t x = 17;
            uint64_t returned = 17;
            if (v->buffer) {
                buffer_fn fn = v->bytes;
                for (uint64_t i = 0; i < warmup; ++i) {
                    input = (uint8_t)returned;
                    returned = fn(&input, 1, &output, 1, &workspace, 0);
                }
                if (returned != expected_after(17, warmup)) return 6;
            } else {
                scalar_fn fn = v->scalar;
                for (uint64_t i = 0; i < warmup; ++i) x = fn(x);
                if (x != expected_after(17, warmup)) return 6;
            }
            const uint8_t initial = (uint8_t)(round * 7 + 5);
            x = initial;
            returned = initial;
            uint64_t started, elapsed;
            if (v->buffer) {
                buffer_fn fn = v->bytes;
                started = clock_ns();
                for (uint64_t i = 0; i < calls; ++i) {
                    input = (uint8_t)returned;
                    returned = fn(&input, 1, &output, 1, &workspace, 0);
                }
                elapsed = clock_ns() - started;
                if (returned != expected_after(initial, calls) || output != returned || workspace) return 7;
                x = (uint8_t)returned;
            } else {
                scalar_fn fn = v->scalar;
                started = clock_ns();
                for (uint64_t i = 0; i < calls; ++i) x = fn(x);
                elapsed = clock_ns() - started;
                if (x != expected_after(initial, calls)) return 7;
            }
            printf("%" PRIu64 ",%u,%u,%s,%" PRIu64 ",%" PRIu64 ",%u\n",
                   round, position, index, v->buffer ? "buffer" : "scalar", calls, elapsed, (unsigned)x);
        }
    }
    for (unsigned i = 0; i < count; ++i) {
        if (variants[i].handle) dlclose(variants[i].handle);
        if (variants[i].mapping) munmap(variants[i].mapping, variants[i].mapped_bytes);
    }
    return 0;
}
