// The same read-only corpus, call boundary and answer checks apply to all arms.
#include <stdint.h>
#include <stdio.h>
#include <time.h>
#include <fcntl.h>
#include <sys/stat.h>

enum { LIMIT = 1048576, PASSES = 16, ROUNDS = 24 };
typedef uint64_t (*Counter)(const uint8_t *, uint64_t);
typedef struct {Counter call; const uint8_t *bytes; unsigned size;} Function;
extern uint64_t cpp_count_lf(const uint8_t *, uint64_t);
extern uint64_t cpp_count_starts(const uint8_t *, uint64_t);
extern uint64_t rust_count_lf(const uint8_t *, uint64_t);
extern uint64_t rust_count_starts(const uint8_t *, uint64_t);
#include "subjects.inc"
#include "cases.inc"

static uint64_t now(void) {
    struct timespec t;
    VERIFY(clock_gettime(CLOCK_MONOTONIC_RAW, &t) == 0);
    return (uint64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}

static uint64_t run(const uint8_t *base, unsigned arm, unsigned task, unsigned passes) {
    Counter scan = calls[arm][task];
    uint64_t begin = now();
    for (unsigned r = 0; r < passes; r++)
        for (unsigned j = 0; j < COUNT(cases); j++) {
            const struct item *x = &cases[j];
            VERIFY(scan(base + x->offset, x->size) == x->expected[task]);
        }
    return now() - begin;
}

int main(void) {
    const unsigned orders[6][3] = {{0,1,2}, {2,1,0}, {1,2,0}, {0,2,1}, {2,0,1}, {1,0,2}};
    struct stat st;
    int fd = open("corpus.bin", O_RDONLY);
    VERIFY(fd >= 0 && fstat(fd, &st) == 0 && st.st_size == 8209909);
    const uint8_t *bytes = mmap(NULL, st.st_size, PROT_READ, MAP_PRIVATE, fd, 0);
    VERIFY(bytes != MAP_FAILED && close(fd) == 0);
    for (unsigned arm = 0; arm < 3; arm++)
        for (unsigned task = 0; task < 2; task++)
            run(bytes, arm, task, 1);
    uint64_t times[ROUNDS][2][3];
    verify_text();
    for (unsigned i = 0; i < ROUNDS; i++) {
        for (unsigned j = 0; j < 2; j++) {
            unsigned task = j ^ ((i / 6) % 2);
            for (unsigned k = 0; k < 3; k++) {
                unsigned arm = orders[i % 6][k];
                times[i][task][arm] = run(bytes, arm, task, PASSES);
            }
        }
    }
    verify_text();
    VERIFY(munmap((void *)bytes, st.st_size) == 0);
    for (unsigned i = 0; i < ROUNDS; i++)
        for (unsigned t = 0; t < 2; t++)
            printf("%u %u %llu %llu %llu\n", i, t, (unsigned long long)times[i][t][0],
                   (unsigned long long)times[i][t][1], (unsigned long long)times[i][t][2]);
    return 0;
}
