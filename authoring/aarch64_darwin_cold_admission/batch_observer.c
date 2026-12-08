#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>

/* Independent bounded borrowed-buffer observer. It neither parses HIA nor
 * implements any receipt rule. The linked entry bytes are emitted by HIA. */
extern uint64_t hia_entry(const void *, uint64_t, void *, uint64_t, void *, uint64_t);
#define GUARD 32U
#define MAX_INPUT 8192U
#define MAX_BUFFER (1U << 20)
#define MAX_CASES 256U

static void fail(const char *message) {
    fprintf(stderr, "%s: %s\n", message, strerror(errno));
    exit(2);
}
static void read_exact(void *p, size_t n) {
    if (fread(p, 1, n, stdin) != n) fail("complete packet read");
}
static void write_exact(const void *p, size_t n) {
    if (fwrite(p, 1, n, stdout) != n) fail("complete observation write");
}
static uint64_t read_word(void) {
    unsigned char p[8]; read_exact(p, 8);
    uint64_t value = 0;
    for (unsigned i = 0; i < 8; ++i) value |= (uint64_t)p[i] << (i * 8);
    return value;
}
static void write_word(uint64_t value) {
    unsigned char p[8];
    for (unsigned i = 0; i < 8; ++i) p[i] = (unsigned char)(value >> (i * 8));
    write_exact(p, 8);
}
static void limit(int kind, rlim_t value) {
    struct rlimit wanted = {value, value}, actual;
    if (setrlimit(kind, &wanted) || getrlimit(kind, &actual) ||
        actual.rlim_cur != value || actual.rlim_max != value)
        fail("resource limit readback");
}
static int filled(const unsigned char *p, size_t n, unsigned char value) {
    for (size_t i = 0; i < n; ++i) if (p[i] != value) return 0;
    return 1;
}
int main(int argc, char **argv) {
    (void)argv;
    if (argc != 1) fail("no observer arguments accepted");
    limit(RLIMIT_CPU, 10); limit(RLIMIT_FSIZE, 16U << 20);
    limit(RLIMIT_NOFILE, 32); limit(RLIMIT_CORE, 0);
    unsigned char magic[8]; read_exact(magic, 8);
    if (memcmp(magic, "HIDCAT01", 8)) fail("packet magic");
    uint64_t count = read_word();
    if (!count || count > MAX_CASES) fail("packet count");
    write_exact("HIDCAO01", 8); write_word(count);
    int intact = 1;
    for (uint64_t index = 0; index < count; ++index) {
        uint64_t size = read_word(), capacity = read_word(), workspace_size = read_word();
        if (size > MAX_INPUT || capacity > MAX_BUFFER || workspace_size > MAX_BUFFER)
            fail("bounded extent");
        unsigned char *source = malloc((size_t)size + 2 * GUARD);
        unsigned char *saved = malloc(size ? (size_t)size : 1);
        unsigned char *output = malloc((size_t)capacity + 2 * GUARD);
        unsigned char *workspace = malloc((size_t)workspace_size + 2 * GUARD);
        if (!source || !saved || !output || !workspace) fail("bounded allocation");
        memset(source, 0x6d, (size_t)size + 2 * GUARD);
        memset(output, 0xa5, (size_t)capacity + 2 * GUARD);
        memset(workspace, 0x39, (size_t)workspace_size + 2 * GUARD);
        memset(workspace + GUARD, 0, (size_t)workspace_size);
        read_exact(source + GUARD, (size_t)size);
        memcpy(saved, source + GUARD, (size_t)size);
        uint64_t result = hia_entry(source + GUARD, size, output + GUARD, capacity,
                                    workspace + GUARD, workspace_size);
        int same_source = memcmp(saved, source + GUARD, (size_t)size) == 0;
        int same_workspace = filled(workspace + GUARD, (size_t)workspace_size, 0);
        int guards = filled(source, GUARD, 0x6d) &&
            filled(source + GUARD + size, GUARD, 0x6d) &&
            filled(output, GUARD, 0xa5) && filled(output + GUARD + capacity, GUARD, 0xa5) &&
            filled(workspace, GUARD, 0x39) && filled(workspace + GUARD + workspace_size, GUARD, 0x39);
        write_word(result); write_word((uint64_t)same_source);
        write_word((uint64_t)guards); write_word((uint64_t)same_workspace);
        write_word(capacity); write_word(workspace_size);
        write_exact(output + GUARD, (size_t)capacity);
        write_exact(workspace + GUARD, (size_t)workspace_size);
        intact = intact && same_source && guards;
        free(source); free(saved); free(output); free(workspace);
    }
    if (fgetc(stdin) != EOF) fail("trailing packet byte");
    if (fflush(stdout)) fail("complete observation flush");
    return intact ? 0 : 3;
}
