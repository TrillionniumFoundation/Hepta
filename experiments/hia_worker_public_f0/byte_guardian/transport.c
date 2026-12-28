#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/openat2.h>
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
#error This test runs on Linux x86-64 only.
#endif

enum { CAP = 2097152, SLOTS = 255, SEALED = F_SEAL_WRITE|F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL };
enum { DATA, SOURCE, SEED, EXE };
enum { CATALOG, STEP, PACK, VERIFY, OBSERVE };
typedef unsigned char byte;

/* The same sealed descriptor checked by HIA becomes the next execution input. */
struct blob { int fd; size_t n; const byte *p; };
struct entry { uint64_t n, role; byte digest[32]; char name[32], path[96]; };
struct command { byte tool, target, sources[4], edit, finished; };
_Static_assert(sizeof(struct entry) == 176 && sizeof(struct command) == 8, "guardian ABI");

static unsigned step, denied;
static struct blob guardian, book, files[SLOTS];
static const struct entry *assets;
static byte wire[CAP], ready[256];

static void check(int ok, const char *reason) {
    if (!ok) {
        fprintf(stderr, "guardian refused at step %u - %s\n", step, reason);
        exit(2);
    }
}

static int temporary(void) {
    int fd = memfd_create("hia-replay", MFD_CLOEXEC | MFD_ALLOW_SEALING);
    check(fd > 2, "temporary descriptor");
    return fd;
}

static struct blob finish(int fd) {
    off_t n = lseek(fd, 0, SEEK_END);
    check(n >= 0 && n <= CAP && fcntl(fd, F_ADD_SEALS, SEALED) == 0 &&
          fcntl(fd, F_GET_SEALS) == SEALED, "sealing");
    const byte *p = n ? mmap(NULL, n, PROT_READ, MAP_SHARED, fd, 0) : NULL;
    check(p != MAP_FAILED, "mapping");
    return (struct blob){ fd, (size_t)n, p };
}

static struct blob seal(const byte *p, size_t n) {
    check(n > 0 && n <= CAP, "input extent");
    int fd = temporary();
    while (n) {
        ssize_t k = write(fd, p, n);
        if (k < 0 && errno == EINTR) continue;
        check(k > 0, "short write");
        p += k;
        n -= (size_t)k;
    }
    return finish(fd);
}

static void drop(struct blob b) {
    check((!b.n || !munmap((void *)b.p, b.n)) && !close(b.fd), "descriptor close");
}

static struct blob load(const char *dir, const char *name) {
    char *path = NULL;
    check(asprintf(&path, "%s%s%s", dir, *dir ? "/" : "", name) > 0, "path");
    char *absolute = realpath(path, NULL);
    check(absolute && !strcmp(absolute, path), "canonical absolute path required");
    free(absolute);
    struct open_how how = { .flags = O_RDONLY|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK,
                            .resolve = RESOLVE_NO_SYMLINKS };
    int fd = (int)syscall(SYS_openat2, AT_FDCWD, path, &how, sizeof how);
    free(path);
    struct stat before, after;
    check(fd >= 0 && !fstat(fd, &before) && S_ISREG(before.st_mode) && before.st_nlink == 1 &&
          (before.st_uid == 0 || before.st_uid == getuid()) && !(before.st_mode & 022) &&
          before.st_size > 0 && before.st_size <= CAP, "input file");
    size_t n = 0;
    while (n < (size_t)before.st_size) {
        ssize_t k = read(fd, wire + n, (size_t)before.st_size - n);
        if (k < 0 && errno == EINTR) continue;
        check(k > 0, "short read");
        n += (size_t)k;
    }
    byte extra;
    check(read(fd, &extra, 1) == 0 && !fstat(fd, &after) && before.st_size == after.st_size &&
          before.st_ctim.tv_sec == after.st_ctim.tv_sec &&
          before.st_ctim.tv_nsec == after.st_ctim.tv_nsec && !close(fd), "input changed");
    return seal(wire, n);
}

static struct blob run(const struct blob *app, struct blob input, int refusal) {
    if (app) check(app->n > 176 && !memcmp(app->p, "\177ELF\002\001\001", 7), "ELF image required");
    check(input.n && lseek(input.fd, 0, SEEK_SET) == 0, "input rewind");
    int out = temporary(), err = temporary();
    pid_t pid = fork();
    check(pid >= 0, "fork");
    if (!pid) {
        char *const argv[] = {app ? "hia" : "sha256sum", NULL};
        char *const env[] = {"LC_ALL=C.UTF-8", "TZ=UTC", NULL};
        struct rlimit limit = { CAP, CAP };
        alarm(10);
        if (dup2(input.fd, 0) < 0 || dup2(out, 1) < 0 || dup2(err, 2) < 0 ||
            prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) || setrlimit(RLIMIT_FSIZE, &limit) ||
            close_range(3, ~0U, CLOSE_RANGE_CLOEXEC)) _exit(125);
        if (app) fexecve(app->fd, argv, env);
        else execve("/usr/bin/sha256sum", argv, env);
        _exit(126);
    }
    int status;
    pid_t got;
    do { got = waitpid(pid, &status, 0); } while (got < 0 && errno == EINTR);
    check(got == pid && WIFEXITED(status) && WEXITSTATUS(status) == (refusal ? 2 : 0),
          "unexpected child status");
    struct blob result = finish(out), errors = finish(err);
    check(!errors.n && (refusal ? !result.n : result.n > 0), "unexpected child output");
    drop(errors);
    return result;
}

/* Three external digest checks, all on sealed input, before the HIA trust handoff. */
static void root_check(struct blob file, const char *pin) {
    struct blob answer = run(NULL, file, 0);
    check(answer.n == 68 && !memcmp(answer.p, pin, 64) &&
          !memcmp(answer.p + 64, "  -\n", 4), "bootstrap identity");
    drop(answer);
}

static void permit(struct blob verifier, struct blob input, char role) {
    struct blob result = run(&verifier, input, 0);
    check(result.n == 1 && result.p[0] == (byte)role, "bootstrap role");
    drop(result);
}

static size_t frame(uint64_t command, uint64_t x, uint64_t y) {
    const uint64_t header[8] = { command, x, y };
    memcpy(wire, header, sizeof header);
    return sizeof header;
}

static void append(size_t *cursor, const void *p, size_t n) {
    check(n <= CAP - *cursor, "request capacity");
    if (n) memcpy(wire + *cursor, p, n);
    *cursor += n;
}

static struct blob ask(size_t size) {
    struct blob input = seal(wire, size);
    struct blob result = run(&guardian, input, 0);
    drop(input);
    return result;
}

static void bootstrap(const char *here, const char *root, const char *seed, const char *previous) {
    files[1] = load("", seed);
    root_check(files[1], "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60");
    struct blob first = load(here, "bootstrap.hepta");
    root_check(first, "e593e7e373217df25f8e1fbd9ab5f8cf75dd6e93bb5fc1873bcca0247bfb375d");
    struct blob verifier = run(&files[1], first, 0);
    root_check(verifier, "5074b9f9b603b37375673f0f305d22577a6dc52862dae29124e01864d4cabf8a");
    drop(first);
    struct blob raw = load(root, "examples/hia_bootstrap/core_admission_cli_packer.hepta");
    struct blob source = run(&verifier, raw, 0);
    check(source.n == 14258, "expected adapter source");
    struct blob adapter = run(&files[1], source, 0);
    permit(verifier, adapter, 'A');
    drop(raw);
    drop(source);
    struct blob text = load(here, "guardian.hepta");
    permit(verifier, text, 'S');
    struct blob flat = run(&files[1], text, 0);
    struct blob request = run(&verifier, flat, 0);
    check(request.n == flat.n + 16, "expected filter frame");
    guardian = run(&adapter, request, 0);
    permit(verifier, guardian, 'G');
    drop(text);
    drop(flat);
    drop(adapter);
    drop(request);
    struct blob manifest = load(previous, "evolve.inc");
    permit(verifier, manifest, 'R');
    size_t n = frame(CATALOG, 0, 0);
    append(&n, manifest.p, manifest.n);
    book = ask(n);
    permit(verifier, book, 'C');
    check(book.n == SLOTS * sizeof *assets, "catalog extent");
    assets = (const struct entry *)book.p;
    drop(manifest);
    drop(verifier);
}

static void identify(struct blob b, unsigned slot, char digest[65]) {
    size_t n = frame(slot ? VERIFY : OBSERVE, b.n, 0);
    if (slot) {
        check(b.n == assets[slot].n, "asset length");
        memcpy(wire + 32, assets[slot].digest, 32);
    }
    append(&n, b.p, b.n);
    struct blob hash = ask(n);
    check(hash.n == 64, "identity response");
    if (digest) {
        memcpy(digest, hash.p, 64);
        digest[64] = 0;
    }
    drop(hash);
}

static struct command next(void) {
    size_t n = frame(STEP, step, denied);
    append(&n, book.p, book.n);
    append(&n, ready, sizeof ready);
    if (ready[4]) append(&n, files[4].p, files[4].n);
    else { memset(wire + n, 0, 2233); n += 2233; }
    struct blob reply = ask(n);
    struct command cmd;
    check(reply.n == sizeof cmd, "decision length");
    memcpy(&cmd, reply.p, sizeof cmd);
    drop(reply);
    return cmd;
}

static struct blob packet(struct command cmd, unsigned reverse) {
    size_t n = frame(PACK, cmd.edit, reverse);
    for (unsigned i = 0; i < 4; ++i) {
        unsigned k = cmd.sources[i];
        check(k < SLOTS && (!k || ready[k]), "missing attachment");
        uint64_t bytes = files[k].n;
        append(&n, &bytes, sizeof bytes);
        append(&n, assets[k].digest, 32);
    }
    for (unsigned i = 0; i < 4; ++i) {
        struct blob file = files[cmd.sources[i]];
        append(&n, file.p, file.n);
    }
    return ask(n);
}

int main(int argc, char **argv) {
    check(argc == 7 && !strcmp(argv[1], "--approve-compiler-selftest"), "approval required");
    unsigned reverse = !strcmp(argv[6], "reverse");
    check(reverse || !strcmp(argv[6], "forward"), "layout");
    bootstrap(argv[4], argv[2], argv[3], argv[5]);
    for (unsigned i = 1; i < SLOTS; ++i) {
        const struct entry *entry = &assets[i];
        if (entry->role == SOURCE) {
            int local = entry->path[0] == '@';
            files[i] = load(local ? argv[5] : argv[2], entry->path + local);
        } else if (entry->role != SEED) continue;
        identify(files[i], i, NULL);
        ready[i] = 1;
    }
    for (;;) {
        struct command cmd = next();
        if (cmd.finished) break;
        unsigned tool = cmd.tool, target = cmd.target;
        check(++step <= 321 && tool < SLOTS && target < SLOTS && ready[tool] &&
              (assets[tool].role == SEED || assets[tool].role == EXE) &&
              (assets[target].role == DATA || assets[target].role == EXE), "execution role");
        struct blob input = packet(cmd, reverse);
        char request_hash[65], output_hash[65];
        identify(input, 0, request_hash);
        struct blob result = run(files + tool, input, !target);
        drop(input);
        identify(result, target, output_hash);
        if (target) {
            if (ready[target]) {
                check(files[target].n == result.n && !memcmp(files[target].p, result.p, result.n),
                      "unstable regeneration");
                drop(files[target]);
            }
            files[target] = result;
            ready[target] = 1;
        } else {
            ++denied;
            drop(result);
        }
        printf("%03u %s %s %u %zu %s %s\n", step, assets[tool].name, assets[target].name,
               target ? 0 : 2, result.n, output_hash, request_hash);
    }
    check(step == 321 && denied == 50 && !fflush(stdout), "completion");
    for (size_t i = 1; i < SLOTS; ++i) if (ready[i]) drop(files[i]);
    drop(book);
    drop(guardian);
    return 0;
}
