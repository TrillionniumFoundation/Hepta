// Load the same library twice in one native process. Reject residual loads.
#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef int (*Execute)(const uint8_t *, unsigned, unsigned);

int main(int argc, char **argv) {
    if (argc != 3) return 10;
    const unsigned sizes[] = {49970403, 56003186};
    uint8_t *data = malloc(sizes[1]);
    uint8_t *copy = malloc(1048576);
    if (!data || !copy) return 11;
    for (unsigned phase = 0; phase < 2; ++phase) {
        if (dlopen(argv[1], RTLD_NOW | RTLD_NOLOAD)) return 12;
        void *library = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
        if (!library) return 13;
        Execute execute = (Execute)dlsym(library, "scan_execute");
        if (!execute) return 14;
        void *existing = dlopen(argv[1], RTLD_NOW | RTLD_NOLOAD);
        if (!existing || (Execute)dlsym(existing, "scan_execute") != execute) return 23;
        if (dlclose(existing)) return 24;
        FILE *file = fopen(argv[2], "rb");
        if (!file) return 15;
        for (unsigned i = 0; i < 2; ++i) {
            long start = ftell(file);
            if (start < 0 || fread(data, 1, sizes[i], file) != sizes[i]) return 16;
            if (execute(data, sizes[i], i)) return 17;
            if (fseek(file, start, SEEK_SET)) return 18;
            for (unsigned off = 0; off < sizes[i]; off += 1048576) {
                unsigned n = sizes[i] - off;
                if (n > 1048576) n = 1048576;
                if (fread(copy, 1, n, file) != n || memcmp(data + off, copy, n)) return 19;
            }
        }
        if (fgetc(file) != EOF || !feof(file) || fclose(file)) return 20;
        if (dlclose(library)) return 21;
        if (dlopen(argv[1], RTLD_NOW | RTLD_NOLOAD)) return 22;
        dprintf(1, "CLOSED %u\n", phase);
    }
    free(copy);
    free(data);
    return 0;
}
