#define _GNU_SOURCE
#include <errno.h>
#include <inttypes.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

typedef uint64_t Counter(const uint8_t *, uint64_t);
extern Counter count_tokens, lanes_tokens, swar_plain_tokens, swar_tokens, rust_count_tokens, cpp_count_tokens;
static Counter *const counters[] = {
    count_tokens, lanes_tokens, swar_plain_tokens, swar_tokens, rust_count_tokens, cpp_count_tokens
};
static const char *const names[] = {"baseline", "lanes", "plain", "swar", "rust", "cpp"};
// Williams design. Each ordered pair occurs once as adjacent counters,
// each pair occurs three times in each order and each position is balanced.
static const unsigned orders[][6] = {
    {0,1,5,2,4,3}, {1,2,0,3,5,4}, {2,3,1,4,0,5},
    {3,4,2,5,1,0}, {4,5,3,0,2,1}, {5,0,4,1,3,2}
};
enum { EXTENT = 1 << 20 };
typedef struct { uint32_t n, expected; uint8_t *data; } Case;

static void require(int ok, const char *message) {
    if (!ok) { fprintf(stderr, "%s\n", message); exit(2); }
}

static uint32_t read_word(void) {
    uint32_t w;
    require(fread(&w, sizeof w, 1, stdin) == 1, "missing case word");
    return w;
}

static uint64_t ns(clockid_t clock) {
    struct timespec t;
    require(clock_gettime(clock, &t) == 0, "clock_gettime failed");
    return (uint64_t)t.tv_sec * UINT64_C(1000000000) + (uint64_t)t.tv_nsec;
}

static uint64_t sweep(Counter *run, const Case *cases, size_t n) {
    uint64_t total = 0;
    for (size_t i = 0; i < n; ++i)
        total += run(cases[i].data, cases[i].n);
    return total;
}

static void check(uint32_t i, const uint8_t *data, uint64_t n, uint64_t expected) {
    printf("%" PRIu32, i);
    for (unsigned f = 0; f < 6; ++f) {
        const uint64_t actual = counters[f](data, n);
        printf(" %" PRIu64, actual);
        if (actual != expected) {
            fprintf(stderr, "case %" PRIu32 " %s returned %" PRIu64 ", expected %" PRIu64 "\n",
                    i, names[f], actual, expected);
            exit(2);
        }
    }
    putchar('\n');
}

int main(int argc, char **argv) {
    require(argc == 3, "usage: runner CPU check|ROTATION < packed-cases");
    char *end;
    errno = 0;
    long cpu = strtol(argv[1], &end, 10);
    require(!errno && end != argv[1] && !*end && cpu >= 0 && cpu < CPU_SETSIZE, "bad CPU");
    cpu_set_t set;
    CPU_ZERO(&set);
    CPU_SET(cpu, &set);
    require(sched_setaffinity(0, sizeof set, &set) == 0 && sched_getcpu() == cpu, "pinning failed");
    const int checking = strcmp(argv[2], "check") == 0;
    require(checking || (strlen(argv[2]) == 1 && argv[2][0] >= '0' && argv[2][0] <= '5'), "bad rotation");
    for (unsigned i = 0; i < 6; ++i)
        for (unsigned j = 0; j < i; ++j)
            require(counters[i] != counters[j], "counter symbols overlap");

    const uint32_t n = read_word();
    require(n && n <= 131072, "bad file count");
    Case *cases = calloc(n, sizeof *cases);
    require(cases != NULL, "out of memory");
    uint64_t expected = 0, bytes = 0;
    for (uint32_t i = 0; i < n; ++i) {
        Case *c = &cases[i];
        c->n = read_word();
        c->expected = read_word();
        bytes += c->n;
        require(c->n <= EXTENT && bytes <= 128u * EXTENT, "case extent exceeds budget");
        require(c->expected <= c->n || (checking && c->expected == UINT32_MAX), "invalid timed input");
        expected += c->expected;
        c->data = malloc(c->n ? c->n : 1);
        require(c->data && fread(c->data, 1, c->n, stdin) == c->n, "missing input bytes");
    }
    require(getchar() == EOF && !ferror(stdin), "unexpected trailing bytes");
    if (checking) {
        for (uint32_t i = 0; i < n; ++i) check(i, cases[i].data, cases[i].n, cases[i].expected);
        // Only the out-of-range arithmetic itself is exercised for invalid addresses.
        check(n, NULL, 0, 0);
        check(n+1, NULL, 1, UINT64_C(2) << 32);
        check(n+2, NULL, EXTENT + 1, UINT64_C(1) << 32);
        check(n+3, cases[0].data, UINT64_MAX, UINT64_C(1) << 32);
        check(n+4, (const uint8_t *)UINTPTR_MAX, 1, UINT64_C(3) << 32);
        check(n+5, (const uint8_t *)(UINTPTR_MAX - EXTENT + 1), EXTENT, UINT64_C(3) << 32);
    } else {
        const unsigned rotation = (unsigned)(argv[2][0] - '0');
        for (unsigned i = 0; i < 6; ++i)
            require(sweep(counters[orders[rotation][i]], cases, n) == expected, "warmup failed");
        for (unsigned block = 0; block < 6; ++block) {
            for (unsigned position = 0; position < 6; ++position) {
                const unsigned id = orders[(block + rotation) % 6][position];
                const uint64_t c0 = ns(CLOCK_THREAD_CPUTIME_ID);
                const uint64_t t0 = ns(CLOCK_MONOTONIC_RAW);
                const uint64_t total = sweep(counters[id], cases, n);
                const uint64_t elapsed = ns(CLOCK_MONOTONIC_RAW) - t0;
                const uint64_t cputime = ns(CLOCK_THREAD_CPUTIME_ID) - c0;
                require(sched_getcpu() == cpu && total == expected, "timing check failed");
                printf("%d %d %u %u %s %" PRIu64 " %" PRIu64 " %" PRIu64 "\n",
                       getpid(), sched_getcpu(), block, position, names[id], elapsed, cputime, total);
            }
        }
    }
    for (uint32_t i = 0; i < n; ++i) free(cases[i].data);
    free(cases);
    return 0;
}
