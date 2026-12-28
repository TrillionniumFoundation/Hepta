// Compile for baseline x86-64 only. Require OS-aware runtime feature detection.
#include <stdio.h>
int main(void) {
    __builtin_cpu_init();
    printf("%d %d %d %d %d\n", !!__builtin_cpu_supports("sse2"),
           !!__builtin_cpu_supports("avx2"), !!__builtin_cpu_supports("avx512f"),
           !!__builtin_cpu_supports("avx512bw"), !!__builtin_cpu_supports("popcnt"));
    return 0;
}
