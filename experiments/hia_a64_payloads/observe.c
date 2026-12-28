/* One verified x86-64 service object linked at a time. Only byte buffers
 * enter f0. There is no continuation loop, service or device interface. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <time.h>
#include <unistd.h>

enum { CAP = 1048576, PAGE = 4096 };
typedef uint8_t byte;
typedef uint64_t word;
extern word f0(const byte *, word, byte *, word, byte *, word);
#define CHECK(c) do { if (!(c)) _exit(77); } while (0)

static byte *buffer(void) {
    byte *p = mmap(NULL,CAP+2*PAGE,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    CHECK(p!=MAP_FAILED && mprotect(p+PAGE,CAP,PROT_READ|PROT_WRITE)==0);
    return p+PAGE;
}

static void transfer(void *p,size_t n,int output) {
    byte *data=p;
    while (n) {
        ssize_t count=output ? write(1,data,n) : read(0,data,n);
        CHECK(count>0);
        data+=count;
        n-=(size_t)count;
    }
}

static word now(void) {
    struct timespec ts;
    CHECK(clock_gettime(CLOCK_MONOTONIC,&ts)==0);
    return (word)ts.tv_sec*1000000000ULL+(word)ts.tv_nsec;
}

int main(void) {
    struct rlimit limit={0,0};
    CHECK(setrlimit(RLIMIT_CORE,&limit)==0 && sysconf(_SC_PAGESIZE)==PAGE);
    CHECK(getrlimit(RLIMIT_STACK,&limit)==0 && limit.rlim_cur>=(8u<<20));
    word sizes[2];
    transfer(sizes,sizeof(sizes),0);
    CHECK(sizes[0] && sizes[0]<=CAP && sizes[1]<=CAP);
    byte *s=buffer(),*o=buffer(),*w=buffer(),last;
    transfer(s,sizes[1],0);
    CHECK(!read(0,&last,1) && mprotect(s,CAP,PROT_READ)==0);
    memset(o,0xa5,CAP);
    memset(w,0,CAP);
    transfer((void *)(uintptr_t)f0,sizes[0],1);
    word begin=now();
    word status=f0(s,sizes[1],o,CAP,w,CAP);
    word end=now();
    CHECK(end>begin);
    word unchanged=1;
    for (size_t i=0;i<CAP;i++) {
        if (o[i]!=0xa5) { unchanged=0; break; }
    }
    word result[3]={status,end-begin,unchanged};
    transfer(result,sizeof(result),1);
    if (status<=CAP) transfer(o,status,1);
    transfer((void *)(uintptr_t)f0,sizes[0],1);
    return 0;
}
