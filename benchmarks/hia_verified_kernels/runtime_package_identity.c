/* Same-affinity observation of the host-native ISA ceiling and runtime.
 * It loads the exact supplied libraries solely for an untimed observation.
 * Full file bytes and original process ownership are checked by the caller.
 * This probe does not grant exclusive CPU or hardware/ISA proof.
 */
#define _GNU_SOURCE
#include <cpuid.h>
#include <dlfcn.h>
#include <gnu/libc-version.h>
#include <inttypes.h>
#include <link.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static int quoted(const char *value) {
    if (putchar('"') == EOF) return 0;
    for (const unsigned char *p = (const unsigned char *)value; *p; ++p) {
        if (*p < 32 || *p > 126) return 0;
        if ((*p == '"' || *p == '\\') && putchar('\\') == EOF) return 0;
        if (putchar(*p) == EOF) return 0;
    }
    return putchar('"') != EOF;
}

int main(int argc, char **argv) {
    if (argc < 1 || argc > 65) return 2;
    cpu_set_t admitted, after;
    CPU_ZERO(&admitted);
    if (sched_getaffinity(0, sizeof(admitted), &admitted) || CPU_COUNT(&admitted) != 1) return 3;
    int cpu = sched_getcpu();
    if (cpu < 0 || !CPU_ISSET(cpu, &admitted)) return 4;
    unsigned int eax = 0, ebx = 0, ecx = 0, edx = 0, one_ecx = 0, seven_ebx = 0;
    unsigned int maximum = __get_cpuid_max(0, NULL);
    uint64_t xcr0 = 0;
    if (maximum >= 1) {
        __cpuid_count(1, 0, eax, ebx, ecx, edx);
        one_ecx = ecx;
        if ((ecx & (1u << 27)) && (ecx & (1u << 26))) {
            unsigned int low, high;
            __asm__ volatile ("xgetbv" : "=a"(low), "=d"(high) : "c"(0));
            xcr0 = ((uint64_t)high << 32) | low;
        }
    }
    if (maximum >= 7) {
        __cpuid_count(7, 0, eax, ebx, ecx, edx);
        seven_ebx = ebx;
    }
    void *handles[64] = {0};
    for (int i = 1; i < argc; ++i) {
        if (argv[i][0] != '/') return 5;
        handles[i - 1] = dlopen(argv[i], RTLD_NOW | RTLD_LOCAL);
        if (!handles[i - 1]) { fprintf(stderr, "%s\n", dlerror()); return 6; }
    }
    void *address = dlsym(RTLD_DEFAULT, "memcpy");
    Dl_info info;
    if (!address || !dladdr(address, &info) || !info.dli_fname || !info.dli_fbase) return 7;
    printf("{\"schema\":\"hepta.hia.kernel-package-runtime.v1\",\"affinity\":[%d],"
           "\"cpuid\":[{\"cpu\":%d,\"max_leaf\":%u,\"ecx\":%u,\"xcr0\":%" PRIu64
           ",\"ebx\":%u}],\"glibc_version\":", cpu, cpu, maximum, one_ecx, xcr0, seven_ebx);
    if (!quoted(gnu_get_libc_version())) return 8;
    fputs(",\"memcpy_path\":", stdout);
    if (!quoted(info.dli_fname)) return 8;
    printf(",\"memcpy_ifunc_offset\":%" PRIuPTR ",\"libraries\":[",
           (uintptr_t)address - (uintptr_t)info.dli_fbase);
    for (int i = 1; i < argc; ++i) {
        if (i != 1) putchar(',');
        if (!quoted(argv[i])) return 8;
    }
    fputs("]}\n---ORIGINAL-PROCESS-MAPS---\n", stdout);
    FILE *maps = fopen("/proc/self/maps", "rb");
    if (!maps) return 9;
    unsigned char buffer[4096];
    size_t total = 0, count;
    while ((count = fread(buffer, 1, sizeof(buffer), maps)) != 0) {
        total += count;
        if (total > 1048576 || fwrite(buffer, 1, count, stdout) != count) return 10;
    }
    if (ferror(maps) || fclose(maps) || fflush(stdout)) return 11;
    CPU_ZERO(&after);
    if (sched_getaffinity(0, sizeof(after), &after) || !CPU_EQUAL(&admitted, &after)
        || sched_getcpu() != cpu) return 12;
    for (int i = argc - 1; i >= 1; --i) if (dlclose(handles[i - 1])) return 13;
    return 0;
}
