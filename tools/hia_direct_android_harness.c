/* Android caller and Linux kernel observer. The business instructions are the
 * unchanged, directly emitted HIA object. This bounded owner/observer has no
 * libc startup or allocator: Android Scudo reserves more than the original
 * 256 MiB address-space budget before a dynamically linked child can run.
 * The owner sets every original limit BEFORE exec of the actual child. */
#include <stddef.h>
#include <stdint.h>
#include <elf.h>
#include <asm/unistd.h>

extern uint64_t digest(uint8_t, size_t, size_t) __attribute__((visibility("hidden")));
extern const unsigned char __hia_arm_payload_begin[] __attribute__((visibility("hidden")));
extern const unsigned char __hia_arm_payload_end[] __attribute__((visibility("hidden")));
#define AS_LIMIT UINT64_C(268435456)
#define WALL_LIMIT UINT64_C(3000000000)
#define CLEANUP_RESERVE UINT64_C(250000000)
#define WORK_LIMIT (WALL_LIMIT-CLEANUP_RESERVE)
#define AT_FDCWD_VALUE (-100)
#define OPEN_RDONLY_CLOEXEC 02000000
#define EINTR_VALUE 4
#define ESRCH_VALUE 3
#define ECHILD_VALUE 10
#define SIGKILL_VALUE 9
#define SIGCHLD_VALUE 17
#define RLIMIT_CPU_VALUE 0
#define RLIMIT_CORE_VALUE 4
#define RLIMIT_AS_VALUE 9
#define WNOHANG_VALUE 1

struct kernel_timespec { int64_t sec, nsec; };
struct kernel_rlimit { uint64_t current, maximum; };
struct kernel_stat {
    uint64_t dev, ino;
    uint32_t mode, nlink, uid, gid;
    uint64_t rdev, pad1;
    int64_t size;
    int32_t blksize, pad2;
    int64_t blocks, atime; uint64_t atime_nsec;
    int64_t mtime; uint64_t mtime_nsec;
    int64_t ctime; uint64_t ctime_nsec;
    uint32_t unused4, unused5;
};
struct kernel_rusage {
    int64_t user_sec, user_usec, system_sec, system_usec, maxrss;
    int64_t remaining[13];
};
_Static_assert(sizeof(struct kernel_stat)==128, "AArch64 Linux stat ABI");
_Static_assert(offsetof(struct kernel_stat, mtime)==88, "AArch64 Linux stat times");
_Static_assert(sizeof(struct kernel_rusage)==144, "AArch64 Linux rusage ABI");

static long last_error;
static uint64_t page_size;
static char **process_environment;
static long call6(long n,long a,long b,long c,long d,long e,long f) {
    register long x0 __asm__("x0")=a, x1 __asm__("x1")=b, x2 __asm__("x2")=c;
    register long x3 __asm__("x3")=d, x4 __asm__("x4")=e, x5 __asm__("x5")=f;
    register long x8 __asm__("x8")=n;
    __asm__ volatile("svc #0" : "+r"(x0)
                     : "r"(x1),"r"(x2),"r"(x3),"r"(x4),"r"(x5),"r"(x8)
                     : "memory","cc");
    if (x0<0 && x0>=-4095) last_error=-x0;
    return x0;
}
#define CALL0(n) call6((n),0,0,0,0,0,0)
#define CALL1(n,a) call6((n),(long)(a),0,0,0,0,0)
#define CALL2(n,a,b) call6((n),(long)(a),(long)(b),0,0,0,0)
#define CALL3(n,a,b,c) call6((n),(long)(a),(long)(b),(long)(c),0,0,0)
#define CALL4(n,a,b,c,d) call6((n),(long)(a),(long)(b),(long)(c),(long)(d),0,0)
__attribute__((noreturn)) static void finish(int code) {
    CALL1(__NR_exit_group,code); for (;;) __asm__ volatile("brk #0");
}
/* Compiler-emitted structure copies also use these bounded, freestanding loops. */
void *memcpy(void *to,const void *from,size_t size) {
    unsigned char *d=to;const unsigned char *s=from;
    for (size_t n=0;n<size;++n)d[n]=s[n];return to;
}
void *memset(void *to,int value,size_t size) {
    unsigned char *d=to;for(size_t n=0;n<size;++n)d[n]=(unsigned char)value;return to;
}
static int same(const void *a,const void *b,size_t size) {
    const unsigned char *x=a,*y=b;
    for(size_t n=0;n<size;++n)if(x[n]!=y[n])return 0;return 1;
}
static size_t text_length(const char *s) {size_t n=0;while(s[n])++n;return n;}
static int equal_text(const char *a,const char *b) {
    size_t n=text_length(a);return n==text_length(b)&&same(a,b,n);
}
static void write_all(int fd,const void *bytes,size_t size) {
    const unsigned char *p=bytes;
    while(size) {
        long n=CALL3(__NR_write,fd,p,size);
        if(n==-EINTR_VALUE)continue;
        if(n<=0 || (uint64_t)n>size)finish(125);
        p+=n;size-=(size_t)n;
    }
}
static size_t decimal(char *out,uint64_t n) {
    char rev[32];size_t used=0;
    do {rev[used++]=(char)('0'+n%10);n/=10;}while(n);
    for(size_t i=0;i<used;++i)out[i]=rev[used-1-i];return used;
}
static void need(int ok,const char *why) {
    if(ok)return;
    char error[32];size_t count=decimal(error,(uint64_t)last_error);
    write_all(2,"HIA_ANDROID_CONTROL: ",21);write_all(2,why,text_length(why));
    write_all(2," errno=",7);write_all(2,error,count);write_all(2,"\n",1);finish(125);
}
static uint64_t number(const char *p) {
    need(*p!=0,"unsigned argument");uint64_t n=0;
    while(*p) {
        need(*p>='0'&&*p<='9',"numeric argument");
        unsigned d=(unsigned)(*p++-'0');
        need(n<=(UINT64_MAX-d)/10,"numeric argument overflow");n=n*10+d;
    }
    return n;
}
static uint64_t now_ns(void) {
    struct kernel_timespec t;
    need(CALL2(__NR_clock_gettime,1,&t)==0 && t.sec>=0 && t.nsec>=0 && t.nsec<1000000000,
         "monotonic clock");
    return (uint64_t)t.sec*UINT64_C(1000000000)+(uint64_t)t.nsec;
}
static void full_read(int fd,void *bytes,size_t size,uint64_t at) {
    unsigned char *p=bytes;
    while(size) {
        long n=CALL4(__NR_pread64,fd,p,size,at);
        if(n==-EINTR_VALUE)continue;
        need(n>0&&(uint64_t)n<=size,"complete positional file read");
        p+=n;size-=(size_t)n;at+=(uint64_t)n;
    }
}
static struct kernel_rlimit limit(unsigned kind,uint64_t expected) {
    struct kernel_rlimit r;
    need(CALL4(__NR_prlimit64,0,kind,0,&r)==0 &&
         r.current==expected && r.maximum==expected,"original child limit missing");
    return r;
}
static void set_limit(unsigned kind,uint64_t expected) {
    struct kernel_rlimit r={expected,expected};
    need(CALL4(__NR_prlimit64,0,kind,&r,0)==0,"set original child limit");
}
struct writer {char bytes[8192];size_t used;};
static struct writer output;
static void flush_output(void) {
    write_all(1,output.bytes,output.used);output.used=0;
}
static void emit(const char *p,size_t size) {
    while(size) {
        size_t take=sizeof(output.bytes)-output.used;if(take>size)take=size;
        memcpy(output.bytes+output.used,p,take);output.used+=take;p+=take;size-=take;
        if(output.used==sizeof(output.bytes))flush_output();
    }
}
static void text(const char *p){emit(p,text_length(p));}
static void unsigned_number(uint64_t n) {char raw[32];size_t size=decimal(raw,n);emit(raw,size);}
static void key_number(const char *key,uint64_t n) {
    text(",\"");text(key);text("\":");unsigned_number(n);
}
static void key_signed(const char *key,int64_t value) {
    text(",\"");text(key);text("\":");
    if(value<0){text("-");unsigned_number((uint64_t)(-(value+1))+1);}
    else unsigned_number((uint64_t)value);
}
static void key_boolean(const char *key,int value) {
    text(",\"");text(key);text("\":");text(value?"true":"false");
}
static void key_limits(const char *key,struct kernel_rlimit r) {
    text(",\"");text(key);text("\":[");unsigned_number(r.current);text(",");
    unsigned_number(r.maximum);text("]");
}
static void hex(const unsigned char *p,size_t size) {
    static const char alphabet[]="0123456789abcdef";
    for(size_t i=0;i<size;++i){char b[2]={alphabet[p[i]>>4],alphabet[p[i]&15]};emit(b,2);}
}
static int digit(char c,unsigned base) {
    if(c>='0'&&c<='9')return c-'0';
    if(base==16&&c>='a'&&c<='f')return c-'a'+10;
    if(base==16&&c>='A'&&c<='F')return c-'A'+10;
    return -1;
}
static uint64_t field(const char **p,const char *end,unsigned base) {
    uint64_t n=0;size_t digits=0;
    while(*p<end) {
        int d=digit(**p,base);if(d<0)break;
        need(n<=(UINT64_MAX-(unsigned)d)/base,"mapping field overflow");
        n=n*base+(unsigned)d;++*p;++digits;
    }
    need(digits>0,"mapping numeric field");return n;
}
static void spaces(const char **p,const char *end) {
    need(*p<end&&(**p==' '||**p=='\t'),"mapping field separator");
    while(*p<end&&(**p==' '||**p=='\t'))++*p;
}
struct mapping {
    uint64_t begin,end,offset,inode,major,minor,total;
    unsigned found;
    char permission[4];
};
static void map_line(struct mapping *map,const char *line,size_t size,
                     uintptr_t begin,uintptr_t end) {
    const char *p=line,*stop=line+size;
    uint64_t lo=field(&p,stop,16);need(p<stop&&*p++=='-',"mapping interval");
    uint64_t hi=field(&p,stop,16);need(lo<hi&&UINT64_MAX-map->total>=hi-lo,"mapping size");
    map->total+=hi-lo;spaces(&p,stop);need(stop-p>=4,"mapping permissions");
    char permission[4];memcpy(permission,p,4);p+=4;spaces(&p,stop);
    uint64_t offset=field(&p,stop,16);spaces(&p,stop);
    uint64_t major=field(&p,stop,16);need(p<stop&&*p++==':',"mapping device");
    uint64_t minor=field(&p,stop,16);spaces(&p,stop);
    uint64_t inode=field(&p,stop,10);
    need(p==stop||*p==' '||*p=='\t',"mapping inode terminator");
    if(lo<=begin&&end<=hi) {
        need(!map->found,"ambiguous loaded payload");map->found=1;
        map->begin=lo;map->end=hi;map->offset=offset;map->inode=inode;
        map->major=major;map->minor=minor;memcpy(map->permission,permission,4);
    }
}
static struct mapping observe_mapping(uintptr_t begin,uintptr_t end) {
    long fd=CALL4(__NR_openat,AT_FDCWD_VALUE,"/proc/self/maps",OPEN_RDONLY_CLOEXEC,0);
    need(fd>=0,"actual mapping observation");
    char block[4096],line[8192];size_t used=0,total=0;struct mapping map={0};
    for(;;) {
        long n=CALL3(__NR_read,fd,block,sizeof(block));
        if(n==-EINTR_VALUE)continue;
        need(n>=0&&(uint64_t)n<=sizeof(block),"complete mapping inventory");
        if(!n)break;
        need(total<=8u*1024*1024-(size_t)n,"bounded mapping inventory");total+=(size_t)n;
        for(long i=0;i<n;++i) {
            if(block[i]=='\n'){map_line(&map,line,used,begin,end);used=0;}
            else {need(used<sizeof(line),"complete mapping line");line[used++]=block[i];}
        }
    }
    need(!used&&CALL1(__NR_close,fd)==0&&map.found,"complete mapping inventory");
    need(map.total<=AS_LIMIT,"mapped address space exceeds original limit");
    return map;
}
static uint64_t device_major(uint64_t dev) {
    return ((dev>>8)&0xfff)|((dev>>32)&UINT64_C(0xfffff000));
}
static uint64_t device_minor(uint64_t dev) {
    return (dev&0xff)|((dev>>12)&UINT64_C(0xffffff00));
}
static int child(const char *byte_arg,const char *size_arg) {
    struct kernel_rlimit cpu=limit(RLIMIT_CPU_VALUE,2),address=limit(RLIMIT_AS_VALUE,AS_LIMIT);
    struct kernel_rlimit core=limit(RLIMIT_CORE_VALUE,0);
    int parent_death_signal=0;
    need(CALL2(__NR_prctl,2,&parent_death_signal)==0&&parent_death_signal==SIGKILL_VALUE,
         "original owned parent-death signal missing");
    uint64_t byte=number(byte_arg),count=number(size_arg);
    need(byte<=255&&count<=1024,"closed shipping SHA request bounds");
    uintptr_t begin=(uintptr_t)__hia_arm_payload_begin,end=(uintptr_t)__hia_arm_payload_end;
    need(end>begin&&end-begin<=1u<<20,"closed shipping payload extent");size_t length=end-begin;
    long fd=CALL4(__NR_openat,AT_FDCWD_VALUE,"/proc/self/exe",OPEN_RDONLY_CLOEXEC,0);
    need(fd>=0,"actual executable descriptor");struct kernel_stat before,after;
    need(CALL2(__NR_fstat,fd,&before)==0&&(before.mode&0170000)==0100000&&
         before.size>=64&&before.size<=64<<20,"actual executable identity");
    struct mapping map=observe_mapping(begin,end);
    need(same(map.permission,"r-xp",4)&&map.inode==before.ino&&
         map.major==device_major(before.dev)&&map.minor==device_minor(before.dev),
         "RX mapping is not the actual executable inode");
    need(UINT64_MAX-map.offset>=begin-map.begin,"payload offset overflow");
    uint64_t file_offset=map.offset+begin-map.begin;
    need(file_offset<=(uint64_t)before.size&&length<=(uint64_t)before.size-file_offset,
         "payload file extent");
    Elf64_Ehdr eh;full_read((int)fd,&eh,sizeof(eh),0);
    need(same(eh.e_ident,ELFMAG,SELFMAG)&&eh.e_ident[EI_CLASS]==ELFCLASS64&&
         eh.e_ident[EI_DATA]==ELFDATA2LSB&&eh.e_type==ET_DYN&&eh.e_machine==EM_AARCH64&&
         eh.e_phentsize==sizeof(Elf64_Phdr)&&eh.e_phnum>0&&eh.e_phnum<=4096&&
         eh.e_phoff<=(uint64_t)before.size&&
         eh.e_phnum<=((uint64_t)before.size-eh.e_phoff)/sizeof(Elf64_Phdr),
         "actual Android PIE header");
    uint64_t vaddr=0;unsigned load_found=0;
    for(unsigned i=0;i<eh.e_phnum;++i) {
        Elf64_Phdr ph;full_read((int)fd,&ph,sizeof(ph),eh.e_phoff+i*sizeof(ph));
        need(ph.p_type!=PT_INTERP,"unexpected dynamic linker");
        if(ph.p_type==PT_LOAD&&ph.p_offset<=file_offset&&
           file_offset-ph.p_offset<=ph.p_filesz&&length<=ph.p_filesz-(file_offset-ph.p_offset)) {
            need(!load_found&&ph.p_flags==(PF_R|PF_X),"unique file-backed RX load");
            load_found=1;vaddr=ph.p_vaddr+file_offset-ph.p_offset;
        }
    }
    need(load_found&&begin>=vaddr,"load bias");
    long allocation=call6(__NR_mmap,0,(long)(length*2),3,0x22,-1,0);
    need(!(allocation<0&&allocation>=-4095),"bounded readback allocation");
    unsigned char *file=(void*)(uintptr_t)allocation,*snapshot=file+length;
    full_read((int)fd,file,length,file_offset);memcpy(snapshot,(const void*)begin,length);
    need(same(file,snapshot,length),"full loaded payload before actual entry");
    unsigned char result[32];
    for(size_t word=0;word<4;++word) {
        uint64_t value=digest((uint8_t)byte,(size_t)count,word);
        for(size_t j=0;j<8;++j)result[word*8+j]=(unsigned char)(value>>(8*j));
    }
    need(same(file,(const void*)begin,length),"full loaded payload after actual entry");
    need(CALL2(__NR_fstat,fd,&after)==0&&before.dev==after.dev&&before.ino==after.ino&&
         before.size==after.size&&before.mtime==after.mtime&&before.mtime_nsec==after.mtime_nsec&&
         before.ctime==after.ctime&&before.ctime_nsec==after.ctime_nsec,
         "executable changed during invocation");
    text("{\"kind\":\"child\",\"machine\":\"aarch64\"");
    key_number("pid",(uint64_t)CALL0(__NR_getpid));key_number("ppid",(uint64_t)CALL0(__NR_getppid));
    key_number("byte",byte);key_number("size",count);key_number("page_size",page_size);
    key_number("parent_death_signal",(uint64_t)parent_death_signal);
    key_number("payload_bytes",length);key_number("payload_address",begin);
    key_number("entry_address",(uintptr_t)digest);key_number("load_bias",begin-vaddr);
    key_number("payload_vaddr",vaddr);key_number("payload_file_offset",file_offset);
    key_number("mapping_start",map.begin);key_number("mapping_end",map.end);
    key_number("mapping_file_offset",map.offset);key_number("device",before.dev);
    key_number("inode",before.ino);key_number("file_bytes",(uint64_t)before.size);
    key_number("mapped_address_space_bytes_before_readback",map.total);
    text(",\"protection\":\"r-xp\",\"readback_before_entry\":true,\"readback_after_entry\":true");
    key_limits("cpu_limit_seconds",cpu);key_limits("address_space_limit_bytes",address);
    key_limits("core_limit_bytes",core);text(",\"payload_before_hex\":\"");hex(snapshot,length);
    text("\",\"payload_after_hex\":\"");hex((const unsigned char*)begin,length);
    text("\",\"digest\":\"");hex(result,sizeof(result));text("\"}\n");flush_output();
    need(CALL2(__NR_munmap,allocation,length*2)==0&&CALL1(__NR_close,fd)==0,"child readback cleanup");
    return 0;
}
static int main_request(int argc,char **argv) {
    if(argc==4&&equal_text(argv[1],"--child"))return child(argv[2],argv[3]);
    need(argc==3,"expected byte and count");
    need(number(argv[1])<=255&&number(argv[2])<=1024,"input bounds");
    char executable[8192];
    long length=CALL4(__NR_readlinkat,AT_FDCWD_VALUE,"/proc/self/exe",executable,sizeof(executable)-1);
    need(length>0&&(uint64_t)length<sizeof(executable)-1,"exact executable path");executable[length]=0;
    long owner_pid=CALL0(__NR_getpid);need(owner_pid>0,"owned parent identity");
    uint64_t started=now_ns();need(UINT64_MAX-started>=WALL_LIMIT,"owner deadline range");
    uint64_t work_deadline=started+WORK_LIMIT,overall_deadline=started+WALL_LIMIT;
    long pid=call6(__NR_clone,SIGCHLD_VALUE,0,0,0,0,0);
    need(pid>=0,"fork child");
    if(!pid) {
        need(CALL4(__NR_prctl,1,SIGKILL_VALUE,0,0)==0&&CALL0(__NR_getppid)==owner_pid,
             "owned parent-death signal and parent identity");
        need(CALL0(__NR_setsid)>=0,"owned child process group");
        set_limit(RLIMIT_CORE_VALUE,0);set_limit(RLIMIT_CPU_VALUE,2);set_limit(RLIMIT_AS_VALUE,AS_LIMIT);
        long null=CALL4(__NR_openat,AT_FDCWD_VALUE,"/dev/null",OPEN_RDONLY_CLOEXEC,0);
        need(null>=0,"child stdin");
        if(null!=0)need(CALL3(__NR_dup3,null,0,0)>=0&&CALL1(__NR_close,null)==0,"child stdin");
        char *args[]={executable,"--child",argv[1],argv[2],0};
        CALL3(__NR_execve,executable,args,process_environment);finish(126);
    }
    int status=0,timed_out=0,reaped=0,kill_attempted=0,pid_kill_attempted=0;
    long group_kill_result=0,pid_kill_result=0,wait_error=0;
    struct kernel_rusage usage={0};
    /* The 250 ms cleanup reserve is INSIDE the unchanged three-second wall
     * ceiling. Only 2.75 seconds are available for normal child work. */
    for(;;) {
        uint64_t tick=now_ns();
        if(!kill_attempted&&(tick>=work_deadline||wait_error)) {
            timed_out=tick>=work_deadline;kill_attempted=1;
            group_kill_result=CALL2(__NR_kill,-pid,SIGKILL_VALUE);
            if(group_kill_result==-ESRCH_VALUE) {
                pid_kill_attempted=1;pid_kill_result=CALL2(__NR_kill,pid,SIGKILL_VALUE);
            }
        }
        long got=CALL4(__NR_wait4,pid,&status,WNOHANG_VALUE,&usage);
        if(got==pid){reaped=1;break;}
        if(got<0&&got!=-EINTR_VALUE) {
            wait_error=-got;
            if(kill_attempted)break;
            continue;
        }
        need(got==0||got==-EINTR_VALUE,"wait exact owned child");
        tick=now_ns();if(tick>=overall_deadline)break;
        uint64_t next=kill_attempted?overall_deadline:work_deadline;
        if(tick>=next)continue;
        uint64_t delay_ns=next-tick;if(delay_ns>1000000)delay_ns=1000000;
        struct kernel_timespec delay={0,(int64_t)delay_ns};CALL2(__NR_nanosleep,&delay,0);
    }
    int extra_status=0;
    int echild=reaped&&CALL4(__NR_wait4,-1,&extra_status,WNOHANG_VALUE,0)==-ECHILD_VALUE;
    long group_probe=CALL2(__NR_kill,-pid,0);
    int group_empty=group_probe==-ESRCH_VALUE;
    int kill_valid=!kill_attempted||
        ((group_kill_result==0||group_kill_result==-ESRCH_VALUE)&&
         (!pid_kill_attempted||pid_kill_result==0||pid_kill_result==-ESRCH_VALUE));
    uint64_t elapsed=now_ns()-started;
    int code=reaped?((status&0x7f)==0?((status>>8)&255):128+(status&0x7f)):125;
    int cleanup_complete=reaped&&echild&&group_empty;
    int complete=!timed_out&&!wait_error&&kill_valid&&code==0&&cleanup_complete&&elapsed<=WALL_LIMIT;
    text("{\"kind\":\"owner\"");key_number("pid",(uint64_t)owner_pid);
    key_number("child_pid",(uint64_t)pid);key_number("returncode",(uint64_t)code);
    key_boolean("timed_out",timed_out);key_number("wall_limit_ns",WALL_LIMIT);
    key_number("work_limit_ns",WORK_LIMIT);key_number("cleanup_reserve_ns",CLEANUP_RESERVE);
    key_number("started_ns",started);key_number("work_deadline_ns",work_deadline);
    key_number("overall_deadline_ns",overall_deadline);key_number("wall_ns",elapsed);
    key_boolean("child_reaped",reaped);key_boolean("observed_echild",echild);
    key_boolean("process_group_empty",group_empty);key_boolean("cleanup_complete",cleanup_complete);
    key_boolean("cleanup_within_deadline",cleanup_complete&&elapsed<=WALL_LIMIT);
    key_boolean("kill_attempted",kill_attempted);key_boolean("pid_kill_attempted",pid_kill_attempted);
    key_signed("group_kill_result",group_kill_result);key_signed("pid_kill_result",pid_kill_result);
    key_signed("group_probe_result",group_probe);key_number("wait_errno",(uint64_t)wait_error);
    key_number("user_cpu_us",(uint64_t)usage.user_sec*1000000+usage.user_usec);
    key_number("system_cpu_us",(uint64_t)usage.system_sec*1000000+usage.system_usec);
    key_number("peak_rss_bytes",(uint64_t)usage.maxrss*1024);text(",\"status\":\"");
    text(complete?"PASS_CHILD":"FAIL");text("\"}\n");flush_output();return complete?0:125;
}
__attribute__((used,noreturn,visibility("hidden"))) void hia_android_start(uint64_t *initial_stack) {
    uint64_t argc=initial_stack[0];need(argc<=1024,"bounded startup arguments");
    char **argv=(char**)(initial_stack+1);process_environment=argv+argc+1;
    size_t variables=0;while(process_environment[variables]) {
        need(variables<4096,"bounded startup environment");++variables;
    }
    const uint64_t *aux=(const uint64_t*)(process_environment+variables+1);
    for(size_t i=0;i<256;++i) {
        uint64_t tag=aux[2*i],value=aux[2*i+1];
        if(tag==6)page_size=value;
        if(!tag)break;
        need(i+1<256,"bounded startup auxiliary vector");
    }
    need(page_size>=4096&&page_size<=65536&&!(page_size&(page_size-1)),"kernel page size");
    finish(main_request((int)argc,argv));
}
__asm__(".text\n.global _start\n.hidden _start\n.type _start,%function\n"
        "_start:\n mov x0,sp\n bl hia_android_start\n brk #0\n"
        ".size _start,.-_start\n");
