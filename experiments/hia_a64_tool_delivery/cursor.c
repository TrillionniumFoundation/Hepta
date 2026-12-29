/* Native Linux ABI comparator for the original readbuf/mutbuf/mutbuf entries.
 * Only the four fixed HIA modules are linked. Input and output are byte streams.
 */
#define _GNU_SOURCE
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <time.h>
#include <unistd.h>

enum { CAP = 1048576, PAGE = 4096 };
typedef uint8_t byte;
typedef uint64_t word;
extern word f0(const byte *, word, byte *, word, byte *, word);
#define CHECK(c) do { if (!(c)) _exit(77); } while (0)

static byte *guarded(size_t n) {
    CHECK(n && n <= CAP);
    size_t area = (n + PAGE - 1) / PAGE * PAGE;
    byte *raw = mmap(NULL, area + 2 * PAGE, PROT_NONE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    CHECK(raw != MAP_FAILED && mprotect(raw + PAGE, area, PROT_READ | PROT_WRITE) == 0);
    return raw + PAGE + area - n;
}

static void send_bytes(int fd, const void *p, size_t n) {
    const byte *data = p;
    while (n) {
        ssize_t count = write(fd, data, n);
        CHECK(count > 0);
        data += count;
        n -= (size_t)count;
    }
}

static word now(void) {
    struct timespec ts;
    CHECK(clock_gettime(CLOCK_MONOTONIC, &ts) == 0);
    return (word)ts.tv_sec * 1000000000ULL + (word)ts.tv_nsec;
}

int main(int argc, char **argv) {
    struct rlimit limit = {0, 0};
    CHECK(setrlimit(RLIMIT_CORE, &limit) == 0 && sysconf(_SC_PAGESIZE) == PAGE);
    CHECK(getrlimit(RLIMIT_STACK, &limit) == 0 && limit.rlim_cur >= (8u << 20));
    int audit = argc > 1 && strcmp(argv[1], "--audit") == 0;
    if (argc != 1 + audit + (CURSOR != 0)) return 69;
    if (CURSOR && strcmp(argv[1 + audit], CURSOR_OPTION) != 0) return 69;
    word cap = CURSOR ? CURSOR : CAP;
    word scratch = CURSOR ? 8 : CAP;
    byte *s = guarded(CAP), *o = guarded(cap), *w = guarded(scratch);
    word length = 0;
    for (;;) {
        if (length == CAP) {
            byte extra;
            if (read(0, &extra, 1)) return 74;
            break;
        }
        ssize_t count = read(0, s + length, CAP - length);
        CHECK(count >= 0);
        if (!count) break;
        length += (word)count;
    }
    CHECK(mprotect(s, CAP, PROT_READ) == 0);
    memset(o, 0xa5, cap);
    memset(w, 0, scratch);
    if (audit) send_bytes(2, (void *)(uintptr_t)f0, TEXT_BYTES);
    word start = now();
    word status = f0(s, length, o, cap, w, scratch);
    word end = now();
    CHECK(end > start);
    if (audit) {
        word unchanged = 1;
        for (size_t i = 0; i < cap; i++) {
            if (o[i] != 0xa5) { unchanged = 0; break; }
        }
        word result[3] = {status, end - start, unchanged};
        send_bytes(2, result, sizeof(result));
        send_bytes(2, (void *)(uintptr_t)f0, TEXT_BYTES);
    }
    word n = status;
    if (CURSOR) {
        if (status != 0) return 75;
        memcpy(&n, w, sizeof(n));
    }
    if (n > cap) return 75;
    send_bytes(1, o, n);
    return 0;
}
