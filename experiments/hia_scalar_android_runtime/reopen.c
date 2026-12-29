/* Two complete dlopen / dlsym / dlclose phases in a single Bionic process. */
#include <dlfcn.h>
#include <inttypes.h>
#include <stdio.h>
#include <unistd.h>

typedef int (*Result)(unsigned, uint64_t *);
typedef size_t (*Code)(unsigned, const unsigned char **);

static int texts(Code code) {
    const unsigned char *bytes;
    if (code(11, &bytes) || code((unsigned)-1, &bytes)) return 0;
    for (unsigned i = 0; i < 11; i++) {
        size_t n = code(i, &bytes);
        if (!n || n > 65536) return 0;
        printf("TEXT %u ", i);
        for (size_t j = 0; j < n; j++) printf("%02x", bytes[j]);
        puts("");
    }
    return 1;
}

int main(int argc, char **argv) {
    if (argc != 2) return 1;
    for (unsigned phase = 0; phase < 2; phase++) {
        if (dlopen(argv[1], RTLD_NOW | RTLD_NOLOAD)) return 2;
        void *lib = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
        if (!lib) return 3;
        Code code = (Code)dlsym(lib, "hia_code");
        Result result = (Result)dlsym(lib, "hia_result");
        if (!code || !result) return 4;
        void *same = dlopen(argv[1], RTLD_NOW | RTLD_NOLOAD);
        if (!same || (Code)dlsym(same, "hia_code") != code || dlclose(same)) return 5;
        if (!texts(code)) return 6;
        uint64_t value;
        if (result(868, &value) || result((unsigned)-1, &value)) return 7;
        for (unsigned i = 0; i < 868; i++) {
            if (!result(i, &value)) return 8;
            printf("CASE %u %" PRIx64 "\n", i, value);
        }
        if (!texts(code)) return 9;
        if (dlclose(lib) || dlopen(argv[1], RTLD_NOW | RTLD_NOLOAD)) return 10;
        printf("CLOSED %d\n", (int)getpid());
    }
    return fflush(stdout) ? 11 : 0;
}
