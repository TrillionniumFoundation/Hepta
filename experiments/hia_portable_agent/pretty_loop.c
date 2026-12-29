/* Secondary diagnostic only. Build against exactly the same render object used by the CLI arm. */
#define _GNU_SOURCE
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <time.h>

extern size_t render(const unsigned char *, size_t, unsigned char *, size_t);
static unsigned char input[262145];
static unsigned char output[1048576];

int main(void) {
    size_t n = fread(input, 1, sizeof input, stdin);
    if (!n || n == sizeof input || ferror(stdin)) return 3;
    size_t expected = render(input, n, output, sizeof output);
    if (!expected || expected > sizeof output) return 2;
    struct timespec a, b;
    int before = sched_getcpu();
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &a) != 0) return 4;
    for (unsigned i = 0; i < 32; ++i) {
        if (render(input, n, output, sizeof output) != expected) return 5;
    }
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &b) != 0) return 4;
    int after = sched_getcpu();
    int64_t elapsed = (b.tv_sec-a.tv_sec)*INT64_C(1000000000) + b.tv_nsec-a.tv_nsec;
    if (elapsed <= 0) return 6;
    if (printf("%lld %d %d\n", (long long)elapsed, before, after) < 0) return 3;
    if (fwrite(output, 1, expected, stdout) != expected || fflush(stdout)) return 3;
    return 0;
}
