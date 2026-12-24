/* Separate all-six original process gate before the unchanged freestanding
 * scalar observer; no HIA target can run until both guest and host readback. */
#if !defined(__aarch64__) || !defined(__linux__) || !defined(__LP64__)
#error "Linux AArch64 LP64 required"
#endif
typedef __UINT64_TYPE__ u64;
typedef __UINTPTR_TYPE__ uptr;
struct pair { u64 soft,hard; };
extern int stock_observer_main(void);
static long sc(long n,long a,long b,long c,long d,long e) {
    register long x0 __asm__("x0")=a;
    register long x1 __asm__("x1")=b;
    register long x2 __asm__("x2")=c;
    register long x3 __asm__("x3")=d;
    register long x4 __asm__("x4")=e;
    register long x8 __asm__("x8")=n;
    __asm__ volatile("svc #0" : "+r"(x0) : "r"(x1),"r"(x2),"r"(x3),"r"(x4),"r"(x8):"memory","cc");
    return x0;
}
int observer_main(void) {
    /* Linux UAPI prlimit64=261, prctl=167; original #1552 all six exact. */
    const long ids[]={4,0,9,3,1,7};
    const u64 values[]={0,10,256ULL<<20,8ULL<<20,16ULL<<20,32};
    for(unsigned i=0;i<6;i++){
        struct pair w={values[i],values[i]},a={0,0};
        if(sc(261,0,ids[i],(long)(uptr)&w,0,0) ||
           sc(261,0,ids[i],0,(long)(uptr)&a,0) ||
           a.soft!=w.soft || a.hard!=w.hard) return 74;
    }
    if(sc(167,4,0,0,0,0) || sc(167,3,0,0,0,0)) return 74;
    static const char ready[]="ORIGINAL_RESOURCE_GATES_READY\n";
    if(sc(64,1,(long)(uptr)ready,sizeof(ready)-1,0,0)!=(long)sizeof(ready)-1) return 74;
    char yes=0;
    if(sc(63,0,(long)(uptr)&yes,1,0,0)!=1 || yes!='Y') return 74;
    return stock_observer_main();
}
