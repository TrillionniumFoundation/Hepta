/* Test-only link-time allocator observer for exact emitted HIA object.
 * Never linked in the normal candidate. No global allocator hooking.
 */
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
extern void *__real_calloc(size_t, size_t);
extern void __real_free(void *);
static uint64_t attempts, successful, freed, live_bytes, requested[2], fail_at;
static void *ptrs[2];
static size_t sizes[2];
uint64_t observer_configure(uint64_t failure) {
    if (live_bytes) return UINT64_MAX;
    attempts=successful=freed=live_bytes=0; requested[0]=requested[1]=0;
    ptrs[0]=ptrs[1]=NULL; sizes[0]=sizes[1]=0; fail_at=failure;
    return 0;
}
uint64_t observer_attempts(void) { return attempts; }
uint64_t observer_successful(void) { return successful; }
uint64_t observer_freed(void) { return freed; }
uint64_t observer_live(void) { return live_bytes; }
uint64_t observer_requested(uint64_t i) { return i<2 ? requested[i]:UINT64_MAX; }
void *__wrap_calloc(size_t count, size_t size) {
    uint64_t n=++attempts;
    if (n>2 || count!=1) return NULL;
    requested[n-1]=size;
    if (fail_at==n) return NULL;
    void *p=__real_calloc(count,size);
    if (p) { ptrs[n-1]=p; sizes[n-1]=size; successful++; live_bytes+=size; }
    return p;
}
void __wrap_free(void *p) {
    if (!p) { __real_free(p); return; }
    for (size_t i=0;i<2;i++) if (ptrs[i]==p) {
        ptrs[i]=NULL; freed++; live_bytes-=sizes[i]; sizes[i]=0; __real_free(p); return;
    }
    /* Should never happen: independent observer fails closed. */
    abort();
}
