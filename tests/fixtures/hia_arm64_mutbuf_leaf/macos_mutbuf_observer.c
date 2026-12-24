/* Independent actual mutable-byte Mac observer. Original mapping/ABI source
 * is retained from the same repository; its scalar main is not invoked. */
#define _DARWIN_C_SOURCE
#define main retained_scalar_reference_main
#include "../../../tools/macos_arm64_scalar_observer.c"
#undef main
#include <sys/mman.h>
#include <unistd.h>

#if !MAC_ARM64
#error "actual native Mac ARM64 observer required"
#endif
static void initialize(unsigned char *base) {
    base[0]=0x4c;base[4098]=0x52;
    for(size_t i=0;i<4097;i++)base[i+1]=(unsigned char)((i*137+23)&255);
}
static void check_owned_bytes(const unsigned char *base,int changed,uint64_t at,uint8_t value) {
    if(base[0]!=0x4c||base[4098]!=0x52)fail("mutable range surrounding canaries");
    for(size_t i=0;i<4097;i++){
        unsigned char want=changed&&i==at?value:(unsigned char)((i*137+23)&255);
        if(base[i+1]!=want)fail("actual memory differs from exact single-byte update or unchanged");
    }
}
static void owned_region(const char *phase,const char *kind,unsigned char *subject,size_t count,int prot){
    mach_vm_address_t start=(mach_vm_address_t)(uintptr_t)subject;
    mach_vm_size_t size=0;
    vm_region_basic_info_data_64_t info={0};mach_msg_type_number_t n=VM_REGION_BASIC_INFO_COUNT_64;
    mach_port_t object=MACH_PORT_NULL;
    kern_return_t result=mach_vm_region(mach_task_self(),&start,&size,VM_REGION_BASIC_INFO_64,
        (vm_region_info_t)&info,&n,&object);
    if(object!=MACH_PORT_NULL&&mach_port_deallocate(mach_task_self(),object)!=KERN_SUCCESS)fail("owned region port release");
    uintptr_t address=(uintptr_t)subject;
    if(result!=KERN_SUCCESS||n!=VM_REGION_BASIC_INFO_COUNT_64||info.protection!=prot||info.shared!=FALSE
       ||start>address||count>size||address-start>size-count)
        fail("complete actual owned private data/guard protection");
    printf("buffer_mapping %s %s %" PRIuPTR " %zu %" PRIu64 " %" PRIu64 " %d %d\n",
        phase,kind,address,count,(uint64_t)start,(uint64_t)size,info.protection,info.shared);
}
static void check_regions(const char *phase,unsigned char *mapping,size_t page){
    owned_region(phase,"left",mapping,page,VM_PROT_NONE);
    owned_region(phase,"data",mapping+page,page,VM_PROT_READ|VM_PROT_WRITE);
    owned_region(phase,"right",mapping+2*page,page,VM_PROT_NONE);
}
int main(void){
    struct rlimit cpu={10,10},stack={8388608,8388608},core={0,0};
    if(setrlimit(RLIMIT_CPU,&cpu)||setrlimit(RLIMIT_STACK,&stack)||setrlimit(RLIMIT_CORE,&core))fail("resource limits");
    if(sizeof(targets)/sizeof(targets[0])!=1||sizeof(cases)/sizeof(cases[0])!=93)fail("exact 93 mutable cases");
    long raw_page=sysconf(_SC_PAGESIZE);if(raw_page<4099)fail("complete guarded allocation");
    size_t page=(size_t)raw_page;
    unsigned char *mapping=mmap(NULL,page*3,PROT_NONE,MAP_PRIVATE|MAP_ANON,-1,0);
    if(mapping==MAP_FAILED)fail("new private guard-backed mapping");
    unsigned char *buf=mapping+page;
    if(mprotect(buf,page,PROT_READ|PROT_WRITE))fail("exclusive owned read/write nonexec memory");
    initialize(buf);loaded(&targets[0],0,"before");check_regions("before",mapping,page);
    size_t changed_count=0;
    for(size_t index=0;index<sizeof(cases)/sizeof(cases[0]);index++){
        const struct test_case *test=&cases[index];struct context context={0};
        if(test->target!=0||test->arguments[0]>1)fail("only own actual pointer or explicit null");
        initialize(buf);check_owned_bytes(buf,0,0,0);
        context.function=(uint64_t)(uintptr_t)targets[0].code;
        memcpy(context.arguments,test->arguments,sizeof context.arguments);
        context.arguments[0]=test->arguments[0]?(uint64_t)(uintptr_t)(buf+1):0;
        observe_leaf(&context);
        uint64_t result=context.observation[0];
        if(result!=test->expected)fail("exact original Core/ABI result");
        if(context.observation[1]!=context.observation[2]||context.observation[1]%16
           ||context.observation[14]!=context.observation[15])fail("SP/x18 ABI");
        for(size_t i=19;i<=29;i++)
            if(context.observation[i-16]!=(UINT64_C(0x13579bdf24680000)|i))fail("callee-saved ABI");
        int changed=test->arguments[0]&&test->arguments[1]<=4096&&test->arguments[2]<test->arguments[1];
        check_owned_bytes(buf,changed,test->arguments[2],(uint8_t)test->arguments[3]);
        changed_count+=(size_t)changed;
        printf("case %zu %016" PRIx64,index,result);
        for(size_t i=0;i<16;i++)printf(" %016" PRIx64,context.observation[i]);
        putchar('\n');
    }
    loaded(&targets[0],0,"after");check_regions("after",mapping,page);
    if(munmap(mapping,page*3))fail("unmap only own allocation");
    printf("buffer mutable_guarded_exact_bytes_and_canaries 93 %zu\n",changed_count);
    if(fflush(stdout)||ferror(stdout)||ferror(stderr))fail("complete output");
    return 0;
}
