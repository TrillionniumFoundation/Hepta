/* Exercise linked HIA control logic on synthetic slots. No process execution here. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum kind { DATA, SOURCE, SEED, EXE };
static const struct asset {
    const char *name, *path, *sha;
    enum kind kind;
    size_t bytes;
} registry[] = {
#include "registry.inc"
};
enum { N = sizeof registry / sizeof *registry, SPAN = 32 };
static struct inventory {
    struct { uint64_t start, size; } locations[N];
    unsigned char samples[N][SPAN];
} arena;
static unsigned char wire[1024];
static uint64_t state[4096];
extern uint32_t f0(const void *, size_t, unsigned char *, size_t, uint64_t *, size_t);

static void expect(int predicate) {
    if (!predicate) {
        fputs("HIA coordinator test failed\n", stderr);
        exit(1);
    }
}

static uint32_t step(void) {
    return f0(&arena, sizeof arena, wire, sizeof wire, state, sizeof state);
}

static size_t find(const char *name) {
    for (size_t i = 1; i < N; ++i) if (!strcmp(registry[i].name, name)) return i;
    exit(1);
}

static unsigned char *sample(size_t id) {
    return (unsigned char *)&arena + arena.locations[id].start;
}

int main(void) {
    static const char *parts[] = {"graph_entry", "parser", "policy", "graph_extension"};
    for (size_t r = 0; r < 2; ++r) {
        memset(state, 0, sizeof state);
        for (size_t j = 1; j < N; ++j) {
            size_t i = r ? N-j : j;
            arena.locations[i].start = sizeof arena.locations + j * SPAN;
            arena.locations[i].size = SPAN;
            memset(sample(i), (int)i, SPAN);
        }
        expect(step() == SPAN && state[2] == find("seed") && state[3] == find("station"));
        expect(step() == SPAN && state[2] == find("seed") && state[3] == find("joiner"));
        expect(step() == 4*SPAN && state[2] == find("joiner") && state[3] == find("graph_source"));
        for (int j = 0; j < 4; ++j)
            expect(!memcmp(wire + j*SPAN, sample(find(parts[j])), SPAN));
        state[0] = state[1];
        expect(state[0] == 207);
        for (size_t j = 1; j < N; ++j) memset(sample(j), 55, SPAN);
        expect(step() == 0);
        unsigned checked = 0;
        for (size_t j = 1; j < N; ++j) {
            const char *name = registry[j].name;
            if (strncmp(name, "image_", 6) && (strncmp(name, "pipeline", 8) || strlen(name) != 9))
                continue;
            sample(j)[SPAN-1] ^= 1;
            expect(step() == UINT32_MAX);
            sample(j)[SPAN-1] ^= 1;
            --arena.locations[j].size;
            expect(step() == UINT32_MAX);
            arena.locations[j].size = SPAN;
            ++checked;
        }
        expect(checked == 15 && step() == 0);
    }
    return 0;
}
