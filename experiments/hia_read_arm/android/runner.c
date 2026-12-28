#define _GNU_SOURCE
#include <errno.h>
#include <inttypes.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

typedef uint64_t counter(const uint8_t *, uint64_t);
extern counter hia_neon, hia_scalar, rust_swar, rust_scalar, cpp_scalar, cpp_neon;
static counter *const impl[]={hia_neon,hia_scalar,rust_swar,rust_scalar,cpp_neon,cpp_scalar};
static const char *const labels[]={"hia_neon","hia_scalar","rust_swar","rust_scalar","cpp_neon","cpp_scalar"};
static const unsigned order[]={0,1,5,2,4,3};
enum { FILES=411, SIZE=50109325, PACKED=SIZE+FILES*8+4, TOKENS=16664705, LIMIT=1<<20, SLOTS=6 };
struct input { const uint8_t *data; uint32_t n,expected; };
struct timing { uint64_t wall,cpu,tokens; unsigned id; };
static struct input items[FILES];
static void check(int ok,int line) {
    if (!ok) { fprintf(stderr,"verification failed on line %d\n",line); exit(2); }
}
#define CHECK(test) check((test),__LINE__)

static uint32_t number(const char *s,unsigned max) {
    char *end;
    errno=0;
    unsigned long n=strtoul(s,&end,10);
    CHECK(!errno && end!=s && !*end && n<=max);
    return (uint32_t)n;
}
static uint64_t now(clockid_t clock) {
    struct timespec ts;
    CHECK(clock_gettime(clock,&ts)==0);
    return UINT64_C(1000000000)*ts.tv_sec+ts.tv_nsec;
}
static uint32_t word(const uint8_t *p) {
    uint32_t n;
    memcpy(&n,p,sizeof(n));
    return n;
}
static void verify_abi(void) {
    for (int i=0;i<SLOTS;++i) {
        counter *f=impl[i];
        for (int j=0;j<i;++j) CHECK(f!=impl[j]);
        CHECK(f(NULL,0)==0);
        CHECK(f(NULL,1)==UINT64_C(2)<<32);
        CHECK(f(NULL,LIMIT+1)==UINT64_C(1)<<32);
        CHECK(f((const uint8_t *)UINTPTR_MAX,UINT64_MAX)==UINT64_C(1)<<32);
        CHECK(f((const uint8_t *)UINTPTR_MAX,1)==UINT64_C(3)<<32);
        CHECK(f((const uint8_t *)(UINTPTR_MAX-LIMIT+1),LIMIT)==UINT64_C(3)<<32);
    }
}
static void verify_edges(void) {
    const uint8_t prior[]={'Q',' ','0'};
    uint64_t digest=UINT64_C(14695981039346656037);
    uint8_t buf[48];
    for (int p=0;p<3;++p)
        for (unsigned n=1;n<16;++n)
            for (unsigned index=0;index<n;++index) {
                memset(buf,prior[p],32+index);
                buf[0]='a';
                memset(buf+33+index,'x',n-index-1);
                for (int v=0;v<256;++v) {
                    buf[32+index]=(uint8_t)v;
                    uint64_t want=impl[SLOTS-1](buf,32+n);
                    digest=(digest^want)*UINT64_C(1099511628211);
                    for (int i=0;i<SLOTS-1;++i) CHECK(impl[i](buf,32+n)==want);
                }
            }
    CHECK(digest==UINT64_C(0x143dc8a30c474c65));
}
static uint8_t *inputs(void) {
    uint8_t *buf=mmap(NULL,PACKED,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    CHECK(buf!=MAP_FAILED);
    CHECK(fread(buf,1,PACKED,stdin)==PACKED);
    CHECK(getchar()==EOF && !ferror(stdin));
    CHECK(mprotect(buf,PACKED,PROT_READ)==0);
    CHECK(word(buf)==FILES);
    uint64_t digest=UINT64_C(14695981039346656037);
    for (size_t i=0;i<PACKED;++i) digest=(digest^buf[i])*UINT64_C(1099511628211);
    CHECK(digest==UINT64_C(0xd7720d9830abf5e7));
    size_t off=4;
    uint64_t expected=0;
    for (int i=0;i<FILES;++i) {
        CHECK(off<=PACKED-8);
        uint32_t n=word(buf+off),count=word(buf+off+4);
        off+=8;
        CHECK(n>0 && n<=LIMIT && n<=PACKED-off && count<=n);
        items[i]=(struct input){buf+off,n,count};
        expected+=count;
        off+=n;
    }
    CHECK(off==PACKED && expected==TOKENS);
    return buf;
}
static uint64_t pass(counter *fn) {
    uint64_t total=0;
    for (int j=0;j<FILES;++j) total+=fn(items[j].data,items[j].n);
    return total;
}
static void measured(struct timing *t,unsigned id,int cpu) {
    const uint64_t c=now(CLOCK_THREAD_CPUTIME_ID),w=now(CLOCK_MONOTONIC_RAW);
    const uint64_t n=pass(impl[id]);
    t->wall=now(CLOCK_MONOTONIC_RAW)-w;
    t->cpu=now(CLOCK_THREAD_CPUTIME_ID)-c;
    t->tokens=n;
    t->id=id;
    CHECK(n==TOKENS && t->wall>0 && t->cpu>0 && sched_getcpu()==cpu);
}
int main(int argc,char **argv) {
    CHECK(argc==3);
    cpu_set_t avail,set;
    CPU_ZERO(&avail);
    CHECK(sched_getaffinity(0,sizeof(avail),&avail)==0);
    int cpu=-1;
    if (!strcmp(argv[1],"auto")) {
        for (int i=0;i<CPU_SETSIZE;++i) if (CPU_ISSET(i,&avail)) cpu=i;
    } else {
        cpu=(int)number(argv[1],CPU_SETSIZE-1);
    }
    const unsigned rotation=number(argv[2],5);
    CHECK(cpu>=0 && CPU_ISSET(cpu,&avail));
    CPU_ZERO(&set);
    CPU_SET(cpu,&set);
    CHECK(sched_setaffinity(0,sizeof(set),&set)==0 && sched_getcpu()==cpu);
    uint8_t *buf=inputs();
    verify_abi();
    struct timing samples[7][SLOTS];
    for (int j=0;j<SLOTS;++j) measured(&samples[0][j],(order[j]+rotation)%SLOTS,cpu);
    verify_edges();
    for (int i=0;i<SLOTS;++i)
        for (int j=0;j<FILES;++j)
            CHECK(impl[i](items[j].data,items[j].n)==items[j].expected);
    for (unsigned b=0;b<SLOTS;++b)
        for (int j=0;j<SLOTS;++j)
            measured(&samples[b+1][j],(order[j]+rotation+b)%SLOTS,cpu);
    CHECK(munmap(buf,PACKED)==0);
    printf("{\"cpu\":%d,\"pid\":%d,\"rotation\":%u,\"files\":%d,\"bytes\":%d,\"tokens\":%d,"
           "\"guards\":6,\"edge_cases\":92160,\"input_checksum\":\"d7720d9830abf5e7\","
           "\"edge_checksum\":\"143dc8a30c474c65\",\"records\":[",cpu,getpid(),rotation,FILES,SIZE,TOKENS);
    for (int b=0;b<=SLOTS;++b)
        for (int j=0;j<SLOTS;++j) {
            struct timing t=samples[b][j];
            printf("%s[%d,%d,\"%s\",%" PRIu64 ",%" PRIu64 ",%" PRIu64 "]",
                b||j?",":"",b-1,j,labels[t.id],t.wall,t.cpu,t.tokens);
        }
    puts("]}");
    return ferror(stdout)?3:0;
}
