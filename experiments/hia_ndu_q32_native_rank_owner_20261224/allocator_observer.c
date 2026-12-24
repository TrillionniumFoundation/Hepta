/* Test-only link observer, never included in normal candidate. */
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
extern void *__real_calloc(size_t,size_t);
extern void __real_free(void*);
static uint64_t attempts, successes, frees, live, peak, fail_at;
static void* ptrs[16];
static size_t sizes[16];
uint64_t observer_configure(uint64_t failure) {
    if(live || successes!=frees) return UINT64_MAX;
    attempts=successes=frees=peak=0; fail_at=failure;
    return 0;
}
uint64_t observer_attempts(void){return attempts;}
uint64_t observer_successes(void){return successes;}
uint64_t observer_frees(void){return frees;}
uint64_t observer_live(void){return live;}
uint64_t observer_peak(void){return peak;}
void* __wrap_calloc(size_t count,size_t size){
    attempts++;
    if(attempts==fail_at) return NULL;
    if(count!=1 || size==0) abort();
    size_t i=0;while(i<16 && ptrs[i])i++;
    if(i==16)abort();
    void* p=__real_calloc(count,size);
    if(p){ptrs[i]=p;sizes[i]=size;successes++;live+=size;if(live>peak)peak=live;}
    return p;
}
void __wrap_free(void *p){
    if(!p){__real_free(p);return;}
    for(size_t i=0;i<16;i++)if(ptrs[i]==p){live-=sizes[i];ptrs[i]=NULL;sizes[i]=0;frees++;__real_free(p);return;}
    abort();
}
