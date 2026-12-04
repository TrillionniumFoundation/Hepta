/* Untimed scalar preflight from the original public driver: 257 calls.
 * This component reports observations, not performance or machine proofs.
 */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <inttypes.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>

typedef uint64_t (*scalar_fn)(uint64_t, uint64_t, uint64_t);

int main(int argc, char **argv) {
    if (argc != 3) return 2;
    cpu_set_t initial, terminal;
    CPU_ZERO(&initial);
    CPU_ZERO(&terminal);
    if (sched_getaffinity(0, sizeof(initial), &initial) || CPU_COUNT(&initial) != 1) return 3;
    int cpu = 0;
    while (cpu < CPU_SETSIZE && !CPU_ISSET(cpu, &initial)) ++cpu;
    void *library = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
    if (!library) {
        const char *error = dlerror();
        if (error) fprintf(stderr, "%s\n", error);
        return 4;
    }
    dlerror();
    void *symbol = dlsym(library, argv[2]);
    const char *error = dlerror();
    if (error || !symbol) {
        if (error) fprintf(stderr, "%s\n", error);
        dlclose(library);
        return 5;
    }
    scalar_fn function = (scalar_fn)symbol;
    const uint64_t seed = UINT64_C(0x123456789abcdef);
    const uint64_t multiplier = UINT64_C(0x9e3779b97f4a7c15);
    uint64_t actual = seed, expected = seed, values[257];
    for (uint64_t i = 0; i < 257; ++i) {
        actual = function(actual, multiplier, i);
        expected = expected * multiplier + i;
        values[i] = actual;
        if (actual != expected) {
            fprintf(stderr, "original scalar preflight mismatch at %" PRIu64 "\n", i);
            dlclose(library);
            return 6;
        }
    }
    if (dlclose(library)) return 7;
    if (sched_getaffinity(0, sizeof(terminal), &terminal) ||
        !CPU_EQUAL(&initial, &terminal)) return 8;
    printf("{\"schema\":\"hepta.hia.scalar-untimed-preflight.v1\",\"cpu\":%d,"
           "\"calls\":257,\"timed_samples\":0,\"seed\":%" PRIu64
           ",\"multiplier\":%" PRIu64 ",\"values\":[", cpu, seed, multiplier);
    for (size_t i = 0; i < 257; ++i)
        printf("%s%" PRIu64, i ? "," : "", values[i]);
    printf("]}\n");
    return fflush(stdout) ? 9 : 0;
}
