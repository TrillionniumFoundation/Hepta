/* Android caller and Linux kernel observer; SHA business code is only in the
 * directly emitted HIA object. No interpreter or SHA implementation is here.
 * The owner applies the original limits before exec of each actual child. */
#define _GNU_SOURCE
#include <elf.h>
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

extern uint64_t digest(uint8_t, size_t, size_t);
extern const unsigned char __hia_arm_payload_begin[], __hia_arm_payload_end[];

static void need(int ok, const char *why) {
    if (!ok) { fprintf(stderr, "HIA_ANDROID_CONTROL: %s errno=%d\n", why, errno); exit(125); }
}
static uint64_t number(const char *p) {
    char *end = NULL; errno = 0;
    need(p[0] && p[0] != '-', "unsigned argument");
    unsigned long long n = strtoull(p, &end, 10);
    need(!errno && end && !*end, "numeric argument"); return n;
}
static uint64_t now_ns(void) {
    struct timespec t; need(clock_gettime(CLOCK_MONOTONIC, &t) == 0, "monotonic clock");
    return (uint64_t)t.tv_sec * UINT64_C(1000000000) + t.tv_nsec;
}
static void full_read(int fd, void *bytes, size_t n, off_t at) {
    unsigned char *p = bytes;
    while (n) {
        ssize_t got = pread(fd, p, n, at);
        if (got < 0 && errno == EINTR) continue;
        need(got > 0, "complete positional file read");
        p += got; n -= (size_t)got; at += got;
    }
}
static void print_hex(const unsigned char *p, size_t n) {
    for (size_t i=0; i<n; ++i) printf("%02x", p[i]);
}
static struct rlimit limit(int kind, rlim_t expected) {
    struct rlimit r; need(getrlimit(kind, &r) == 0 && r.rlim_cur == expected && r.rlim_max == expected,
                         "original child limit missing"); return r;
}
static void set_limit(int kind, rlim_t n) {
    struct rlimit r = {n,n}; need(setrlimit(kind, &r) == 0, "set original child limit");
}
static int child(const char *byte_arg, const char *size_arg) {
    struct rlimit cpu=limit(RLIMIT_CPU,2), address=limit(RLIMIT_AS,UINT64_C(268435456));
    struct rlimit core=limit(RLIMIT_CORE,0);
    uint64_t byte=number(byte_arg), count=number(size_arg);
    need(byte<=255 && count<=1024, "closed shipping SHA request bounds");
    uintptr_t begin=(uintptr_t)__hia_arm_payload_begin, end=(uintptr_t)__hia_arm_payload_end;
    need(end>begin && end-begin<=1u<<20, "closed shipping payload extent");
    size_t length=end-begin;
    int fd=open("/proc/self/exe",O_RDONLY|O_CLOEXEC); need(fd>=0,"actual executable descriptor");
    struct stat before, after;
    need(fstat(fd,&before)==0 && S_ISREG(before.st_mode) && before.st_size>=64 && before.st_size<=64<<20,
         "actual executable identity");
    FILE *maps=fopen("/proc/self/maps","r"); need(maps!=NULL,"actual mapping observation");
    char line[8192], permission[5]={0}; uintptr_t map_begin=0,map_end=0; uint64_t map_offset=0;
    unsigned long long ino=0; unsigned device_major=0,device_minor=0; int found=0;
    while (fgets(line,sizeof(line),maps)) {
        unsigned long lo=0,hi=0; unsigned long long off=0, inode=0; unsigned major_value=0,minor_value=0;
        char p[5]={0};
        int fields=sscanf(line,"%lx-%lx %4s %llx %x:%x %llu",&lo,&hi,p,&off,&major_value,&minor_value,&inode);
        if (fields==7 && lo<=begin && end<=hi) {
            need(!found,"ambiguous loaded payload"); found=1;
            map_begin=lo;map_end=hi;map_offset=off;ino=inode;
            device_major=major_value;device_minor=minor_value;memcpy(permission,p,5);
        }
    }
    need(!ferror(maps) && fclose(maps)==0 && found,"complete mapping inventory");
    need(!strcmp(permission,"r-xp") && ino==(uint64_t)before.st_ino &&
         device_major==major(before.st_dev) && device_minor==minor(before.st_dev),
         "RX mapping is not the actual executable inode");
    uint64_t file_offset=map_offset+begin-map_begin;
    need(file_offset<=(uint64_t)before.st_size && length<=(uint64_t)before.st_size-file_offset,
         "payload file extent");
    Elf64_Ehdr eh;full_read(fd,&eh,sizeof(eh),0);
    need(!memcmp(eh.e_ident,ELFMAG,SELFMAG) && eh.e_ident[EI_CLASS]==ELFCLASS64 &&
         eh.e_ident[EI_DATA]==ELFDATA2LSB && eh.e_type==ET_DYN && eh.e_machine==EM_AARCH64 &&
         eh.e_phentsize==sizeof(Elf64_Phdr) && eh.e_phnum>0 && eh.e_phnum<=4096 &&
         eh.e_phoff<=(uint64_t)before.st_size &&
         eh.e_phnum<=((uint64_t)before.st_size-eh.e_phoff)/sizeof(Elf64_Phdr),"actual Android PIE header");
    uint64_t vaddr=0;int load_found=0;
    for (unsigned i=0;i<eh.e_phnum;++i) {
        Elf64_Phdr ph;full_read(fd,&ph,sizeof(ph),(off_t)(eh.e_phoff+i*sizeof(ph)));
        if (ph.p_type==PT_LOAD && ph.p_offset<=file_offset &&
            file_offset-ph.p_offset<=ph.p_filesz && length<=ph.p_filesz-(file_offset-ph.p_offset)) {
            need(!load_found && ph.p_flags==(PF_R|PF_X),"unique file-backed RX load");
            load_found=1;vaddr=ph.p_vaddr+file_offset-ph.p_offset;
        }
    }
    need(load_found && begin>=vaddr,"load bias");
    unsigned char *file=malloc(length),*snapshot=malloc(length);
    need(file && snapshot,"bounded readback allocation");
    full_read(fd,file,length,(off_t)file_offset);
    memcpy(snapshot,(const void*)begin,length);
    need(!memcmp(file,snapshot,length),"full loaded payload before actual entry");
    unsigned char result[32];
    for (size_t word=0;word<4;++word) {
        uint64_t value=digest((uint8_t)byte,(size_t)count,word);
        for (size_t j=0;j<8;++j) result[word*8+j]=(unsigned char)(value>>(8*j));
    }
    need(!memcmp(file,(const void*)begin,length),"full loaded payload after actual entry");
    need(fstat(fd,&after)==0 && before.st_dev==after.st_dev && before.st_ino==after.st_ino &&
         before.st_size==after.st_size && before.st_mtim.tv_sec==after.st_mtim.tv_sec &&
         before.st_mtim.tv_nsec==after.st_mtim.tv_nsec && before.st_ctim.tv_sec==after.st_ctim.tv_sec &&
         before.st_ctim.tv_nsec==after.st_ctim.tv_nsec,"executable changed during invocation");
    printf("{\"kind\":\"child\",\"machine\":\"aarch64\",\"pid\":%ld,\"ppid\":%ld,"
           "\"byte\":%"PRIu64",\"size\":%"PRIu64",\"page_size\":%ld,"
           "\"payload_bytes\":%zu,\"payload_address\":%"PRIuPTR",\"entry_address\":%"PRIuPTR","
           "\"load_bias\":%"PRIuPTR",\"payload_vaddr\":%"PRIu64",\"payload_file_offset\":%"PRIu64","
           "\"mapping_start\":%"PRIuPTR",\"mapping_end\":%"PRIuPTR",\"mapping_file_offset\":%"PRIu64","
           "\"device\":%"PRIu64",\"inode\":%"PRIu64",\"file_bytes\":%"PRIu64","
           "\"protection\":\"r-xp\",\"readback_before_entry\":true,\"readback_after_entry\":true,"
           "\"cpu_limit_seconds\":[%"PRIu64",%"PRIu64"],\"address_space_limit_bytes\":[%"PRIu64",%"PRIu64"],"
           "\"core_limit_bytes\":[%"PRIu64",%"PRIu64"],\"payload_before_hex\":\"",
           (long)getpid(),(long)getppid(),byte,count,sysconf(_SC_PAGESIZE),length,begin,(uintptr_t)digest,
           begin-vaddr,vaddr,file_offset,map_begin,map_end,map_offset,(uint64_t)before.st_dev,
           (uint64_t)before.st_ino,(uint64_t)before.st_size,(uint64_t)cpu.rlim_cur,(uint64_t)cpu.rlim_max,
           (uint64_t)address.rlim_cur,(uint64_t)address.rlim_max,(uint64_t)core.rlim_cur,(uint64_t)core.rlim_max);
    print_hex(snapshot,length);printf("\",\"payload_after_hex\":\"");
    print_hex((const unsigned char*)begin,length);printf("\",\"digest\":\"");
    print_hex(result,sizeof(result));printf("\"}\n");need(fflush(stdout)==0,"child output");
    free(file);free(snapshot);close(fd);return 0;
}
int main(int argc,char **argv) {
    if (argc==4 && !strcmp(argv[1],"--child")) return child(argv[2],argv[3]);
    need(argc==3,"expected byte and count");need(number(argv[1])<=255 && number(argv[2])<=1024,"input bounds");
    char executable[8192];ssize_t bytes=readlink("/proc/self/exe",executable,sizeof(executable)-1);
    need(bytes>0 && (size_t)bytes<sizeof(executable)-1,"exact executable path");executable[bytes]=0;
    uint64_t started=now_ns();pid_t pid=fork();need(pid>=0,"fork child");
    if (!pid) {
        need(setsid()>=0,"owned child process group");
        set_limit(RLIMIT_CORE,0);set_limit(RLIMIT_CPU,2);set_limit(RLIMIT_AS,UINT64_C(268435456));
        int null=open("/dev/null",O_RDONLY|O_CLOEXEC);need(null>=0 && dup2(null,STDIN_FILENO)>=0,"child stdin");
        close(null);
        char *args[]={executable,"--child",argv[1],argv[2],NULL};execv(executable,args);
        _exit(126);
    }
    int status=0,timed_out=0;struct rusage usage;memset(&usage,0,sizeof(usage));
    for (;;) {
        pid_t got=wait4(pid,&status,WNOHANG,&usage);
        if (got==pid) break;
        if (got<0 && errno==EINTR) continue;
        need(got==0,"wait original child");
        if (now_ns()-started>=UINT64_C(3000000000)) {
            timed_out=1;if (kill(-pid,SIGKILL)<0 && errno==ESRCH) kill(pid,SIGKILL);
            do {got=wait4(pid,&status,0,&usage);} while (got<0 && errno==EINTR);
            need(got==pid,"reap timed-out child");break;
        }
        struct timespec delay={0,1000000};nanosleep(&delay,NULL);
    }
    uint64_t elapsed=now_ns()-started;
    int code=WIFEXITED(status)?WEXITSTATUS(status):128+(WIFSIGNALED(status)?WTERMSIG(status):0);
    int complete=!timed_out && code==0 && elapsed<=UINT64_C(3000000000);
    printf("{\"kind\":\"owner\",\"pid\":%ld,\"child_pid\":%ld,\"returncode\":%d,"
           "\"timed_out\":%s,\"wall_limit_ns\":3000000000,\"wall_ns\":%"PRIu64","
           "\"user_cpu_us\":%"PRIu64",\"system_cpu_us\":%"PRIu64",\"peak_rss_bytes\":%"PRIu64","
           "\"status\":\"%s\"}\n",(long)getpid(),(long)pid,code,timed_out?"true":"false",elapsed,
           (uint64_t)usage.ru_utime.tv_sec*1000000+usage.ru_utime.tv_usec,
           (uint64_t)usage.ru_stime.tv_sec*1000000+usage.ru_stime.tv_usec,
           (uint64_t)usage.ru_maxrss*1024,complete?"PASS_CHILD":"FAIL");
    need(fflush(stdout)==0,"owner output");return complete?0:125;
}
