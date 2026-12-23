/* Explicit Android AArch64 static scalar owner. No libc/NDK, dynamic loader,
 * imported target code or unsealed fallback. The original 20s wall / 10s CPU /
 * 8 MiB stack / no-core boundary is retained. Unknown MFD_EXEC/statx/maps fails.
 * ABI constants: Linux v6.6 UAPI asm-generic/unistd.h, linux/stat.h, memfd.h,
 * fcntl.h and asm-generic/mman-common.h. Those APIs remain in the trusted base.
 */
#if !defined(__aarch64__) || !defined(__linux__) || !defined(__LP64__) || \
    __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__
#error "Linux little-endian AArch64 LP64 syscall ABI required"
#endif
typedef __UINT8_TYPE__ uint8_t;
typedef __UINT32_TYPE__ uint32_t;
typedef __UINT64_TYPE__ uint64_t;
typedef __UINTPTR_TYPE__ uintptr_t;
typedef __SIZE_TYPE__ size_t;
#define UINT64_C(value) value##ULL
#include "hia_arm64_static_execution_wire.h"
enum {
    SYS_FCNTL=25, SYS_FTRUNCATE=46,
    SYS_OPENAT=56, SYS_CLOSE=57, SYS_READ=63, SYS_WRITE=64, SYS_PREAD64=67,
    SYS_EXIT_GROUP=94, SYS_GETITIMER=102, SYS_SETITIMER=103,
    SYS_RT_SIGACTION=134, SYS_RT_SIGPROCMASK=135, SYS_PRCTL=167,
    SYS_GETPID=172, SYS_GETEUID=175, SYS_GETEGID=177,
    SYS_MUNMAP=215, SYS_MMAP=222, SYS_PRLIMIT64=261, SYS_MEMFD_CREATE=279,
    SYS_STATX=291, SIG_ALARM=14, SIG_UNBLOCK=1,
    LIMIT_CPU=0, LIMIT_STACK=3, LIMIT_CORE=4,
    F_ADD_SEALS=1033, F_GET_SEALS=1034, AT_EMPTY_PATH=0x1000
};
static long system_call(long number, long a0, long a1, long a2,
                        long a3, long a4, long a5) {
    register long x0 __asm__("x0") = a0;
    register long x1 __asm__("x1") = a1;
    register long x2 __asm__("x2") = a2;
    register long x3 __asm__("x3") = a3;
    register long x4 __asm__("x4") = a4;
    register long x5 __asm__("x5") = a5;
    register long x8 __asm__("x8") = number;
    __asm__ volatile("svc #0" : "+r"(x0)
                     : "r"(x1), "r"(x2), "r"(x3), "r"(x4), "r"(x5), "r"(x8)
                     : "memory", "cc");
    return x0;
}
static _Noreturn void terminate(int status) {
    (void)system_call(SYS_EXIT_GROUP, status, 0, 0, 0, 0, 0);
    __builtin_trap();
}
static int write_all(long descriptor, const char *data, size_t bytes) {
    size_t steps = 0;
    unsigned interruptions = 0;
    while (bytes) {
        if (++steps > 8192) return -1;
        long result = system_call(SYS_WRITE, descriptor, (long)(uintptr_t)data,
                                  (long)bytes, 0, 0, 0);
        if (result == -4 && ++interruptions <= 8) continue;
        if (result <= 0 || (uint64_t)result > bytes) return -1;
        data += (size_t)result;
        bytes -= (size_t)result;
    }
    return 0;
}
static _Noreturn void fail(const char *reason) {
    static const char prefix[] = "android static execution owner refusal: ";
    size_t length = 0;
    while (length < 160 && reason[length]) ++length;
    (void)write_all(2, prefix, sizeof(prefix) - 1);
    (void)write_all(2, reason, length);
    (void)write_all(2, "\n", 1);
    terminate(74);
}

static _Noreturn void fail_syscall(const char *operation,long result) {
    char message[160],digits[20];
    size_t at=0,count=0;
    while(at<100 && operation[at]) {message[at]=operation[at];++at;}
    static const char label[]=" returned ";
    for(size_t i=0;i<sizeof(label)-1;++i)message[at++]=label[i];
    uint64_t number=(uint64_t)result;
    if(result<0) {message[at++]='-';number=0-number;}
    do {digits[count++]=(char)('0'+number%10);number/=10;} while(number);
    while(count)message[at++]=digits[--count];
    message[at]=0;
    fail(message);
}

struct limit_pair { uint64_t current, maximum; };
struct kernel_timeval { long seconds, microseconds; };
struct kernel_itimerval { struct kernel_timeval interval, value; };
/* AArch64 UAPI includes the restorer field; default disposition uses no handler. */
struct kernel_sigaction { uint64_t handler, flags, restorer, mask; };
_Static_assert(sizeof(struct kernel_sigaction) == 32, "kernel sigaction");
_Static_assert(sizeof(struct kernel_itimerval) == 32, "kernel timer");
static void resource_limit(long resource, uint64_t value) {
    struct limit_pair wanted = {value, value}, actual = {0, 0};
    if (system_call(SYS_PRLIMIT64, 0, resource, (long)(uintptr_t)&wanted, 0, 0, 0)
            || system_call(SYS_PRLIMIT64, 0, resource, 0, (long)(uintptr_t)&actual, 0, 0)
            || actual.current != value || actual.maximum != value)
        fail("finite process resource limit or readback");
}
static void limits(void) {
    resource_limit(LIMIT_CPU, 10);
    resource_limit(LIMIT_STACK, UINT64_C(8388608));
    resource_limit(LIMIT_CORE, 0);
    struct kernel_sigaction action = {0, 0, 0, 0}, observed = {1, 0, 0, 0};
    uint64_t alarm_bit = UINT64_C(1) << (SIG_ALARM - 1), blocked = 0;
    if (system_call(SYS_RT_SIGACTION, SIG_ALARM, (long)(uintptr_t)&action,
                    (long)(uintptr_t)&observed, 8, 0, 0)
            || system_call(SYS_RT_SIGACTION, SIG_ALARM, 0,
                           (long)(uintptr_t)&observed, 8, 0, 0)
            || observed.handler != 0
            || system_call(SYS_RT_SIGPROCMASK, SIG_UNBLOCK,
                           (long)(uintptr_t)&alarm_bit, 0, 8, 0, 0)
            || system_call(SYS_RT_SIGPROCMASK, 0, 0, (long)(uintptr_t)&blocked, 8, 0, 0)
            || (blocked & alarm_bit)) fail("wall alarm disposition or signal mask");
    struct kernel_itimerval timer = {{0, 0}, {20, 0}}, active = {{0, 0}, {0, 0}};
    if (system_call(SYS_SETITIMER, 0, (long)(uintptr_t)&timer, 0, 0, 0, 0)
            || system_call(SYS_GETITIMER, 0, (long)(uintptr_t)&active, 0, 0, 0, 0)
            || active.interval.seconds || active.interval.microseconds
            || active.value.seconds < 0 || active.value.seconds > 20
            || active.value.microseconds < 0 || active.value.microseconds >= 1000000
            || (active.value.seconds == 0 && active.value.microseconds == 0))
        fail("finite wall timer or readback");
}


struct context { uint64_t function, arguments[6], observation[16]; };
struct context *observer_context;
extern void observe_static_leaf(struct context *,uint64_t);
_Static_assert(sizeof(struct context)==184 &&
               __builtin_offsetof(struct context,observation)==56,"original ABI context");
static unsigned char request[HIA_REQUEST_BYTES+HIA_FINAL_LIMIT+HIA_CASE_LIMIT*56];
static unsigned char observations[HIA_CASE_LIMIT*128], rx_copy[HIA_RX_LIMIT];
static char mappings[HIA_MAPS_LIMIT];
static unsigned char chunk[4096], initial_stat[256];
static struct hia_static_request subject;
static long descriptor=-1;
static uint64_t device_major,device_minor,file_inode,file_mode,file_size,process_id,stack_address;
static unsigned char ready_header[112];

static void exact_read(long fd,unsigned char *out,size_t count) {
    unsigned calls=0,interrupted=0;
    while(count) {
        if(++calls>8192)fail("bounded complete request read");
        long n=system_call(SYS_READ,fd,(long)(uintptr_t)out,(long)count,0,0,0);
        if(n==-4 && ++interrupted<=8)continue;
        if(n<=0 || (uint64_t)n>count)fail("complete request or authorization token required");
        out+=(size_t)n;count-=(size_t)n;
    }
}
static void match_authorized(const unsigned char *expected,size_t total) {
    size_t at=0;
    while(at<total) {
        size_t size=total-at;if(size>sizeof(chunk))size=sizeof(chunk);
        exact_read(0,chunk,size);
        if(!hia_static_authorization_chunk(expected,total,at,chunk,size))
            fail("authorization nonce, sealed bytes, entry or live mapping differs");
        at+=size;
    }
}
static void observe_stat(unsigned char *out) {
    static const char empty[]="";
    for(size_t i=0;i<256;++i)out[i]=0;
    if(system_call(SYS_STATX,descriptor,(long)(uintptr_t)empty,AT_EMPTY_PATH,
                   0x7ff,(long)(uintptr_t)out,0) ||
       !hia_static_statx(out,256,subject.final_bytes,
          (uint64_t)system_call(SYS_GETEUID,0,0,0,0,0,0),
          (uint64_t)system_call(SYS_GETEGID,0,0,0,0,0,0)) || system_call(SYS_FCNTL,descriptor,F_GET_SEALS,0,0,0,0)!=HIA_MEMFD_SEALS ||
       system_call(SYS_FCNTL,descriptor,1,0,0,0,0)!=1)
        fail("exact own sealed CLOEXEC memfd identity");
}
static void whole_file_readback(void) {
    unsigned char now[256];observe_stat(now);
    /* Exclude only atime; reads may update it. Mode/owner/ino/size plus ctime
       and mtime must remain the exact initially sealed inode. */
    if(!hia_bytes_equal(initial_stat+16,now+16,32) ||
       !hia_bytes_equal(initial_stat+96,now+96,48))fail("sealed file metadata changed");
    size_t at=0;
    while(at<subject.final_bytes) {
        size_t size=subject.final_bytes-at;if(size>sizeof(chunk))size=sizeof(chunk);
        long n=system_call(SYS_PREAD64,descriptor,(long)(uintptr_t)chunk,
                           (long)size,(long)at,0,0);
        if(n!=(long)size || !hia_bytes_equal(chunk,request+HIA_REQUEST_BYTES+at,size))
            fail("complete sealed file byte readback");
        at+=size;
    }
}
static size_t snapshot_maps(void) {
    static const char path[]="/proc/self/maps";
    long fd=system_call(SYS_OPENAT,-100,(long)(uintptr_t)path,02000000,0,0,0);
    if(fd<0)fail("own kernel map inventory unavailable");
    size_t bytes=0;unsigned calls=0,interruptions=0;int complete=0;
    while(bytes<sizeof(mappings) && ++calls<=512) {
        long n=system_call(SYS_READ,fd,(long)(uintptr_t)(mappings+bytes),
                           (long)(sizeof(mappings)-bytes),0,0,0);
        if(n==-4 && ++interruptions<=8)continue;
        if(!n){complete=1;break;}
        if(n<0 || (uint64_t)n>sizeof(mappings)-bytes)break;
        bytes+=(size_t)n;
    }
    long closed=system_call(SYS_CLOSE,fd,0,0,0,0,0);
    if(!complete || closed ||
       (!hia_static_maps(mappings,bytes,device_major,device_minor,file_inode,subject.map_bytes) ||
        !hia_static_stack_maps(mappings,bytes,stack_address,HIA_STACK_BYTES)))
        fail("complete actual RX mappings, offsets or sealed identity");
    return bytes;
}
static size_t loaded(void) {
    whole_file_readback();
    size_t maps=snapshot_maps();
    const volatile unsigned char *actual=(const volatile unsigned char *)(uintptr_t)subject.address;
    for(size_t i=0;i<subject.map_bytes;++i) {
        unsigned char v=actual[i];
        if(v!=request[HIA_REQUEST_BYTES+i])fail("complete live RX bytes differ");
        rx_copy[i]=v;
    }
    whole_file_readback();
    (void)maps;
    return snapshot_maps(); /* Fresh complete kernel inventory after the live read. */
}
static void frame(const char magic[8],const unsigned char *payload,size_t payload_bytes,
                  size_t maps_bytes) {
    unsigned char header[112];
    for(unsigned i=0;i<8;++i)header[i]=(unsigned char)magic[i];
    const uint64_t words[13]={payload_bytes,maps_bytes,subject.map_bytes,device_major,
        device_minor,file_inode,HIA_MEMFD_SEALS,subject.address+subject.entry_offset,process_id,file_mode,file_size,stack_address,HIA_STACK_BYTES};
    for(unsigned i=0;i<13;++i)hia_put64(header+8+i*8,words[i]);
    if(hia_bytes_equal((const unsigned char *)magic,(const unsigned char *)"HIAARDY1",8))
        for(size_t i=0;i<sizeof(header);++i)ready_header[i]=header[i];
    if(write_all(1,(const char *)header,sizeof(header)) ||
       write_all(1,(const char *)payload,payload_bytes) ||
       write_all(1,mappings,maps_bytes) ||
       write_all(1,(const char *)rx_copy,(size_t)subject.map_bytes))fail("complete owner frame output");
}
int observer_main(void) {
    limits();
    if(system_call(SYS_PRCTL,38,1,0,0,0,0) || system_call(SYS_PRCTL,39,0,0,0,0,0)!=1 ||
       system_call(SYS_PRCTL,4,0,0,0,0,0) || system_call(SYS_PRCTL,3,0,0,0,0,0)!=0)
        fail("NoNewPrivs/nondumpable readback");
    process_id=(uint64_t)system_call(SYS_GETPID,0,0,0,0,0,0);
    if(!process_id)fail("owned process identity");
    exact_read(0,request,HIA_REQUEST_BYTES);
    if(!hia_static_header(request,HIA_REQUEST_BYTES,&subject))fail("finite request header");
    size_t payload_bytes=(size_t)subject.final_bytes+(size_t)subject.cases*56;
    exact_read(0,request+HIA_REQUEST_BYTES,payload_bytes);
    if(!hia_static_elf(request+HIA_REQUEST_BYTES,(size_t)subject.final_bytes,&subject) ||
       !hia_static_cases(request+HIA_REQUEST_BYTES+subject.final_bytes,(size_t)subject.cases*56,&subject))
        fail("exact supplied final ELF or scalar arguments");
    static const char name[]="hia-arm64-static-final";
    /* Explicit executable sealing support is required; no disk or noexec
       fallback is tried after a kernel/SELinux refusal. */
    descriptor=system_call(SYS_MEMFD_CREATE,(long)(uintptr_t)name,0x13,0,0,0,0);
    if(descriptor<0)fail_syscall("memfd_create(MFD_EXEC|CLOEXEC|ALLOW_SEALING)",descriptor);
    long setup=system_call(SYS_FTRUNCATE,descriptor,(long)subject.final_bytes,0,0,0,0);
    if(setup)fail_syscall("ftruncate(whole supplied final)",setup);
    if(write_all(descriptor,(const char *)request+HIA_REQUEST_BYTES,(size_t)subject.final_bytes))
        fail("bounded whole supplied final memfd write");
    /* This explicit Android owner keeps the kernel-created anonymous mode.
       EXEC seals its execution bits; all six seals protect the file/extent.
       They do not forbid MAP_PRIVATE COW: loaded() checks the complete
       actual RX interval and its maps before GO, before calls and after. */
    setup=system_call(SYS_FCNTL,descriptor,F_ADD_SEALS,HIA_MEMFD_SEALS,0,0,0);
    if(setup)fail_syscall("fcntl(F_ADD_SEALS,63)",setup);
    observe_stat(initial_stat);
    device_major=hia_u32le(initial_stat+136);device_minor=hia_u32le(initial_stat+140);
    file_inode=hia_u64le(initial_stat+32);file_mode=hia_u16le(initial_stat+28);
    file_size=hia_u64le(initial_stat+40);
    whole_file_readback();
    long address=system_call(SYS_MMAP,(long)subject.address,(long)subject.map_bytes,5,
                              0x100002,descriptor,0);
    if(address!=(long)subject.address)fail("private RX MAP_FIXED_NOREPLACE at exact static address");
    long stack=system_call(SYS_MMAP,0,HIA_STACK_BYTES,3,0x22,-1,0);
    if(stack<=0 || (uint64_t)stack>(uint64_t)-1-HIA_STACK_BYTES || (uint64_t)stack%16)
        fail("one private bounded anonymous nonexecutable caller stack");
    stack_address=(uint64_t)stack;
    volatile unsigned char *stack_memory=(volatile unsigned char *)(uintptr_t)stack_address;
    for(size_t i=0;i<HIA_STACK_BYTES;++i)stack_memory[i]=0;
    size_t maps=loaded();
    frame("HIAARDY1",request,HIA_REQUEST_BYTES+payload_bytes,maps);
    /* The parent verifies this live READY echo and runs all five fresh SMT
       obligations before writing this token to this same owned stdin. */
    unsigned char go[16],last;
    exact_read(0,go,sizeof(go));
    if(!hia_static_authorization_prefix(go,sizeof(go)))fail("exact fresh authorization prefix");
    /* The host acknowledges this exact READY, including its fresh nonce,
       complete sealed file, entry, actual RX and private stack identities. */
    match_authorized(ready_header,sizeof(ready_header));
    match_authorized(request,HIA_REQUEST_BYTES+payload_bytes);
    match_authorized((const unsigned char *)mappings,maps);
    match_authorized(rx_copy,(size_t)subject.map_bytes);
    if(system_call(SYS_READ,0,(long)(uintptr_t)&last,1,0,0,0)!=0)
        fail("fresh exact authorization followed by EOF required");
    (void)loaded(); /* Full bytes/mapping/descriptor again at the actual call boundary. */
    for(size_t i=0;i<subject.cases;++i) {
        struct context context;
        volatile unsigned char *zero=(volatile unsigned char *)&context;
        for(size_t j=0;j<sizeof(context);++j)zero[j]=0;
        context.function=subject.address+subject.entry_offset;
        const unsigned char *row=request+HIA_REQUEST_BYTES+subject.final_bytes+i*56;
        for(size_t j=0;j<6;++j)context.arguments[j]=hia_u64le(row+j*8);
        for(size_t j=0;j<HIA_STACK_BYTES;++j)stack_memory[j]=0;
        observe_static_leaf(&context,stack_address+HIA_STACK_BYTES);
        if(context.observation[0]!=hia_u64le(row+48) ||
           context.observation[1]!=context.observation[2] ||
           context.observation[1]!=stack_address+HIA_STACK_BYTES-96 || context.observation[1]%16 ||
           context.observation[14]!=context.observation[15])fail("full x0/SP/x18 observation");
        for(size_t reg=19;reg<=29;++reg)
            if(context.observation[reg-16]!=(UINT64_C(0x13579bdf24680000)|reg))
                fail("integer callee state");
        for(size_t j=0;j<16;++j)hia_put64(observations+i*128+j*8,context.observation[j]);
    }
    maps=loaded();
    if(system_call(SYS_MUNMAP,(long)subject.address,(long)subject.map_bytes,0,0,0,0) ||
       system_call(SYS_MUNMAP,(long)stack_address,HIA_STACK_BYTES,0,0,0,0) ||
       system_call(SYS_CLOSE,descriptor,0,0,0,0,0))fail("owned mapping and descriptor cleanup");
    descriptor=-1;
    frame("HIAADON1",observations,(size_t)subject.cases*128,maps);
    return 0;
}
