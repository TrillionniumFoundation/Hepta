/* Consumer of the pinned Worker discovery_identity object. */
#include <stdint.h>
#include <stdio.h>
extern uint64_t identity(uint64_t);
int main(void) {
    uint64_t hash = UINT64_C(0xcbf29ce484222325);
    const uint64_t masks[] = {
        0, UINT64_C(0xffffffffffffff00), UINT64_C(0xaaaa5555aaaa5500),
        UINT64_C(0x8000000000000000)
    };
    for (unsigned j=0; j<4; ++j)
        for (unsigned i=0; i<256; ++i) {
            uint64_t result=identity(masks[j]|i);
            if (result != i) return 1;
            hash = (hash ^ result) * UINT64_C(0x100000001b3);
        }
    printf("identity cases=1024 checksum=%016llx\n", (unsigned long long)hash);
    return ferror(stdout) ? 2 : 0;
}
