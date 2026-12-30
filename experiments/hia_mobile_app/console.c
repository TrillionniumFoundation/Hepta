#include "probe.h"
#ifdef HIA_FREESTANDING
#include <stdint.h>
__asm__(".text\n.global _start\n_start:\n"
        "ldr x0,[sp]\nadd x1,sp,#8\nbl guest_main\nmov x8,#93\nsvc #0\n");
static int send_line(const char *data, int n) {
    register int64_t fd __asm__("x0")=1;
    register const char *ptr __asm__("x1")=data;
    register int64_t size __asm__("x2")=n;
    register int64_t nr __asm__("x8")=64;
    __asm__ volatile("svc #0" : "+r"(fd) : "r"(ptr),"r"(size),"r"(nr) : "memory","cc");
    return fd==n;
}
int guest_main(int argc, char **argv)
#else
#include <stdio.h>
static int send_line(const char *s, int n) { return (int)fwrite(s,1,(size_t)n,stdout)==n; }
int main(int argc, char **argv)
#endif
{
    if (argc<2) return 2;
    for (int i=1; i<argc; ++i) {
        char result[HIA_CAPACITY];
        int n=hia_probe(argv[i],result);
        if (n<=0) return 3;
        result[n++]='\n';
        if (!send_line(result,n)) return 4;
    }
    return 0;
}
