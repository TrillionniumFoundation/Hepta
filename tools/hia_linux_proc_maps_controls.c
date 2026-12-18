/* Actual C parser controls on the operator host. No Android code is executed. */
#include <stdio.h>
#include <string.h>
#include "hia_linux_proc_maps.h"
static unsigned checks;
static int check(const char *name, const char *maps, size_t bytes,
                 hia_maps_word address, size_t length, int wanted) {
    struct hia_proc_mapping mapping = {0, 0, {0}};
    ++checks;
    int actual = hia_proc_maps_rx_private(maps, bytes, address, length, &mapping);
    if (actual != wanted || (actual && (mapping.start > address
            || address + length > mapping.end
            || strcmp(mapping.permissions, "r-xp")))) {
        fprintf(stderr, "mapping parser control refused: %s\n", name);
        return 0;
    }
    return 1;
}
#define CHECK(name, text, address, length, wanted) \
    do { if (!check(name, text, sizeof(text) - 1, address, length, wanted)) return 1; } while (0)
int main(void) {
    static const char ordinary[] =
        "1000-2000 r-xp 00000000 00:00 0 /subject\n"
        "2000-3000 rw-p 00001000 00:00 0 /data\n";
    CHECK("whole range", ordinary, 0x1000, 0x1000, 1);
    CHECK("inside", ordinary, 0x1800, 4, 1);
    CHECK("last byte", ordinary, 0x1fff, 1, 1);
    CHECK("cross mapping", ordinary, 0x1fff, 2, 0);
    CHECK("writable data", ordinary, 0x2000, 4, 0);
    CHECK("missing", ordinary, 0x3000, 4, 0);
    CHECK("empty extent", ordinary, 0x1000, 0, 0);
    CHECK("overflow extent", ordinary, (hia_maps_word)-2, 4, 0);
    CHECK("empty snapshot", "", 0x1000, 4, 0);
    CHECK("missing newline", "1000-2000 r-xp 0 00:00 0", 0x1000, 4, 0);
    CHECK("write execute", "1000-2000 rwxp 0 00:00 0\n", 0x1000, 4, 0);
    CHECK("shared execute", "1000-2000 r-xs 0 00:00 0\n", 0x1000, 4, 0);
    CHECK("execute only", "1000-2000 --xp 0 00:00 0\n", 0x1000, 4, 0);
    CHECK("nonexecute", "1000-2000 r--p 0 00:00 0\n", 0x1000, 4, 0);
    CHECK("invalid permissions", "1000-2000 r-xz 0 00:00 0\n", 0x1000, 4, 0);
    CHECK("missing permission delimiter", "1000-2000 r-xp0 00:00 0\n", 0x1000, 4, 0);
    CHECK("invalid low", "g000-2000 r-xp 0 00:00 0\n", 0x1000, 4, 0);
    CHECK("overflow high", "1000-10000000000000000 r-xp 0 00:00 0\n", 0x1000, 4, 0);
    CHECK("empty interval", "1000-1000 r-xp 0 00:00 0\n", 0x1000, 4, 0);
    CHECK("reversed interval", "2000-1000 r-xp 0 00:00 0\n", 0x1000, 4, 0);
    CHECK("embedded nul", "1000-2000 r-xp 0\0 00:00 0\n", 0x1000, 4, 0);
    CHECK("duplicate interval", "1000-2000 r-xp 0 00:00 0\n1000-2000 r-xp 0 00:00 0\n", 0x1000, 4, 0);
    CHECK("overlapping interval", "1000-2000 r-xp 0 00:00 0\n1800-3000 rw-p 0 00:00 0\n", 0x1000, 4, 0);
    CHECK("out of order", "3000-4000 r--p 0 00:00 0\n1000-2000 r-xp 0 00:00 0\n", 0x1000, 4, 0);
    printf("HIA_PROC_MAPS_CONTROLS_PASS %u\n", checks);
    return checks == 24 ? 0 : 1;
}
