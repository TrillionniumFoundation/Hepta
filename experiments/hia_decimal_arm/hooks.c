// Instrument only isolated Unicorn executions, outside device measurements.
#include <unicorn/unicorn.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
enum { CODE=0x1000000, DATA=0x2000000, STACK=0x4000000, SPANS=0x5000000, OUT=0x6000000,
       LIMIT=1<<20, MAX_INS=4096 };
struct counters {
    uint64_t at[MAX_INS];
    uint64_t read_stack,write_stack,read_src,read_spans,write_out,entries;
    unsigned char src[LIMIT],spans[LIMIT],out[LIMIT];
};
static void block(uc_engine *u,uint64_t pc,uint32_t bytes,void *ptr) {
    (void)u;
    struct counters *stats=ptr;
    assert(pc>=CODE && pc+bytes<=CODE+MAX_INS*4 && !(bytes%4) && !(pc%4));
    unsigned index=(pc-CODE)/4;
    for (unsigned i=0;i<bytes/4;++i) ++stats->at[index+i];
}
static void access_hook(uc_engine *u,uc_mem_type kind,uint64_t addr,int size,int64_t value,void *ptr) {
    (void)u;
    (void)value;
    struct counters *stats=ptr;
    assert(size>0 && size<=16);
    if (addr>=STACK && addr+size<=STACK+65536) {
        if (kind==UC_MEM_READ) stats->read_stack+=size;
        else if (kind==UC_MEM_WRITE) stats->write_stack+=size;
        else abort();
        return;
    }
    unsigned char *where;
    if (addr>=DATA && addr+size<=DATA+LIMIT && kind==UC_MEM_READ) {
        stats->read_src+=size;
        where=stats->src+(addr-DATA);
    } else if (addr>=SPANS && addr+size<=SPANS+LIMIT && kind==UC_MEM_READ) {
        stats->read_spans+=size;
        where=stats->spans+(addr-SPANS);
    } else if (addr>=OUT && addr+size<=OUT+LIMIT && kind==UC_MEM_WRITE) {
        stats->write_out+=size;
        where=stats->out+(addr-OUT);
    } else abort();
    for (int j=0;j<size;++j) ++where[j];
}
int attach(uc_engine *u,struct counters *stats) {
    uc_hook b,r;
    return uc_hook_add(u,&b,UC_HOOK_BLOCK,block,stats,1,0) ||
           uc_hook_add(u,&r,UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,access_hook,stats,1,0);
}
int verify(struct counters *stats,const uint8_t *spans,unsigned size,int official) {
    unsigned char *expected=calloc(1,LIMIT);
    assert(expected && size<=LIMIT && !(size%8));
    for (unsigned i=0;i<size;i+=8) {
        uint32_t a,b;
        memcpy(&a,spans+i,4);
        memcpy(&b,spans+i+4,4);
        assert(a<b && b<=LIMIT);
        memset(expected+a,1,b-a);
        if (official) expected[a]=2;
    }
    int result=memcmp(expected,stats->src,LIMIT);
    memset(expected,0,LIMIT);
    memset(expected,1,size);
    if (!result) result=memcmp(expected,stats->spans,LIMIT);
    memset(expected,1,size/8*12);
    if (!result) result=memcmp(expected,stats->out,LIMIT);
    free(expected);
    memset(stats->src,0,LIMIT);
    memset(stats->spans,0,LIMIT);
    memset(stats->out,0,LIMIT);
    ++stats->entries;
    return result;
}
