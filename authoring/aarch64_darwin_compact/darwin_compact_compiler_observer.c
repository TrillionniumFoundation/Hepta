#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/stat.h>

/* This observer only calls the linked HIA entry. It has no machine encoder,
 * HIA parser, compiler, or object-file writer. */
extern uint64_t hia_entry(const void *, uint64_t, void *, uint64_t, void *, uint64_t);

#define MAX_BYTES (UINT64_C(1) << 20)
#define SOURCE_BYTES (UINT64_C(1) << 20)
#define GUARD 32U

static void fail(const char *message) {
    fprintf(stderr, "%s: %s\n", message, strerror(errno));
    exit(2);
}

static uint64_t extent(const char *text, uint64_t maximum) {
    if (*text == '\0') fail("empty extent");
    uint64_t value = 0;
    for (const unsigned char *p = (const unsigned char *)text; *p; ++p) {
        if (*p < '0' || *p > '9' || value > (maximum - (*p - '0')) / 10)
            fail("noncanonical extent");
        value = value * 10 + (*p - '0');
    }
    if (value > maximum || (text[0] == '0' && text[1])) fail("extent bound");
    return value;
}

static void limit(int kind, rlim_t value) {
    struct rlimit requested = {value, value}, observed;
    if (setrlimit(kind, &requested) || getrlimit(kind, &observed) ||
        observed.rlim_cur != value || observed.rlim_max != value)
        fail("resource limit readback");
}

static int filled(const unsigned char *p, size_t count, unsigned char value) {
    for (size_t i = 0; i < count; ++i) if (p[i] != value) return 0;
    return 1;
}

int main(int argc, char **argv) {
    if (argc != 6) fail("five explicit compiler observation arguments required");
    uint64_t capacity = extent(argv[3], MAX_BYTES);
    uint64_t workspace_size = extent(argv[4], UINT64_C(1) << 20);
    limit(RLIMIT_CPU, 10); limit(RLIMIT_FSIZE, 16U << 20);
    limit(RLIMIT_NOFILE, 32); limit(RLIMIT_CORE, 0);
    /* Darwin's virtual-address limit is not equated with the Linux observer.
     * Every allocation below has its own explicit byte bound. */
    FILE *input = fopen(argv[1], "rb");
    if (!input) fail("open input");
    struct stat st;
    if (fstat(fileno(input), &st) || !S_ISREG(st.st_mode) || st.st_size < 0 ||
        (uint64_t)st.st_size > SOURCE_BYTES) fail("compiler source extent");
    size_t size = (size_t)st.st_size;
    unsigned char *source = malloc(size + 2 * GUARD);
    unsigned char *saved = malloc(size ? size : 1);
    unsigned char *output = malloc((size_t)capacity + 2 * GUARD);
    unsigned char *workspace = malloc((size_t)workspace_size + 2 * GUARD);
    if (!source || !saved || !output || !workspace) fail("bounded allocation");
    memset(source, 0x6d, size + 2 * GUARD);
    memset(output, 0xa5, (size_t)capacity + 2 * GUARD);
    memset(workspace, 0x39, (size_t)workspace_size + 2 * GUARD);
    memset(workspace + GUARD, 0, (size_t)workspace_size);
    if (fread(source + GUARD, 1, size, input) != size || fgetc(input) != EOF)
        fail("complete input read");
    if (fclose(input)) fail("close input");
    memcpy(saved, source + GUARD, size);
    uint64_t result = hia_entry(source + GUARD, size, output + GUARD, capacity,
                                workspace + GUARD, workspace_size);
    int source_unchanged = memcmp(saved, source + GUARD, size) == 0;
    int workspace_unchanged = filled(workspace + GUARD, (size_t)workspace_size, 0);
    int guards = filled(source, GUARD, 0x6d) && filled(source + GUARD + size, GUARD, 0x6d)
        && filled(output, GUARD, 0xa5) && filled(output + GUARD + capacity, GUARD, 0xa5)
        && filled(workspace, GUARD, 0x39) && filled(workspace + GUARD + workspace_size, GUARD, 0x39);
    FILE *destination = fopen(argv[2], "wbx");
    if (!destination || fwrite(output + GUARD, 1, (size_t)capacity, destination) != capacity ||
        fclose(destination)) fail("complete exclusive output write");
    FILE *work_destination = fopen(argv[5], "wbx");
    if (!work_destination || fwrite(workspace + GUARD, 1, (size_t)workspace_size, work_destination) != workspace_size ||
        fclose(work_destination)) fail("complete exclusive workspace write");
    printf("{\"profile\":\"hepta.hia.aarch64-darwin-compact-compiler-observer.v1\",\"return_u64\":%" PRIu64 ",\"source_unchanged\":%s,"
           "\"workspace_unchanged\":%s,\"boundary_canaries_unchanged\":%s,"
           "\"cpu_seconds\":10,\"file_bytes\":16777216,\"descriptors\":32,"
           "\"core_bytes\":0,\"darwin_address_limit_claimed\":false}\n", result,
           source_unchanged ? "true" : "false", workspace_unchanged ? "true" : "false",
           guards ? "true" : "false");
    free(source); free(saved); free(output); free(workspace);
    /* Compiler scratch is mutable; retain every workspace byte separately. */
    return source_unchanged && guards ? 0 : 3;
}
