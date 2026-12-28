#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/openat2.h>
#include <openssl/sha.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>

#if !defined(__linux__) || !defined(__x86_64__)
#error This experiment requires Linux x86-64
#endif

enum kind { DATA, SOURCE, SEED, EXE };
static const struct asset {
    const char *name, *path, *sha;
    enum kind kind;
    size_t bytes;
} registry[] = {
#include "registry.inc"
};
enum { COUNT = sizeof registry / sizeof *registry, CAP = 2097152, MAX_CALLS = 207 };
#ifdef ISSUE
static const char *coordinator_id = "a2b38b0c3ea9760397ce9ad35d32b65f5b5746d3352aac82932dc01f17ae18ee";
static const char *object_id = "d44b1093672712eec331fdc5014218f8bbf6a627a95c9e5d7fb4c9a8803d3bad";
#endif
static unsigned char reply[CAP], request[CAP];
static unsigned call_number;

static void check(int ok, const char *why) {
    if (!ok) {
        fprintf(stderr, "HIA launch refused at call %u - %s\n", call_number, why);
        exit(2);
    }
}

static void hash(const void *data, size_t n, char out[65]) {
    static const char hex[] = "0123456789abcdef";
    unsigned char digest[32];
    check(SHA256(data, n, digest) != NULL, "SHA-256 unavailable");
    for (int i = 0; i < 32; ++i) {
        out[2*i] = hex[digest[i] >> 4];
        out[2*i+1] = hex[digest[i] & 15];
    }
    out[64] = 0;
}

static void identity(const void *data, size_t n, const char *expected) {
    char actual[65];
    hash(data, n, actual);
    check(strcmp(actual, expected) == 0, "unexpected byte identity");
}

static void transfer(int fd, unsigned char *data, size_t n, int writing) {
    while (n) {
        ssize_t amount = writing ? write(fd, data, n) : read(fd, data, n);
        if (amount < 0 && errno == EINTR) continue;
        check(amount > 0, "short transfer");
        data += amount;
        n -= (size_t)amount;
    }
}

static size_t load(const char *directory, const char *file, unsigned char *data, const char *pin, size_t expected) {
    struct stat before, after;
    char *path = NULL;
    struct open_how how = { .flags = O_RDONLY | O_NOFOLLOW | O_CLOEXEC | O_NONBLOCK,
                            .resolve = RESOLVE_NO_SYMLINKS };
    check(asprintf(&path, "%s%s%s", directory, *directory ? "/" : "", file) > 0,
          "cannot construct input path");
    char *absolute = realpath(path, NULL);
    check(absolute && !strcmp(absolute, path), "expected canonical absolute paths");
    free(absolute);
    int fd = (int)syscall(SYS_openat2, AT_FDCWD, path, &how, sizeof how);
    free(path);
    check(fd >= 0 && !fstat(fd, &before) && S_ISREG(before.st_mode) && before.st_nlink == 1 &&
          (before.st_uid == 0 || before.st_uid == getuid()) && !(before.st_mode & 022) &&
          before.st_size > 0 && before.st_size <= CAP && (size_t)before.st_size == expected, "invalid source or seed");
    size_t n = (size_t)before.st_size;
    transfer(fd, data, n, 0);
    unsigned char extra;
    check(read(fd, &extra, 1) == 0 && !fstat(fd, &after) && before.st_size == after.st_size &&
          before.st_ctim.tv_sec == after.st_ctim.tv_sec &&
          before.st_ctim.tv_nsec == after.st_ctim.tv_nsec, "input changed");
    check(!close(fd), "input close");
    identity(data, n, pin);
    return n;
}

static size_t seal(int fd, size_t limit) {
    const int seals = F_SEAL_WRITE | F_SEAL_GROW | F_SEAL_SHRINK | F_SEAL_SEAL;
    off_t end = lseek(fd, 0, SEEK_END);
    check(end >= 0 && (size_t)end <= limit && !lseek(fd, 0, SEEK_SET) &&
          !fcntl(fd, F_ADD_SEALS, seals) && fcntl(fd, F_GET_SEALS) == seals, "memfd sealing");
    return (size_t)end;
}

static size_t invoke(unsigned char *image, size_t bytes, const char *pin, size_t size, int refusal) {
    int fd[4];
    check(bytes > 176 && bytes <= CAP && size && size <= CAP &&
          !memcmp(image, "\177ELF\002\001\001", 7), "invalid executable or request");
    identity(image, bytes, pin);
    for (unsigned i = 0; i < 4; ++i) {
        fd[i] = memfd_create("hia-qualification", MFD_CLOEXEC | MFD_ALLOW_SEALING);
        check(fd[i] > 2, "memfd creation");
    }
    transfer(fd[0], image, bytes, 1);
    transfer(fd[1], request, size, 1);
    check(seal(fd[0], bytes) == bytes && seal(fd[1], size) == size, "sealed length");
    pid_t pid = fork();
    check(pid >= 0, "fork failed");
    if (!pid) {
        char *const argv[] = {"hia", NULL};
        char *const envp[] = {"LC_ALL=C.UTF-8", "TZ=UTC", NULL};
        struct rlimit cap = {CAP, CAP};
        alarm(10);
        for (int i = 0; i < 3; ++i) if (dup2(fd[i+1], i) < 0) _exit(125);
        if (prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) || setrlimit(RLIMIT_FSIZE, &cap) ||
            close_range(3, ~0U, CLOSE_RANGE_CLOEXEC)) _exit(125);
        fexecve(fd[0], argv, envp);
        _exit(126);
    }
    int status;
    pid_t got;
    do { got = waitpid(pid, &status, 0); } while (got < 0 && errno == EINTR);
    check(got == pid && WIFEXITED(status) && WEXITSTATUS(status) == (refusal ? 2 : 0),
          "unexpected native status");
    size_t result = seal(fd[2], CAP);
    check(seal(fd[3], 0) == 0 && (refusal ? !result : result > 0), "unexpected response");
    transfer(fd[2], reply, result, 0);
    for (unsigned i = 0; i < 4; ++i) check(!close(fd[i]), "descriptor close");
    return result;
}

#ifdef ISSUE
/* The only object that can be emitted here is the pinned HIA coordinator. */
int main(int argc, char **argv) {
    static unsigned char seed[CAP];
    check(argc == 4 && !strcmp(argv[1], "--approve-compiler-selftest"), "approval required");
    size_t bytes = load("", argv[2], seed, registry[1].sha, registry[1].bytes);
    size_t n = load(argv[3], "coordinator.hepta", request, coordinator_id, 49909);
    size_t produced = invoke(seed, bytes, registry[1].sha, n, 0);
    identity(reply, produced, object_id);
    transfer(1, reply, produced, 1);
    return 0;
}
#else
/* Compiled by the retained HIA seed and linked before the host starts. */
extern uint32_t f0(const unsigned char *, size_t, unsigned char *, size_t, uint64_t *, size_t);
struct span { uint64_t offset, size; };
static uint64_t state[4096];
static size_t arena_size;
static unsigned char *bank;
static struct span *index_table;

static unsigned char *slot(size_t i) {
    return bank + index_table[i].offset;
}

static uint32_t step(void) {
    check(!mprotect(bank, arena_size, PROT_READ), "bank read lock");
    uint32_t n = f0(bank, arena_size, request, sizeof request, state, sizeof state);
    check(!mprotect(bank, arena_size, PROT_READ | PROT_WRITE), "bank result write access");
    return n;
}

int main(int argc, char **argv) {
    check(argc == 5 && !strcmp(argv[1], "--approve-compiler-selftest"), "approval required");
    int reverse = !strcmp(argv[4], "reverse");
    check(reverse || !strcmp(argv[4], "forward"), "unknown arena layout");
    size_t cursor = COUNT * sizeof(*index_table);
    arena_size = cursor;
    for (size_t i = 1; i < COUNT; ++i) {
        check(registry[i].bytes > 0 && registry[i].bytes <= CAP, "bad slot extent");
        arena_size += registry[i].bytes + 16;
    }
    bank = mmap(NULL, arena_size, PROT_READ | PROT_WRITE, MAP_ANONYMOUS | MAP_PRIVATE, -1, 0);
    check(bank != MAP_FAILED, "arena allocation");
    index_table = (struct span *)bank;
    for (size_t j = 1; j < COUNT; ++j) {
        size_t i = reverse ? COUNT-j : j;
        index_table[i].offset = cursor;
        cursor += registry[i].bytes + 16;
        const struct asset *item = &registry[i];
        if (item->kind == SEED) index_table[i].size = load("", argv[3], slot(i), item->sha, item->bytes);
        if (item->kind == SOURCE) index_table[i].size = load(argv[2], item->path, slot(i), item->sha, item->bytes);
    }
    check(cursor == arena_size, "arena extent");
    unsigned denied = 0;
    for (;;) {
        uint32_t size = step();
        if (!size) break;
        ++call_number;
        size_t tool = state[2], target = state[3];
        check(call_number <= MAX_CALLS && state[0] == call_number &&
              size <= CAP && tool > 0 && tool < COUNT && target < COUNT, "invalid HIA command");
        check((registry[tool].kind == SEED || registry[tool].kind == EXE) &&
              (registry[target].kind == DATA || registry[target].kind == EXE), "invalid slot role");
        char input_id[65], output_id[65];
        hash(request, size, input_id);
        size_t n = invoke(slot(tool), index_table[tool].size, registry[tool].sha, size, target == 0);
        hash(reply, n, output_id);
        if (target) {
            check(n == registry[target].bytes && !strcmp(output_id, registry[target].sha), registry[target].name);
            if (index_table[target].size)
                check(index_table[target].size == n && !memcmp(slot(target), reply, n), "unstable result");
            memcpy(slot(target), reply, n);
            index_table[target].size = n;
        } else ++denied;
        printf("%u %s %s %u %zu %s\n", call_number, registry[tool].sha, input_id,
               target ? 0 : 2, n, output_id);
    }
    check(call_number == MAX_CALLS && state[1] == call_number && denied == 41, "missing checks");
    for (size_t i = 1; i < COUNT; ++i)
        identity(slot(i), index_table[i].size, registry[i].sha);
    check(!fflush(stdout) && !munmap(bank, arena_size), "final output");
    return 0;
}
#endif
