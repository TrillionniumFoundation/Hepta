/* Reuse the byte_launch sealed transport without importing a linked HIA object.
 * replay.sh garbage-collects the older, unreachable issuer entry point. */
#define ISSUE
#define main unused_previous_issuer
#include <launch.c>
#undef main
#undef ISSUE

static const struct asset assets[] = {
#include "evolve.inc"
};
enum {
    SLOTS = sizeof assets / sizeof *assets,
    START = 1, JOB_SOURCE = 2, PLANNER = 3, PLAN = 4,
    WIDTH = 7, REJECTIONS = 33, STEPS = 155
};
static unsigned char *values[SLOTS];
static unsigned denied;

static void require_slot(size_t i) {
    check(i && i < SLOTS && values[i], "missing input");
    identity(values[i], assets[i].bytes, assets[i].sha);
}

/* Multi-input requests are unordered bags. The HIA editor and packer must
 * locate all slices themselves. Exercise both physical orders on each run. */
static size_t packet(const unsigned char *inputs, int reverse) {
    unsigned ids[4] = {0};
    size_t count = 0, cursor = 0;
    for (unsigned i = 0; i < 4; ++i) {
        unsigned key = inputs[i];
        if (!key) continue;
        check(i == count, "input gap");
        require_slot(key);
        size_t j = count++;
        while (j > 0) {
            int cmp = strcmp(assets[ids[j-1]].sha, assets[key].sha);
            check(cmp != 0, "duplicate input");
            if (reverse ? cmp > 0 : cmp < 0) break;
            ids[j] = ids[j-1];
            --j;
        }
        ids[j] = key;
    }
    check(count > 0, "empty input");
    for (size_t i = 0; i < count; ++i) {
        const unsigned id = ids[i];
        size_t n = assets[id].bytes;
        if (count > 1) {
            check(CAP - cursor >= 16, "packet padding");
            memset(request + cursor, 0, 16);
            cursor += 16;
        }
        check(n <= CAP - cursor, "packet capacity");
        memcpy(request + cursor, values[id], n);
        cursor += n;
    }
    return cursor;
}

static void dispatch(const unsigned char *row, int reverse) {
    const unsigned tool = row[0], target = row[1], edit = row[6];
    ++call_number;
    require_slot(tool);
    check(assets[tool].kind == EXE || assets[tool].kind == SEED, "tool role");
    check(target < SLOTS && (assets[target].kind == EXE || assets[target].kind == DATA), "target role");
    check(edit <= 2 && (!target || !edit), "invalid negative control");
    size_t size = packet(row + 2, reverse);
    if (edit == 1) request[size / 2] ^= 1;
    if (edit == 2) --size;
    char input_id[65], output_id[65];
    hash(request, size, input_id);
    size_t n = invoke(values[tool], assets[tool].bytes, assets[tool].sha, size, !target);
    hash(reply, n, output_id);
    if (target) {
        check(n == assets[target].bytes && !strcmp(output_id, assets[target].sha), assets[target].name);
        if (values[target]) {
            check(!memcmp(values[target], reply, n), "unstable reissue");
        } else {
            values[target] = malloc(n);
            check(values[target] != NULL, "output storage");
        }
        /* Subsequent calls consume the newest reissue, including the plan itself. */
        memcpy(values[target], reply, n);
    } else {
        ++denied;
    }
    printf("%03u %s %s %u %zu %s %s\n", call_number, assets[tool].name,
           assets[target].name, target ? 0 : 2, n, output_id, input_id);
}

int main(int argc, char **argv) {
    check(argc == 6 && !strcmp(argv[1], "--approve-compiler-selftest"), "approval required");
    int reverse = !strcmp(argv[5], "reverse");
    check(reverse || !strcmp(argv[5], "forward"), "unknown layout");
    check(SLOTS <= 256 && assets[PLAN].bytes == WIDTH * STEPS, "invalid registry");
    for (size_t i = 1; i < SLOTS; ++i) {
        const struct asset *a = assets + i;
        check(a->bytes && a->bytes <= CAP, "bad asset extent");
        if (a->kind != SOURCE && a->kind != SEED) continue;
        values[i] = malloc(a->bytes);
        check(values[i] != NULL, "input storage");
        if (a->kind == SEED) {
            load("", argv[3], values[i], a->sha, a->bytes);
        } else {
            int local = a->path[0] == '@';
            load(local ? argv[4] : argv[2], a->path + local, values[i], a->sha, a->bytes);
        }
    }
    dispatch((const unsigned char[WIDTH]){ START, PLANNER, JOB_SOURCE }, reverse);
    dispatch((const unsigned char[WIDTH]){ PLANNER, PLAN, JOB_SOURCE }, reverse);
    for (unsigned step = 0; step < STEPS; ++step) {
        require_slot(PLAN);
        dispatch(values[PLAN] + step * WIDTH, reverse);
    }
    check(call_number == STEPS + 2 && denied == REJECTIONS, "incomplete run");
    for (size_t i = 1; i < SLOTS; ++i) {
        require_slot(i);
        free(values[i]);
    }
    check(!fflush(stdout), "trace write");
    return 0;
}
