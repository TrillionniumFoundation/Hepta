/* Linux x86-64 comparison runner for fixed, reviewed HIA products only.
   The same HIA routers issue the same bounded plans as on Android. */
#define _GNU_SOURCE
#include <errno.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/resource.h>
#include <time.h>
#include <unistd.h>

typedef uint64_t word;
typedef unsigned char byte;
typedef word owner(const byte *, word, byte *, word, byte *, word);
struct product { owner *entry; word bytes; };
#include "products.h"

enum { CAP=1<<20, STATE=384<<20, AREA=STATE+4096, GUARD=4096 };
#define REQUIRE(x) do { if (!(x)) { fprintf(stderr,"refused line %d\n",__LINE__); _exit(77); } } while(0)
_Static_assert(sizeof(struct stat)==144 && offsetof(struct stat,st_nlink)==16 &&
               offsetof(struct stat,st_mode)==24 && offsetof(struct stat,st_uid)==28 &&
               offsetof(struct stat,st_gid)==32, "x86-64 stat layout");
_Static_assert(sizeof(long)==8 && sizeof(void *)==8, "LP64");

static word now(void) {
    struct timespec ts;
    REQUIRE(clock_gettime(CLOCK_MONOTONIC,&ts)==0);
    return (word)ts.tv_sec*1000000000ULL+ts.tv_nsec;
}

static byte *region(size_t size) {
    byte *p=mmap(NULL,size+2*GUARD,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    REQUIRE(p!=MAP_FAILED && mprotect(p+GUARD,size,PROT_READ|PROT_WRITE)==0);
    return p+GUARD;
}

static void loaded(void) {
    for(size_t i=0;i<sizeof(products)/sizeof(*products);i++) {
        struct product p=products[i];
        if(p.entry) REQUIRE(fwrite((const void *)(uintptr_t)p.entry,1,p.bytes,stdout)==p.bytes);
    }
}

/* Translate the Android Linux call numbers and pointer slots admitted by
   the HIA router. Reject all other calls. Remap the platform-specific
   open flags and stat fields so the checked HIA code sees its expected ABI. */
static word sync_ns,sync_count;
static word issue(word *o,byte *w) {
    word a[6],mask,id=o[11];
    long nr;
    memcpy(a,o+2,sizeof(a));
    switch(id) {
#define MAP(arm,x64,m) case arm: nr=SYS_##x64; mask=m; break
        MAP(17,getcwd,1);
        MAP(26,inotify_init1,0);
        MAP(27,inotify_add_watch,2);
        MAP(32,flock,0);
        MAP(34,mkdirat,2);
        MAP(35,unlinkat,2);
        MAP(38,renameat,10);
        MAP(56,openat,2);
        MAP(57,close,0);
        MAP(61,getdents64,2);
        MAP(63,read,2);
        MAP(64,write,2);
        MAP(67,pread64,2);
        MAP(68,pwrite64,2);
        MAP(79,newfstatat,6);
        MAP(80,fstat,2);
        MAP(82,fsync,0);
        MAP(113,clock_gettime,2);
        MAP(174,getuid,0);
        MAP(276,renameat2,10);
        MAP(278,getrandom,1);
#undef MAP
        default: REQUIRE(0);
    }
    for(int i=0;i<6;i++) if(mask & (1u<<i)) {
        REQUIRE(a[i]<=STATE-65537);
        a[i]+=(uintptr_t)w;
    }
    if(id==56) a[2]=(a[2]&~0xc000ULL)|((a[2]&0xc000)<<2);
    if(id==61||id==63||id==64||id==67||id==68) REQUIRE(a[2]<=65537);
    if(id==17||id==278) REQUIRE(a[1]<=65537);
    word start=id==82?now():0;
    long rc=syscall(nr,a[0],a[1],a[2],a[3],a[4],a[5]);
    int error=errno;
    if(id==82) {
        sync_ns+=now()-start;
        sync_count++;
    }
    if(rc<0) return (word)-error;
    if(rc==0 && (id==79||id==80)) {
        void *p=(void *)(uintptr_t)a[id==80?1:2];
        struct stat s;
        memcpy(&s,p,sizeof(s));
        REQUIRE(s.st_nlink<=UINT32_MAX);
        uint32_t fields[]={s.st_mode,(uint32_t)s.st_nlink,s.st_uid,s.st_gid};
        memcpy((byte*)p+16,fields,sizeof(fields));
    }
    return (word)rc;
}

static word dispatch(word *o,byte *w) {
    REQUIRE(o[0]>0 && o[0]<sizeof(products)/sizeof(*products));
    owner *f=products[o[0]].entry;
    REQUIRE(f);
    word *v=o+2;
    for(int i=0;i<6;i+=2) {
        REQUIRE(v[i]<=AREA && v[i+1]<=AREA-v[i]);
        for(int j=0;j<i;j+=2) {
            REQUIRE(!v[i+1] || !v[j+1] || v[i]+v[i+1]<=v[j] || v[j]+v[j+1]<=v[i]);
        }
    }
    return f(w+v[0],v[1],w+v[2],v[3],w+v[4],v[5]);
}

int main(void) {
    struct rlimit stack;
    REQUIRE(getrlimit(RLIMIT_STACK,&stack)==0 && stack.rlim_cur>=8u<<20);
    REQUIRE(sysconf(_SC_PAGESIZE)==GUARD);
    byte *s=region(CAP),*out=region(CAP),*w=region(AREA);
    size_t n=fread(s,1,CAP,stdin);
    REQUIRE(feof(stdin) && !ferror(stdin) && n>=288 && n<CAP);
    REQUIRE(mprotect(s,CAP,PROT_READ)==0);
    memset(out,165,CAP);
    word *o=(word *)out;
    loaded();
    word t=now(),rc=0;
    for(int k=0;k<100000;k++) {
        rc=products[0].entry(s,n,out,CAP,w,AREA);
        if(rc==1) o[1]=dispatch(o,w);
        else if(rc==2) o[1]=issue(o,w);
        else break;
    }
    word elapsed=now()-t;
    REQUIRE(rc>=4096 && rc<=CAP);
    REQUIRE(fwrite(&elapsed,sizeof(elapsed),1,stdout)==1);
    REQUIRE(fwrite(&sync_count,sizeof(sync_count),1,stdout)==1);
    REQUIRE(fwrite(&sync_ns,sizeof(sync_ns),1,stdout)==1);
    REQUIRE(fwrite(out,1,rc,stdout)==rc);
    loaded();
    REQUIRE(fflush(stdout)==0);
    return 0;
}
