#define _GNU_SOURCE
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <sched.h>
#include <time.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include "frozen.h"

#if !defined(__x86_64__) || !defined(__linux__) || !defined(__LP64__)
#error This harness requires Linux x86-64 LP64
#endif
#define CHECK(ok) do { if (!(ok)) { fprintf(stderr,"check failed at line %d\n",__LINE__); exit(2); } } while (0)
typedef uint64_t u64;
typedef u64 (__attribute__((sysv_abi)) *choose_fn)(u64,u64,u64,u64,u64,u64);
extern u64 checked_call(choose_fn, const u64 *);
static u64 cases[ROWS][7];
struct image {
    int fd;
    const unsigned char *ref;
    size_t len;
    unsigned char *map;
    choose_fn choose;
};
enum { SEALS = F_SEAL_SEAL | F_SEAL_GROW | F_SEAL_SHRINK | F_SEAL_WRITE };

static void verify_image(const struct image *img) {
    struct stat st;
    CHECK(!fstat(img->fd, &st) && st.st_size == (off_t)img->len);
    CHECK(fcntl(img->fd,F_GET_SEALS) == SEALS);
    FILE *maps = fopen("/proc/self/maps","r");
    CHECK(maps);
    char *line = NULL;
    size_t cap = 0, matches = 0;
    while (getline(&line,&cap,maps) >= 0) {
        unsigned long lo, hi, offset, inode;
        unsigned ma, mi;
        char perm[5] = {0};
        CHECK(sscanf(line,"%lx-%lx %4s %lx %x:%x %lu",&lo,&hi,perm,&offset,&ma,&mi,&inode) == 7);
        if (ma == major(st.st_dev) && mi == minor(st.st_dev) && inode == st.st_ino) {
            CHECK(lo == (uintptr_t)img->map && hi > lo && hi-lo == (unsigned long)sysconf(_SC_PAGESIZE));
            CHECK(!strcmp(perm,"r-xp") && offset == 0);
            ++matches;
        }
    }
    CHECK(feof(maps) && !ferror(maps));
    free(line);
    CHECK(!fclose(maps) && matches == 1 && !memcmp(img->map,img->ref,img->len));
}

static struct image load_fixed(const unsigned char *ref, size_t len, size_t entry) {
    int fd = memfd_create("fixed-hia-selector", MFD_CLOEXEC | MFD_ALLOW_SEALING);
    CHECK(fd >= 0 && len < 4096 && entry < len && write(fd,ref,len) == (ssize_t)len);
    CHECK(!fcntl(fd,F_ADD_SEALS,SEALS));
    unsigned char *base = mmap(NULL,len,PROT_READ|PROT_EXEC,MAP_PRIVATE,fd,0);
    CHECK(base != MAP_FAILED);
    struct image img = {fd,ref,len,base,NULL};
    verify_image(&img);
    /* The Linux x86-64 SysV ABI represents function and data addresses identically. */
    void *address = base + entry;
    _Static_assert(sizeof(img.choose)==sizeof(address),"unexpected LP64 function pointer");
    memcpy(&img.choose,&address,sizeof(address));
    return img;
}

static u64 oracle(const u64 *a) {
    const __uint128_t none = ((__uint128_t)1) << 65;
    const __uint128_t p = a[1] && a[1]!=UINT64_MAX && a[3]!=UINT64_MAX ? (__uint128_t)a[1]+a[3] : none;
    const __uint128_t l = a[2] && a[2]!=UINT64_MAX && a[4]!=UINT64_MAX ? (__uint128_t)a[2]+a[4] : none;
    if (!a[5] || a[5]>a[0] || a[0]==UINT64_MAX || p==l) return 0;
    if (p<l && p<=a[0]-a[5]) return 1;
    if (l<p && l<=a[0]-a[5]) return 2;
    return 0;
}

static u64 now_ns(void) {
    struct timespec t;
    CHECK(!clock_gettime(CLOCK_MONOTONIC_RAW,&t) && t.tv_sec>=0 && t.tv_nsec>=0);
    return (u64)t.tv_sec*UINT64_C(1000000000)+(u64)t.tv_nsec;
}

static void cpu_check(int cpu) {
    cpu_set_t set;
    CHECK(!sched_getaffinity(0,sizeof(set),&set) && CPU_COUNT(&set)==1 &&
          CPU_ISSET(cpu,&set) && sched_getcpu()==cpu);
}

__attribute__((noinline,noclone))
static u64 batch(choose_fn fn) {
    u64 checksum = 0;
    for (unsigned k=0;k<PASSES;k++) {
        for (unsigned i=0;i<ROWS;i++) {
            const u64 *a = cases[i];
            u64 result = fn(a[0],a[1],a[2],a[3],a[4],a[5]);
            checksum += (i+UINT64_C(1))*result;
        }
    }
    return checksum;
}

static void all_cases(struct image img[ARMS]) {
    for (size_t i=0;i<ROWS;i++) {
        const u64 *a = cases[i];
        CHECK(oracle(a)==a[6]);
        for (int j=0;j<ARMS;j++) {
            CHECK(checked_call(img[j].choose,a)==a[6]);
            CHECK(img[j].choose(a[0],a[1],a[2],a[3],a[4],a[5])==a[6]);
        }
    }
}

int main(int argc,char **argv) {
    CHECK(argc==2 && (!strcmp(argv[1],"1") || !strcmp(argv[1],"8")));
    int cpu = argv[1][0]-'0';
    struct rlimit core = {0,0};
    CHECK(!setrlimit(RLIMIT_CORE,&core));
    cpu_set_t set;
    CPU_ZERO(&set);
    CPU_SET(cpu,&set);
    CHECK(!sched_setaffinity(0,sizeof(set),&set));
    cpu_check(cpu);
    CHECK(fread(cases,sizeof(cases),1,stdin)==1 && fgetc(stdin)==EOF && !ferror(stdin));
    u64 expected = 0;
    for (unsigned i=0;i<ROWS;i++) {
        if (oracle(cases[i])!=cases[i][6]) return 7;
        expected += (i+UINT64_C(1))*cases[i][6];
    }
    expected *= PASSES;
    CHECK(expected==EXPECTED);
    struct image img[ARMS];
    /* Reverse creation order on CPU 8. Every arm gets its own sealed RX page. */
    for (int j=0;j<ARMS;j++) {
        int id = cpu==8 ? ARMS-1-j : j;
        img[id] = load_fixed(code[id],length[id],entry_offset[id]);
    }
    all_cases(img);
    static const int position[ARMS] = {0,1,5,2,4,3};
    for (int round=-WARM;round<ROUNDS;round++) {
        u64 elapsed[ARMS], checks[ARMS];
        unsigned seen=0;
        for (int j=0;j<ARMS;j++) {
            int slot = cpu==8 ? ARMS-1-j : j;
            int id = (position[slot]+round+ARMS)%ARMS;
            CHECK(id>=0 && id<ARMS && !(seen & (1u << id)));
            seen |= 1u << id;
            cpu_check(cpu);
            u64 start = now_ns();
            checks[id] = batch(img[id].choose);
            u64 finish = now_ns();
            cpu_check(cpu);
            CHECK(finish>start && checks[id]==expected);
            elapsed[id] = finish-start;
            if (round>=0)
                printf("%d %d %d %" PRIu64 " %" PRIu64 "\n",
                       round,j,id,elapsed[id],checks[id]);
        }
        CHECK(seen==(1u << ARMS)-1u);
    }
    all_cases(img);
    for (int j=0;j<ARMS;j++) {
        verify_image(&img[j]);
        CHECK(!munmap(img[j].map,img[j].len) && !close(img[j].fd));
    }
    cpu_check(cpu);
    return 0;
}
