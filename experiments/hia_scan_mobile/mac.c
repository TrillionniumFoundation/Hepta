#include <stdint.h>
#include <stdio.h>

enum { LIMIT = 1048576 };
typedef uint64_t (*Counter)(const uint8_t *, uint64_t);
typedef struct {
    Counter call;
    const uint8_t *bytes;
    unsigned size;
} Function;
#include "subjects.inc"

int main(void) {
    verify_text();
    return 0;
}
