#define _GNU_SOURCE
#include <dlfcn.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>

/* This observer is separate from the unchanged timed driver.  The typed
 * public contract is uint8_t(uint8_t).  Raw high bits are observations; the
 * Python checker requires canonical full RAX only for the four HIA arms. */
typedef uint8_t (*affine_function)(uint8_t);
extern void capture_affine_abi(void *function, uint64_t argument, uint64_t *words);

int main(int argc, char **argv) {
    if (argc != 7) return 2;
    const uint64_t high_words[4] = {0, UINT64_C(256), UINT64_C(1) << 63,
                                    UINT64_MAX - UINT64_C(255)};
    puts("variant,high_word,input,typed_result,rax,rbx,rbp,r12,r13,r14,r15,rsp,expected_rsp,rflags,mxcsr_before,mxcsr_after,x87_cw_before,x87_cw_after");
    for (unsigned variant = 0; variant < 6; ++variant) {
        void *library = dlopen(argv[variant + 1], RTLD_NOW | RTLD_LOCAL);
        if (!library) { fprintf(stderr, "%s\n", dlerror()); return 3; }
        dlerror();
        void *symbol = dlsym(library, "affine");
        if (dlerror() || !symbol) return 4;
        affine_function function = (affine_function)symbol;
        uint8_t typed[256];
        for (unsigned input = 0; input < 256; ++input) {
            typed[input] = function((uint8_t)input);
            if (typed[input] != (uint8_t)(3u * input + 1u)) return 5;
        }
        for (unsigned pattern = 0; pattern < 4; ++pattern) {
            for (unsigned input = 0; input < 256; ++input) {
                uint64_t words[14] = {0};
                capture_affine_abi(symbol, high_words[pattern] | input, words);
                printf("%u,%" PRIu64 ",%u,%u", variant, high_words[pattern], input,
                       (unsigned)typed[input]);
                for (unsigned index = 0; index < 14; ++index)
                    printf(",%" PRIu64, words[index]);
                putchar('\n');
            }
        }
        if (dlclose(library)) return 6;
    }
    return ferror(stdout) ? 7 : 0;
}
