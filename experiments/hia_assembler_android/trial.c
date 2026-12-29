#include <stdint.h>
#include <stdio.h>
extern uint64_t combine(uint64_t, uint64_t);
int main(void) {
    for (uint64_t a = 0; a < 256; a++) {
        for (uint64_t b = 0; b < 256; b++) {
            if (combine(a,b) != ((a+b)&255u)) return 1;
        }
    }
    puts("65536/65536 byte pairs passed");
    return 0;
}
