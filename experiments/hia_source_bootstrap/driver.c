/* Build only a framed HIABLD02 input. Use through replay.py on the pinned bundle. */
#include "span.h"
#include <stdio.h>
#define MIB (1024u * 1024u)
static const size_t limit = 4 * MIB;

static Span space(uint64_t n) {
    Span b = {calloc(n, 1), n, 1};
    check(b.p != NULL);
    return b;
}
static Span read_only(Span b, uint64_t n) {
    check(n <= b.n);
    return (Span){b.p, n, 0};
}
static void record(Span b) {
    unsigned char length[8];
    put_word((Span){length, 8, 1}, 0, b.n);
    check(fwrite(length, 1, 8, stdout) == 8 && fwrite(b.p, 1, b.n, stdout) == b.n);
}
static Span run(const char *what, uint32_t (*fn)(Span, Span, Span),
                Span input, Span output, Span scratch, uint64_t max) {
    uint32_t n = fn(input, output, scratch);
    if (!n || n > max) {
        fprintf(stderr, "%s returned %u for %llu bytes\n",
                what, n, (unsigned long long)input.n);
        exit(1);
    }
    Span b = read_only(output, n);
    record(b);
    return b;
}

int main(void) {
    Span bundle = space(limit + 1);
    size_t size = fread(bundle.p, 1, limit + 1, stdin);
    check(!ferror(stdin) && feof(stdin) && size <= limit && size >= 8);
    check(!memcmp(bundle.p, "HIABLD02", 8));
    uint64_t pos = 8;
    Span normal = space(MIB), normal_work = space(MIB);
    Span payload = space(16 + MIB), emit_work = space(3 * MIB);
    Span machine = {payload.p + 16, MIB, 1};
    Span object = space(2 * MIB), pack_work = space(MIB);
    Span files = space(8 * MIB), output = space(8 * MIB), link_work = space(16 * MIB);
    memcpy(files.p, "HIALNK01", 8);
    put_word(files, 8, 17);
    put_word(files, 16, 9);
    put_word(files, 24, 0);
    memcpy(files.p + 32, "hia_probe", 9);
    uint64_t off = 41;
    for (unsigned i = 0; i < 17; ++i) {
        uint64_t len = 0;
        if (i) {
            check(pos + 8 <= size);
            uint64_t n = word_at(bundle, pos);
            pos += 8;
            check(n && n <= MIB && n <= size - pos);
            Span src = {bundle.p + pos, n, 0};
            pos += n;
            Span norm = run("normalize", normalize, src, normal, normal_work, MIB);
            Span raw = run("emit", emit, norm, machine, emit_work, MIB);
            len = raw.n;
        }
        memcpy(payload.p, "HIAXKL06", 8);
        put_word(payload, 8, i);
        Span obj = run("pack", pack, read_only(payload, 16 + len), object, pack_work, MIB);
        put_word(files, off, obj.n);
        off += 8;
        memcpy(at(files, off, obj.n, 1), obj.p, obj.n);
        off += obj.n;
    }
    check(pos == size);
    run("link", link_image, read_only(files, off), output, link_work, output.n);
    check(fflush(stdout) == 0);
    free(bundle.p);
    free(normal.p);
    free(normal_work.p);
    free(payload.p);
    free(emit_work.p);
    free(object.p);
    free(pack_work.p);
    free(files.p);
    free(output.p);
    free(link_work.p);
    return 0;
}
