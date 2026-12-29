#include <stdint.h>
#include <stdio.h>
extern uint64_t adjust(uint64_t);
int main(void) {
    for (uint64_t i=0; i<256; ++i) {
        uint64_t result = ((i ^ 255u) + 3u) & 255u;
        if (adjust(i) != result || adjust((UINT64_MAX-255) | i) != result) return 1;
    }
    puts("512 scalar ABI checks passed");
    return 0;
}
