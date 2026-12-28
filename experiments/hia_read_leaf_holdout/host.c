#define _GNU_SOURCE
#include <errno.h>
#include <inttypes.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <unistd.h>

/* Separate single-counter host. Inputs remain in the original packed stream
   allocation for the lifetime of every call through the selected function. */
typedef uint64_t counter(const uint8_t *, uint64_t);
extern counter tuned_tokens, context_tokens, port_rs_tokens, port_cpp_tokens, lane_rs_tokens, lane_cpp_tokens;
static counter *const functions[] = {tuned_tokens, context_tokens, port_rs_tokens,
                                     port_cpp_tokens, lane_rs_tokens, lane_cpp_tokens};
typedef struct { uint32_t n; const uint8_t *start; } input;

static void check(int valid) {
    if (!valid) exit(2);
}
static unsigned number(const char *s, unsigned limit) {
    char *end;
    errno = 0;
    unsigned long n = strtoul(s, &end, 10);
    check(!errno && end != s && !*end && n <= limit);
    return (unsigned)n;
}
static uint64_t now(clockid_t clock) {
    struct timespec ts;
    check(clock_gettime(clock, &ts)==0);
    return (uint64_t)ts.tv_sec * UINT64_C(1000000000) + ts.tv_nsec;
}
static uint32_t word(void) {
    uint32_t n;
    check(fread(&n,sizeof(n),1,stdin)==1);
    return n;
}
static uint64_t sweep(counter *fn, const input *items, uint32_t n, unsigned passes) {
    uint64_t sum = 0;
    for (unsigned k = 0; k < passes; ++k)
        for (uint32_t i = 0; i < n; ++i)
            sum += fn(items[i].start,items[i].n);
    return sum;
}

int main(int argc,char **argv) {
    check(argc==4);
    unsigned cpu = number(argv[1], CPU_SETSIZE-1);
    unsigned id = number(argv[2], 5);
    unsigned passes = number(argv[3], 65536);
    cpu_set_t cpus;
    CPU_ZERO(&cpus);
    CPU_SET(cpu,&cpus);
    check(sched_setaffinity(0,sizeof(cpus),&cpus)==0 && sched_getcpu()==(int)cpu);
    uint32_t n = word();
    check(n && n<=8192);
    input *items = calloc(n,sizeof(*items));
    uint8_t *arena = malloc(1u<<20);
    check(items && arena);
    size_t bytes = 0;
    uint64_t expected = 0;
    for (uint32_t i = 0; i < n; ++i) {
        uint32_t size = word(), count = word();
        check(size && count<=size && size<=(1u<<20)-bytes);
        check(fread(arena+bytes,1,size,stdin)==size);
        items[i].n = size;
        items[i].start = arena+bytes;
        expected += count;
        bytes += size;
    }
    check(getchar()==EOF && !ferror(stdin));
    uint64_t start = now(CLOCK_MONOTONIC_RAW);
    uint64_t first = sweep(functions[id],items,n,1);
    uint64_t once = now(CLOCK_MONOTONIC_RAW)-start;
    check(first==expected);
    uint64_t t0 = now(CLOCK_THREAD_CPUTIME_ID);
    start = now(CLOCK_MONOTONIC_RAW);
    uint64_t count = sweep(functions[id],items,n,passes);
    uint64_t elapsed = now(CLOCK_MONOTONIC_RAW)-start;
    uint64_t active = now(CLOCK_THREAD_CPUTIME_ID)-t0;
    check(sched_getcpu()==(int)cpu && count==expected*passes);
    printf("%d %u %u %u %u %zu %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 "\n",
           getpid(),cpu,id,n,passes,bytes,first,once,elapsed,active);
    free(arena);
    free(items);
    return 0;
}
