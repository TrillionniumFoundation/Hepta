/* Distinct explicit runtime feature admission. The previous exact observer
 * source is included unchanged. The original six-resource handshake executes
 * before this wrapper. No generated target call until the actual guest auxv
 * has one AT_HWCAP containing FP, ASIMD and ASIMDDP, all mandatory. */
#define stock_observer_main retained_dotprod_observer_main
#include "neon_observer.c"
#undef stock_observer_main
#define HWCAP_REQUIRED (UINT64_C(1)|UINT64_C(2)|(UINT64_C(1)<<20))
static uint64_t actual_hwcap(void){
    uint64_t arr[256];size_t bytes=0;unsigned at_hwcap=0;
    uint64_t value=0;const char path[]="/proc/self/auxv";
    long fd=system_call(SYS_OPENAT,-100,(long)(uintptr_t)path,0,0,0,0);
    if(fd<0)fail("actual guest auxv open");
    while(bytes<sizeof(arr)){
        long n=system_call(SYS_READ,fd,(long)(uintptr_t)((unsigned char*)arr+bytes),sizeof(arr)-bytes,0,0,0);
        if(n<0||(uint64_t)n>sizeof(arr)-bytes)fail("actual guest auxv bounded read");
        if(n==0)break;
        bytes+=(size_t)n;
    }
    if(system_call(SYS_CLOSE,fd,0,0,0,0,0)||bytes==sizeof(arr)||bytes<32||bytes%16)fail("actual guest auxv geometry");
    for(size_t i=0;i<bytes/8;i+=2){
        if(!arr[i]){
            if(i+2!=bytes/8||arr[i+1]||at_hwcap!=1)fail("actual guest auxv termination");
            return value;
        }
        if(arr[i]==16){if(++at_hwcap!=1)fail("actual guest duplicate AT_HWCAP");value=arr[i+1];}
    }
    fail("actual guest missing AT_NULL");
}
int stock_observer_main(void){
    uint64_t caps=actual_hwcap();
    literal("dotprod_hwcap ");word(caps);character('\n');
    if((caps&HWCAP_REQUIRED)!=HWCAP_REQUIRED){
        literal("dotprod_feature_refused zero_target_calls\n");flush();return 0;
    }
    literal("dotprod_feature_admitted\n");flush();
    return retained_dotprod_observer_main();
}
