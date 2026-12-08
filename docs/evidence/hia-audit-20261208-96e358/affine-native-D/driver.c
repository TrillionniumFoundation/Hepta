#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <dlfcn.h>
#include <time.h>
typedef uint8_t (*function)(uint8_t);
static uint64_t now(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &t)) abort();
    return (uint64_t)t.tv_sec * UINT64_C(1000000000) + (uint64_t)t.tv_nsec;
}
int main(int argc, char **argv) {
    if (argc < 2 || argc > 9) return 2;
    function functions[8];
    void *handles[8];
    const unsigned count = (unsigned)argc - 1;
    for (unsigned j=0;j<count;j++) {
        handles[j] = dlopen(argv[j+1], RTLD_NOW|RTLD_LOCAL);
        if (!handles[j]) { fprintf(stderr, "%s\n", dlerror()); return 3; }
        functions[j] = (function)dlsym(handles[j], "affine");
        if (!functions[j]) return 4;
        for (unsigned x=0;x<256;x++) {
            uint8_t got=functions[j]((uint8_t)x), expected=(uint8_t)(3u*x+1u);
            if (got!=expected) { fprintf(stderr,"mismatch %u %u %u\n",j,x,got); return 5; }
        }
    }
    printf("round,variant,calls,elapsed_ns,result\n");
    srand(764391u);
    const uint64_t iterations=2000000;
    for (unsigned round=0;round<31;round++) {
        unsigned order[8];
        for (unsigned j=0;j<count;j++) order[j]=j;
        for (unsigned j=count-1;j>0;j--) {
            unsigned k=(unsigned)rand()%(j+1), temporary=order[j]; order[j]=order[k]; order[k]=temporary;
        }
        for (unsigned position=0;position<count;position++) {
            const unsigned j=order[position];
            function f=functions[j];
            uint8_t warm=17;
            for (unsigned k=0;k<200000;k++) warm=f(warm);
            volatile uint8_t retained_warm=warm;
            (void)retained_warm;
            uint8_t x=(uint8_t)(round*7u+5u);
            uint64_t start=now();
            for (uint64_t k=0;k<iterations;k++) x=f(x);
            uint64_t elapsed=now()-start;
            printf("%u,%u,%llu,%llu,%u\n",round,j,(unsigned long long)iterations,(unsigned long long)elapsed,(unsigned)x);
        }
    }
    for (unsigned j=0;j<count;j++) dlclose(handles[j]);
    return 0;
}
