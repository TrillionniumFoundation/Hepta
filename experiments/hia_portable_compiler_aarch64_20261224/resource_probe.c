/* Resource-only QEMU probe; never loads or calls a compiler. */
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <stdio.h>
#include <sys/resource.h>
#include <time.h>
int main(void) {
    struct rlimit before={0,0},after={0,0},exact={256u<<20,256u<<20};
    int b=getrlimit(RLIMIT_AS,&before),set=setrlimit(RLIMIT_AS,&exact),err=errno,g=getrlimit(RLIMIT_AS,&after);
    printf("{\"resource\":%d,\"before_get\":%d,\"before_soft\":%llu,\"before_hard\":%llu,\"set\":%d,\"set_errno\":%d,\"after_get\":%d,\"after_soft\":%llu,\"after_hard\":%llu,\"compiler_invoked\":false}\n",RLIMIT_AS,b,(unsigned long long)before.rlim_cur,(unsigned long long)before.rlim_max,set,err,g,(unsigned long long)after.rlim_cur,(unsigned long long)after.rlim_max);
    fflush(stdout);struct timespec t={0,300000000};nanosleep(&t,0);
    return b||set||g||after.rlim_cur!=exact.rlim_cur||after.rlim_max!=exact.rlim_max;
}
