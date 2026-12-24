/* Independent, finite actual borrowed-byte Mac observer.
 * Retain original same-repository mapping/ABI observer implementation and license.
 * Its original scalar main is not the entry of this diagnostic. */
#define _DARWIN_C_SOURCE
#define main retained_scalar_reference_main
#include "../../../tools/macos_arm64_scalar_observer.c"
#undef main
#include <sys/mman.h>
#include <unistd.h>

#if !MAC_ARM64
#error "actual native Mac ARM64 observer required"
#endif

static void check_owned_bytes(const unsigned char *base) {
    if (base[0] != 0x4c || base[4098] != 0x52) fail("borrowed range surrounding canaries");
    for (size_t i=0;i<4097;i++)
        if (base[i+1] != (unsigned char)((i*137+23)&255)) fail("borrowed input changed");
}

int main(void) {
    struct rlimit cpu={10,10},stack={8388608,8388608},core={0,0};
    if(setrlimit(RLIMIT_CPU,&cpu)||setrlimit(RLIMIT_STACK,&stack)||setrlimit(RLIMIT_CORE,&core))
        fail("finite process resource limits");
    if(sizeof(targets)/sizeof(targets[0])!=1 || sizeof(cases)/sizeof(cases[0])!=93)
        fail("exact finite readonly-byte corpus");
    long page=sysconf(_SC_PAGESIZE);
    if(page<4099) fail("guarded allocation must contain complete input");
    unsigned char *mapping=mmap(NULL,(size_t)page*3,PROT_NONE,MAP_PRIVATE|MAP_ANON,-1,0);
    if(mapping==MAP_FAILED) fail("new guard-backed private allocation");
    unsigned char *buf=mapping+page;
    if(mprotect(buf,(size_t)page,PROT_READ|PROT_WRITE)) fail("own allocation initialization");
    buf[0]=0x4c;buf[4098]=0x52;
    for(size_t i=0;i<4097;i++) buf[i+1]=(unsigned char)((i*137+23)&255);
    if(mprotect(buf,(size_t)page,PROT_READ))fail("close write access before borrowed calls");
    check_owned_bytes(buf);loaded(&targets[0],0,"before");
    for(size_t index=0;index<sizeof(cases)/sizeof(cases[0]);index++) {
        const struct test_case *test=&cases[index];
        struct context context={0};
        if(test->target!=0 || test->arguments[0]>1)fail("only actual owned pointer or explicit null");
        context.function=(uint64_t)(uintptr_t)targets[0].code;
        memcpy(context.arguments,test->arguments,sizeof context.arguments);
        context.arguments[0]=test->arguments[0] ? (uint64_t)(uintptr_t)(buf+1) : 0;
        observe_leaf(&context);
        uint64_t value=context.observation[0];
        if(value!=test->expected)fail("actual readonly-byte ABI / Core result mismatch");
        if(context.observation[1]!=context.observation[2] || context.observation[1]%16
           || context.observation[14]!=context.observation[15])fail("SP/x18 ABI");
        for(size_t i=19;i<=29;i++)
            if(context.observation[i-16]!=(UINT64_C(0x13579bdf24680000)|i))
                fail("callee-saved ABI");
        check_owned_bytes(buf);
        printf("case %zu %016" PRIx64,index,value);
        for(size_t i=0;i<16;i++)printf(" %016" PRIx64,context.observation[i]);
        putchar('\n');
    }
    loaded(&targets[0],0,"after");check_owned_bytes(buf);
    if(munmap(mapping,(size_t)page*3))fail("unmap own allocation");
    puts("buffer read_only_guarded_canaries_unchanged 93");
    if(fflush(stdout)||ferror(stdout)||ferror(stderr))fail("complete output");
    return 0;
}
