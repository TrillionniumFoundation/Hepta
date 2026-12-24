/* Linux-only Microsoft x64 calling-convention observation adapter.
 * This C code is not an implementation of HIA or the Windows CRT/loader.
 * It forwards only the actual five closed imports to local Linux libc.
 */
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#define MS __attribute__((ms_abi,noinline))
struct row {void *p;uint64_t n;};
static struct row allocated[128];
static uint64_t attempts,successful,freed,live_bytes,peak,live_count,copy_calls,set_calls;
void bridge_reset(void){
    if(live_count||live_bytes)abort();
    memset(allocated,0,sizeof(allocated));
    attempts=successful=freed=live_bytes=peak=live_count=copy_calls=set_calls=0;
}
void bridge_stats(uint64_t *out){
    out[0]=attempts;out[1]=successful;out[2]=freed;out[3]=live_count;
    out[4]=live_bytes;out[5]=peak;out[6]=copy_calls;out[7]=set_calls;
}
MS __attribute__((noreturn)) void bridge_abort(void){abort();}
MS void *bridge_calloc(size_t n,size_t s){
    attempts++;
    if(n && s>SIZE_MAX/n)abort();
    void *p=calloc(n,s);
    if(p){
        size_t i=0;while(i<128&&allocated[i].p)i++;
        if(i==128)abort();
        allocated[i]=(struct row){p,n*s};successful++;live_count++;live_bytes+=n*s;
        if(live_bytes>peak)peak=live_bytes;
    }
    return p;
}
MS void bridge_free(void *p){
    if(!p){free(p);return;}
    for(size_t i=0;i<128;i++)if(allocated[i].p==p){
        live_bytes-=allocated[i].n;allocated[i]=(struct row){0,0};live_count--;freed++;free(p);return;
    }
    abort();
}
MS void *bridge_memcpy(void *d,const void *s,size_t n){copy_calls++;return memcpy(d,s,n);}
MS void *bridge_memset(void *d,int v,size_t n){set_calls++;return memset(d,v,n);}
