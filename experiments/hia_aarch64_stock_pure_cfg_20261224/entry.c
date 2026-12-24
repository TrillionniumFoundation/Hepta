/* Independent Linux timer gate, exact stock observer timer semantics.
 * The original stock scenario caller remains a separate unchanged TU. */
typedef __UINT64_TYPE__ u64;
typedef __UINTPTR_TYPE__ uptr;
struct timeval {long seconds,microseconds;};
struct itimer {struct timeval interval,value;};
struct sigaction {u64 handler,flags,restorer,mask;};
extern void stock_start(void) __attribute__((noreturn));
static long sc(long n,long a,long b,long c,long d) {
    register long x0 __asm__("x0")=a;
    register long x1 __asm__("x1")=b;
    register long x2 __asm__("x2")=c;
    register long x3 __asm__("x3")=d;
    register long x8 __asm__("x8")=n;
    __asm__ volatile("svc #0" : "+r"(x0) : "r"(x1),"r"(x2),"r"(x3),"r"(x8):"memory","cc");
    return x0;
}
int stock_observer_main(void){
    struct sigaction action={0,0,0,0},observed={1,0,0,0};
    u64 alarm_bit=1ULL<<13,blocked=0;
    if(sc(134,14,(long)(uptr)&action,(long)(uptr)&observed,8) ||
       sc(134,14,0,(long)(uptr)&observed,8) || observed.handler ||
       sc(135,1,(long)(uptr)&alarm_bit,0,8) ||
       sc(135,0,0,(long)(uptr)&blocked,8) || (blocked&alarm_bit)) return 74;
    struct itimer timer={{0,0},{20,0}},active={{0,0},{0,0}};
    if(sc(103,0,(long)(uptr)&timer,0,0)||sc(102,0,(long)(uptr)&active,0,0)||
       active.interval.seconds||active.interval.microseconds||
       active.value.seconds<0||active.value.seconds>20||
       active.value.microseconds<0||active.value.microseconds>=1000000||
       (!active.value.seconds&&!active.value.microseconds)) return 74;
    stock_start();
}
