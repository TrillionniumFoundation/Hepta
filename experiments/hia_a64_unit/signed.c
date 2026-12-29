/* Isolated single-call Linux ABI observer for an explicit signed export. */
extern int target(int,int);
static int pair[2], answer;
static long transfer(long op, long fd, void *data, long length) {
    register long x8 __asm__("x8") = op;
    register long x0 __asm__("x0") = fd;
    register void *x1 __asm__("x1") = data;
    register long x2 __asm__("x2") = length;
    __asm__ volatile ("svc #0" : "+r"(x0) : "r"(x1),"r"(x2),"r"(x8) : "memory", "cc");
    return x0;
}
__attribute__((noreturn)) void _start(void) {
    long status = 1;
    if (transfer(63,0,pair,8)==8) {
        answer = target(pair[0],pair[1]);
        status = transfer(64,1,&answer,4)!=4;
    }
    transfer(93,status,0,0);
    __builtin_unreachable();
}
