/* Resource-only exact original per-process gate, no compiler code loaded. */
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <stdio.h>
#include <sys/resource.h>
#include <sys/prctl.h>
#include <time.h>
int main(void){
    const int ids[]={RLIMIT_CORE,RLIMIT_CPU,RLIMIT_AS,RLIMIT_STACK,RLIMIT_FSIZE,RLIMIT_NOFILE};
    const rlim_t values[]={0,10,256u<<20,8u<<20,16u<<20,32};int ok=1;
    for(size_t i=0;i<sizeof(ids)/sizeof(ids[0]);i++){
        struct rlimit r={values[i],values[i]},g={0,0};int sr=setrlimit(ids[i],&r),e=errno,gr=getrlimit(ids[i],&g);
        printf("%d %llu %d %d %d %llu %llu\n",ids[i],(unsigned long long)values[i],sr,e,gr,(unsigned long long)g.rlim_cur,(unsigned long long)g.rlim_max);
        ok=ok&&!sr&&!gr&&g.rlim_cur==r.rlim_cur&&g.rlim_max==r.rlim_max;
    }
    int p=prctl(PR_SET_DUMPABLE,0,0,0,0),g=prctl(PR_GET_DUMPABLE,0,0,0,0);printf("dumpable %d %d\n",p,g);ok=ok&&!p&&!g;fflush(stdout);
    struct timespec t={0,400000000};nanosleep(&t,0);
    return !ok;
}
