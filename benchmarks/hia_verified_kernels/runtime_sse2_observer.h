/* Untimed same-process observations around the unchanged v6/v7 driver.
 * No replacement memcpy is supplied. Ordinary glibc selects its own SSE2
 * or REP MOVSB implementation under the preregistered feature ceiling.
 * This is software identity evidence, not a proof of the CPU or libc.
 */
#ifndef HIA_RUNTIME_SSE2_OBSERVER_H
#define HIA_RUNTIME_SSE2_OBSERVER_H
#define _GNU_SOURCE
#include <cpuid.h>
#include <dlfcn.h>
#include <elf.h>
#include <gnu/libc-version.h>
#include <inttypes.h>
#include <link.h>
#include <sched.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/platform/x86.h>

#define HIA_SSE2_TUNABLES "glibc.cpu.hwcaps=-AVX,-AVX2,-AVX512F,-AVX512VL,-AVX512BW,-AVX512DQ,-AVX512CD,-AVX512ER,-AVX512PF,-AVX_Fast_Unaligned_Load,-SSSE3,-SSE4_1,-SSE4_2,-FMA,-FMA4,-BMI1,-BMI2,-LZCNT,-MOVBE,-POPCNT,-RTM"

/* The pinned glibc source declares this three-member private query ABI.
 * Its symbol must exist in the actual same libc as the resolved functions.
 * An absent or inconsistent implementation is a closed refusal.
 */
struct hia_ifunc_impl { const char *name; void (*fn)(void); bool usable; };
typedef size_t (*hia_ifunc_list)(const char *, struct hia_ifunc_impl *, size_t);
static void *hia_measured_handle;
static void *hia_measured_address;
static const char *hia_measured_symbol;
static unsigned hia_before_count, hia_after_count;
static int hia_observation_error;

static int hia_quoted(const char *s) {
    if (!s || putchar('"') == EOF) return 0;
    for (const unsigned char *p = (const unsigned char *)s; *p; ++p) {
        if (*p < 32 || *p > 126) return 0;
        if ((*p == '"' || *p == '\\') && putchar('\\') == EOF) return 0;
        if (putchar(*p) == EOF) return 0;
    }
    return putchar('"') != EOF;
}

static int hia_ifunc_name_allowed(const char *symbol, const char *name) {
    char candidate[96];
    const char *suffix[] = {"_erms", "_sse2_unaligned", "_sse2_unaligned_erms"};
    for (size_t i = 0; i < 3; ++i) {
        int n = snprintf(candidate, sizeof(candidate), "__%s%s", symbol, suffix[i]);
        if (n > 0 && (size_t)n < sizeof(candidate) && strcmp(name, candidate) == 0) return 1;
    }
    return 0;
}

static int hia_memory_function(const char *name, hia_ifunc_list list, const Dl_info *api) {
    void *address = dlsym(RTLD_DEFAULT, name);
    Dl_info info;
    if (!address || !dladdr(address, &info) || info.dli_fbase != api->dli_fbase
        || !info.dli_fname || strcmp(info.dli_fname, api->dli_fname)) return 0;
    struct hia_ifunc_impl entries[64] = {{0}};
    size_t count = list(name, entries, 64), matched = 0;
    if (!count || count >= 64) return 0;
    fputs("{\"symbol\":", stdout);
    if (!hia_quoted(name)) return 0;
    printf(",\"address\":%" PRIuPTR ",\"base\":%" PRIuPTR ",\"offset\":%" PRIuPTR ",\"path\":",
           (uintptr_t)address, (uintptr_t)info.dli_fbase,
           (uintptr_t)address - (uintptr_t)info.dli_fbase);
    if (!hia_quoted(info.dli_fname)) return 0;
    fputs(",\"implementations\":[", stdout);
    for (size_t i = 0; i < count; ++i) {
        Dl_info member;
        if (!entries[i].name || !entries[i].fn || !dladdr((void *)entries[i].fn, &member)
            || member.dli_fbase != info.dli_fbase) return 0;
        if ((void *)entries[i].fn == address) {
            if (!entries[i].usable || !hia_ifunc_name_allowed(name, entries[i].name)) return 0;
            ++matched;
        }
        if (i) putchar(',');
        fputs("{\"name\":", stdout);
        if (!hia_quoted(entries[i].name)) return 0;
        printf(",\"offset\":%" PRIuPTR ",\"usable\":%s}",
               (uintptr_t)entries[i].fn - (uintptr_t)info.dli_fbase,
               entries[i].usable ? "true" : "false");
    }
    fputs("]}", stdout);
    return matched != 0;
}

static int hia_memory_relocations(void *handle) {
    struct link_map *map = NULL;
    if (dlinfo(handle, RTLD_DI_LINKMAP, &map) || !map || !map->l_ld) return 0;
    const ElfW(Sym) *symbols = NULL;
    const char *strings = NULL;
    size_t string_bytes = 0, rela_bytes = 0, jump_bytes = 0;
    const ElfW(Rela) *rela = NULL, *jump = NULL;
    ElfW(Sxword) plt_type = 0;
    size_t tags = 0;
    for (const ElfW(Dyn) *d = map->l_ld; d->d_tag != DT_NULL; ++d) {
        if (++tags > 4096) return 0;
        switch (d->d_tag) {
        case DT_SYMTAB: symbols = (const ElfW(Sym) *)d->d_un.d_ptr; break;
        case DT_STRTAB: strings = (const char *)d->d_un.d_ptr; break;
        case DT_STRSZ: string_bytes = d->d_un.d_val; break;
        case DT_RELA: rela = (const ElfW(Rela) *)d->d_un.d_ptr; break;
        case DT_RELASZ: rela_bytes = d->d_un.d_val; break;
        case DT_JMPREL: jump = (const ElfW(Rela) *)d->d_un.d_ptr; break;
        case DT_PLTRELSZ: jump_bytes = d->d_un.d_val; break;
        case DT_PLTREL: plt_type = d->d_un.d_val; break;
        }
    }
    if (!symbols || !strings || !string_bytes || string_bytes > (1u << 26)
        || (jump_bytes && plt_type != DT_RELA)
        || rela_bytes % sizeof(ElfW(Rela)) || jump_bytes % sizeof(ElfW(Rela))
        || rela_bytes > (1u << 24) || jump_bytes > (1u << 24)) return 0;
    const ElfW(Rela) *tables[2] = {rela, jump};
    size_t sizes[2] = {rela_bytes, jump_bytes}, written = 0;
    putchar('[');
    for (size_t t = 0; t < 2; ++t) {
        if (sizes[t] && !tables[t]) return 0;
        for (size_t i = 0; i < sizes[t] / sizeof(ElfW(Rela)); ++i) {
            const ElfW(Rela) *r = tables[t] + i;
            unsigned type = ELF64_R_TYPE(r->r_info);
            if (type != R_X86_64_GLOB_DAT && type != R_X86_64_JUMP_SLOT) continue;
            size_t symbol = ELF64_R_SYM(r->r_info), offset = symbols[symbol].st_name;
            if (offset >= string_bytes || !memchr(strings + offset, 0, string_bytes - offset)) return 0;
            const char *name = strings + offset;
            if (strcmp(name, "memcpy") && strcmp(name, "memmove")) continue;
            if (++written > 32) return 0;
            uintptr_t slot = (uintptr_t)map->l_addr + r->r_offset;
            uintptr_t value = *(const uintptr_t *)slot;
            if (value != (uintptr_t)dlsym(RTLD_DEFAULT, name)) return 0;
            if (written > 1) putchar(',');
            fputs("{\"symbol\":", stdout);
            if (!hia_quoted(name)) return 0;
            printf(",\"offset\":%" PRIu64 ",\"type\":%u,\"slot\":%" PRIuPTR
                   ",\"address\":%" PRIuPTR "}", (uint64_t)r->r_offset, type, slot, value);
        }
    }
    putchar(']');
    return 1;
}

static int hia_sse2_observe(const char *phase) {
    cpu_set_t cpus;
    CPU_ZERO(&cpus);
    int cpu = sched_getcpu();
    if (cpu < 0 || sched_getaffinity(0, sizeof(cpus), &cpus)
        || CPU_COUNT(&cpus) != 1 || !CPU_ISSET(cpu, &cpus)) return 0;
    const char *tunables = getenv("GLIBC_TUNABLES");
    if (!tunables || strcmp(tunables, HIA_SSE2_TUNABLES) || strcmp(gnu_get_libc_version(), "2.43")) return 0;
    if (!CPU_FEATURE_ACTIVE(SSE2)) return 0;
#define HIA_HIGH_FEATURES(X) X(AVX) X(AVX2) X(AVX512F) X(AVX512VL) X(AVX512BW) X(AVX512DQ) X(SSSE3) X(SSE4_1) X(SSE4_2) X(FMA) X(FMA4) X(BMI1) X(BMI2) X(LZCNT) X(MOVBE) X(POPCNT) X(RTM)
#define HIA_REJECT_ACTIVE(name) if (CPU_FEATURE_ACTIVE(name)) return 0;
    HIA_HIGH_FEATURES(HIA_REJECT_ACTIVE)
#undef HIA_REJECT_ACTIVE
    hia_ifunc_list list = (hia_ifunc_list)dlsym(RTLD_DEFAULT, "__libc_ifunc_impl_list");
    Dl_info api, target;
    if (!list || !dladdr((void *)list, &api) || !api.dli_fname || !api.dli_fbase
        || !dladdr(hia_measured_address, &target) || !target.dli_fname || !target.dli_fbase) return 0;
    printf("{\"record\":\"sse2-identity\",\"schema\":\"hepta.hia.kernel-sse2-process.v1\",\"phase\":");
    if (!hia_quoted(phase)) return 0;
    printf(",\"cpu\":%d,\"glibc_version\":", cpu);
    if (!hia_quoted(gnu_get_libc_version())) return 0;
    fputs(",\"tunables\":", stdout);
    if (!hia_quoted(tunables)) return 0;
    fputs(",\"active_features\":{\"SSE2\":true", stdout);
#define HIA_EMIT_FEATURE(name) printf(",\"" #name "\":%s", CPU_FEATURE_ACTIVE(name) ? "true" : "false");
    HIA_HIGH_FEATURES(HIA_EMIT_FEATURE)
#undef HIA_EMIT_FEATURE
#undef HIA_HIGH_FEATURES
    fputs("},\"ifunc_api\":{\"path\":", stdout);
    if (!hia_quoted(api.dli_fname)) return 0;
    printf(",\"base\":%" PRIuPTR ",\"offset\":%" PRIuPTR "},\"target\":{\"path\":",
           (uintptr_t)api.dli_fbase, (uintptr_t)list - (uintptr_t)api.dli_fbase);
    if (!hia_quoted(target.dli_fname)) return 0;
    fputs(",\"symbol\":", stdout);
    if (!hia_quoted(hia_measured_symbol)) return 0;
    printf(",\"base\":%" PRIuPTR ",\"offset\":%" PRIuPTR "},\"memory_functions\":[",
           (uintptr_t)target.dli_fbase, (uintptr_t)hia_measured_address - (uintptr_t)target.dli_fbase);
    if (!hia_memory_function("memcpy", list, &api)) return 0;
    putchar(',');
    if (!hia_memory_function("memmove", list, &api)) return 0;
    fputs("],\"memory_relocations\":", stdout);
    if (!hia_memory_relocations(hia_measured_handle)) return 0;
    fputs("}\n---SSE2-PROCESS-MAPS---\n", stdout);
    FILE *maps = fopen("/proc/self/maps", "rb");
    if (!maps) return 0;
    unsigned char block[4096];
    size_t total = 0, n;
    while ((n = fread(block, 1, sizeof(block), maps))) {
        total += n;
        if (total > 1048576 || fwrite(block, 1, n, stdout) != n) { fclose(maps); return 0; }
    }
    if (ferror(maps) || fclose(maps)) return 0;
    fputs("---END-SSE2-PROCESS-MAPS---\n", stdout);
    if (fflush(stdout) || sched_getcpu() != cpu) return 0;
    cpu_set_t after;
    CPU_ZERO(&after);
    return !sched_getaffinity(0, sizeof(after), &after) && CPU_EQUAL(&cpus, &after);
}

static void *hia_sse2_dlsym(void *handle, const char *name) {
    void *value = dlsym(handle, name);
    if (!value || hia_before_count || hia_after_count) { hia_observation_error = 1; return NULL; }
    hia_measured_handle = handle; hia_measured_address = value; hia_measured_symbol = name;
    if (!hia_sse2_observe("before")) { hia_observation_error = 1; return NULL; }
    hia_before_count = 1;
    return value;
}

static int hia_sse2_dlclose(void *handle) {
    if (handle != hia_measured_handle || hia_before_count != 1 || hia_after_count
        || !hia_sse2_observe("after")) { hia_observation_error = 1; return -1; }
    hia_after_count = 1;
    int rc = dlclose(handle);
    if (rc) hia_observation_error = 1;
    return rc;
}
#endif
