/* Independent Linux x86-64 caller for the original borrowed read and update examples. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <unistd.h>

typedef uint64_t (*entry)(const unsigned char *, uint64_t, unsigned char *, uint64_t,
                          unsigned char *, uint64_t);
typedef struct {
    unsigned char input[256], output[7];
    uint64_t words[7];
} sample;

static unsigned normal, refused;
static void check(int ok, int line) {
    if (!ok) { fprintf(stderr, "borrowed ABI check at line %d\n", line); exit(1); }
}
#define REQUIRE(x) check((x), __LINE__)

static entry load_entry(const char *file) {
    void *h = dlopen(file, RTLD_NOW | RTLD_LOCAL);
    REQUIRE(h != NULL);
    entry fn = (entry)dlsym(h, "f0");
    REQUIRE(fn != NULL);
    return fn;
}

static uint64_t invoke(entry fn, sample *s, uint64_t in, uint64_t out, uint64_t bytes) {
    return fn(s->input, in, s->output, out, (unsigned char *)s->words, bytes);
}

/* Shared pages keep pre-trap side effects observable after the child exits. */
static void trap(entry fn, sample *s, uint64_t in, uint64_t out, uint64_t bytes) {
    sample before;
    memcpy(&before, s, sizeof before);
    pid_t pid = fork();
    REQUIRE(pid >= 0);
    if (pid == 0) {
        (void)invoke(fn, s, in, out, bytes);
        _exit(99);
    }
    int status = 0;
    REQUIRE(waitpid(pid, &status, 0) == pid);
    REQUIRE(WIFSIGNALED(status) && WTERMSIG(status) == SIGILL);
    REQUIRE(memcmp(&before, s, sizeof before) == 0);
    ++refused;
}

static void run(entry fn, sample *s, uint64_t in, uint64_t out, uint64_t bytes,
                unsigned expected, int updated) {
    sample after;
    memcpy(&after, s, sizeof after);
    if (updated) after.output[3] = (unsigned char)expected;
    REQUIRE(invoke(fn, s, in, out, bytes) == expected);
    REQUIRE(memcmp(&after, s, sizeof after) == 0);
    ++normal;
}

int main(int argc, char **argv) {
    REQUIRE(argc == 4);
    const struct rlimit no_dump = {0,0};
    REQUIRE(setrlimit(RLIMIT_CORE, &no_dump) == 0);
    entry reader = load_entry(argv[1]), update = load_entry(argv[2]), mixed = load_entry(argv[3]);
    sample *s = mmap(NULL, sizeof *s, PROT_READ|PROT_WRITE, MAP_SHARED|MAP_ANONYMOUS,-1,0);
    REQUIRE(s != MAP_FAILED);
    memset(s, 0, sizeof *s);
    memset(s->output, 0xa5, sizeof s->output);
    for (unsigned i = 0; i < 256; i++) s->input[i] = (unsigned char)(255-i);
    for (unsigned i = 0; i < 256; i++) {
        s->words[0] = i;
        run(reader, s, 256, 7, 8, 255-i, 0);
    }
    for (unsigned old = 0; old < 256; old++) {
        for (unsigned delta = 0; delta < 256; delta++) {
            s->words[0] = 3;
            s->words[1] = delta;
            s->output[3] = (unsigned char)old;
            s->words[2] = 0;
            run(update, s, 256, 7, 24, 0, 0);
            s->words[2] = 1;
            run(update, s, 256, 7, 24, (old + delta) & 255, 1);
        }
    }
    s->words[0] = 7;
    run(update,s,256,7,24,0,0);
    s->words[0] = UINT64_MAX;
    run(update,s,256,7,24,0,0);
    trap(reader,s,256,7,8);
    s->words[0] = 0;
    run(update,s,256,0,24,0,0);
    trap(reader,s,0,7,8);
    trap(reader,s,256,7,7);
    trap(reader,s,256,7,9);
    trap(update,s,256,7,23);
    trap(update,s,256,7,25);
    s->words[1] = 256;
    trap(update,s,256,7,24);
    s->words[1] = UINT64_MAX;
    trap(update,s,256,7,24);
    s->words[1] = 1;
    s->words[2] = 2;
    trap(update,s,256,7,24);
    s->words[2] = UINT64_MAX;
    trap(update,s,256,7,24);
    /* Includes two nonadjacent boolean positions in a six-argument frame. */
    s->words[0] = 1;
    s->words[1] = UINT64_MAX;
    s->words[2] = UINT32_MAX;
    s->words[3] = 255;
    s->words[4] = 0;
    s->words[5] = UINT64_MAX;
    run(mixed,s,256,7,48,UINT32_MAX,0);
    s->words[2] = UINT64_C(1)<<32;
    trap(mixed,s,256,7,48);
    s->words[2] = 4321;
    s->words[0] = 3;
    trap(mixed,s,256,7,48);
    s->words[0] = 1;
    s->words[4] = 3;
    trap(mixed,s,256,7,48);
    s->words[4] = 1;
    run(mixed,s,256,7,48,4321,0);
    trap(mixed,s,256,7,40);
    REQUIRE(munmap(s,sizeof *s) == 0);
    printf("normal=%u trapped_unchanged=%u\n", normal, refused);
    return 0;
}
