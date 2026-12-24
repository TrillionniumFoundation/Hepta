/* Platform conformance observer only. Exact HIA object is the sole divide definition. */
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <signal.h>
#include <unistd.h>
#include <errno.h>
#ifdef __APPLE__
#include <mach/mach.h>
#include <mach/mach_vm.h>
#elif !defined(__ANDROID__)
#error "actual target platform required"
#endif
#if !defined(__aarch64__) && !defined(__arm64__)
#error "real ARM64 compile target required"
#endif
struct division_case {int64_t input, expected;};
#include "case_data.h"
struct division_context {uint64_t function,input,result,before_sp,after_sp,before_x18,after_x18,before_flags,after_flags,lr_ok,abi_ok;};
_Static_assert(sizeof(struct division_context)==88,"closed observer layout");
_Static_assert(__builtin_offsetof(struct division_context,abi_ok)==80,"terminal observer flag");
struct division_context *division_context;
extern int64_t signed_divide(int64_t);
extern void observe_divide(struct division_context *);
static void fail(const char *s){fprintf(stderr,"refusal %s\n",s);exit(37);}
static void isolated_overflow_trap(void){
    struct rlimit c; if(getrlimit(RLIMIT_CORE,&c)||c.rlim_cur!=0||c.rlim_max!=0)fail("core dump disabled before trap child");
    pid_t child=fork();if(child<0)fail("isolated trap child fork");
    if(child==0){
        if(signal(SIGTRAP,SIG_DFL)==SIG_ERR||signal(SIGALRM,SIG_DFL)==SIG_ERR)_exit(92);
        sigset_t mask;if(sigemptyset(&mask)||sigaddset(&mask,SIGTRAP)||sigaddset(&mask,SIGALRM)||sigprocmask(SIG_UNBLOCK,&mask,NULL))_exit(93);
        alarm(5);volatile int64_t input=INT64_MIN;volatile int64_t unexpected=signed_divide(input);(void)unexpected;_exit(91);
    }
    int status=0;pid_t waited;do{waited=waitpid(child,&status,0);}while(waited<0&&errno==EINTR);
    if(waited!=child||!WIFSIGNALED(status)||WTERMSIG(status)!=SIGTRAP)fail("exact actual MIN/-1 SIGTRAP child outcome");
    errno=0;if(waitpid(child,&status,WNOHANG)!=-1||errno!=ECHILD)fail("trap child completely reaped ECHILD");
    puts("trap 8000000000000000 SIGTRAP WAITPID_REAPED ECHILD CORE_ZERO");
}
static void loaded(const char *phase){
    uintptr_t address=(uintptr_t)signed_divide;
    if((address&3)||memcmp((const void *)address,expected_text,sizeof expected_text)!=0)fail("entire loaded text differs");
#ifdef __APPLE__
    mach_vm_address_t start=address; mach_vm_size_t size=0;
    vm_region_basic_info_data_64_t info; mach_msg_type_number_t count=VM_REGION_BASIC_INFO_COUNT_64; mach_port_t object=0;
    if(mach_vm_region(mach_task_self(),&start,&size,VM_REGION_BASIC_INFO_64,(vm_region_info_t)&info,&count,&object)!=KERN_SUCCESS)fail("region lookup");
    if(object!=MACH_PORT_NULL)mach_port_deallocate(mach_task_self(),object);
    if(address<start||address-start>size||sizeof expected_text>size-(address-start)||
       (info.protection&(VM_PROT_READ|VM_PROT_EXECUTE))!=(VM_PROT_READ|VM_PROT_EXECUTE)||
       (info.protection&VM_PROT_WRITE)||(info.max_protection&VM_PROT_WRITE))fail("nonwritable RX mapping required");
#else
    FILE *f=fopen("/proc/self/maps","r");if(!f)fail("maps open");char line[4096],perms[5];unsigned long start,end;int found=0;
    while(fgets(line,sizeof line,f))if(sscanf(line,"%lx-%lx %4s",&start,&end,perms)==3&&address>=start&&address<end){
        if(sizeof expected_text>end-address||perms[0]!='r'||perms[1]!='-'||perms[2]!='x')fail("nonwritable RX mapping required");found++;
    }
    if(ferror(f)||fclose(f)||found!=1)fail("unique mapping lookup");
#endif
    printf("mapping %s %zu RX ",phase,sizeof expected_text);
    for(size_t i=0;i<sizeof expected_text;i++)printf("%02x",((const unsigned char*)address)[i]);puts("");
}
int main(int argc,char **argv){
    if(argc!=2)fail("one exact independent binary corpus argument required");
    FILE *corpus=fopen(argv[1],"rb");if(!corpus)fail("corpus file open");
#if __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__
#error "little endian ARM64 corpus required"
#endif
    _Static_assert(sizeof(struct division_case)==16,"binary corpus layout");
    struct rlimit cpu={10,10},stack={8388608,8388608},core={0,0};
    if(setrlimit(RLIMIT_CPU,&cpu)||setrlimit(RLIMIT_STACK,&stack)||setrlimit(RLIMIT_CORE,&core))fail("bounded resources");
    loaded("before");
    for(size_t i=0;i<CASE_COUNT;i++){
        struct division_case row; if(fread(&row,sizeof row,1,corpus)!=1)fail("complete binary corpus row");
        struct division_context ctx={.function=(uintptr_t)signed_divide,.input=(uint64_t)row.input};
        observe_divide(&ctx);
        if(ctx.result!=(uint64_t)row.expected||ctx.before_sp!=ctx.after_sp||ctx.before_sp%16||ctx.before_x18!=ctx.after_x18||
           ctx.before_flags!=UINT64_C(0xa0000000)||ctx.before_flags!=ctx.after_flags||ctx.lr_ok!=1||ctx.abi_ok!=1)fail("exact oracle or actual ABI/NZCV check differs");
        printf("case %zu %016" PRIx64 " %016" PRIx64 " %016" PRIx64 " %016" PRIx64 " ABI\n",i,ctx.input,ctx.result,ctx.before_flags,ctx.after_flags);
    }
    if(fgetc(corpus)!=EOF||ferror(corpus)||fclose(corpus))fail("complete exact binary corpus EOF");
    if(EXPECT_OVERFLOW_TRAP)isolated_overflow_trap();
    loaded("after");
    printf("terminal %016" PRIx64 " %zu %d ABIx18x19x29x30SP_D8D15_NZCV\n",DIVISOR_BITS,(size_t)CASE_COUNT,EXPECT_OVERFLOW_TRAP);
    if(fflush(stdout)||ferror(stdout)||ferror(stderr))fail("output");return 0;
}
