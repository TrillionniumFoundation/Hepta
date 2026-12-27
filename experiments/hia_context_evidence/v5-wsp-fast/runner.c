#define _GNU_SOURCE
#include <inttypes.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

typedef uint64_t U;
typedef U (*quality)(U,U,U,U,U,U);
typedef U (*clock_gate)(U,U,U,U);
typedef U (*fosd)(U,U,U,U,U);

#define DECLARE(p) \
    extern U p##_wsp_quality_gate(U,U,U,U,U,U); \
    extern U p##_wsp_clock_select(U,U,U,U); \
    extern U p##_wsp_local_fosd_select(U,U,U,U,U)
DECLARE(baseline);
DECLARE(stack);
DECLARE(placed);
DECLARE(rust);
DECLARE(cpp);
DECLARE(fast);
#define ENT(s) { baseline_##s, stack_##s, placed_##s, rust_##s, cpp_##s, fast_##s }
static const quality qmethods[]=ENT(wsp_quality_gate);
static const clock_gate cmethods[]=ENT(wsp_clock_select);
static const fosd fmethods[]=ENT(wsp_local_fosd_select);

enum {TASKS=9, N=8192, BLOCK=1<<19, ROUNDS=18, METHODS=6};
struct row { U x[6],expected; };
struct task { uint32_t n,reps; struct row rows[N]; };
static struct task tables[TASKS];
static U out[BLOCK];

static int read_tables(void) {
    unsigned original[]={320,255,309};
    for(unsigned i=0;i<TASKS;i++) {
        struct task *t=&tables[i];
        if(fread(&t->n,4,1,stdin)!=1||fread(&t->reps,4,1,stdin)!=1 ||
           t->n!=(i%3?N:original[i/3]) || t->reps!=BLOCK/t->n ||
           fread(t->rows,sizeof(struct row),t->n,stdin)!=t->n) return 0;
    }
    return fgetc(stdin)==EOF && !ferror(stdin);
}

// Each ABI uses exactly one indirect call site. Save each result for a
// separate untimed pass, without timing an oracle or a digest.
#define DRIVER(name,kind,...) \
    __attribute__((noipa)) void name(const struct task *t,kind f) { \
        unsigned pos=0; \
        for(unsigned rep=0;rep<t->reps;rep++) \
            for(unsigned i=0;i<t->n;i++) { \
                const U *v=t->rows[i].x; \
                out[pos++]=f(__VA_ARGS__); \
            } \
    }
DRIVER(run_quality,quality,v[0],v[1],v[2],v[3],v[4],v[5])
DRIVER(run_clock,clock_gate,v[0],v[1],v[2],v[3])
DRIVER(run_fosd,fosd,v[0],v[1],v[2],v[3],v[4])

static U tick(clockid_t which) {
    struct timespec time;
    if(clock_gettime(which,&time)!=0) exit(70);
    return (U)time.tv_sec*1000000000+time.tv_nsec;
}
static int block(unsigned id,unsigned method,int round,unsigned rank) {
    struct task *t=&tables[id];
    U wall=tick(CLOCK_MONOTONIC_RAW),cpu=tick(CLOCK_THREAD_CPUTIME_ID);
    if(id<3) run_quality(t,qmethods[method]);
    else if(id<6) run_clock(t,cmethods[method]);
    else run_fosd(t,fmethods[method]);
    cpu=tick(CLOCK_THREAD_CPUTIME_ID)-cpu;
    wall=tick(CLOCK_MONOTONIC_RAW)-wall;
    U total=0;
    unsigned pos=0;
    for(unsigned rep=0;rep<t->reps;rep++)
        for(unsigned i=0;i<t->n;i++) {
            U observed=out[pos++];
            if(observed!=t->rows[i].expected) return 0;
            total+=observed;
        }
    if(round>=0) printf("%d,%u,%u,%u,%u,%" PRIu64 ",%" PRIu64 ",%016" PRIx64 "\n",
                      round,id,rank,method,pos,wall,cpu,total);
    return 1;
}
int main(int argc,char **argv) {
    if(argc!=3) return 64;
    unsigned cpu=(unsigned)strtoul(argv[1],NULL,10),trial=(unsigned)strtoul(argv[2],NULL,10);
    if(cpu>=CPU_SETSIZE || trial>1) return 65;
    cpu_set_t mask;
    CPU_ZERO(&mask);
    CPU_SET(cpu,&mask);
    if(sched_setaffinity(0,sizeof(mask),&mask)||sched_getcpu()!=(int)cpu) return 66;
    if(!read_tables()) return 67;
    for(unsigned t=0;t<TASKS;t++)
        for(unsigned m=0;m<METHODS;m++)
            if(!block(t,m,-1,m)) return 68;
    unsigned sequence[]={0,1,5,2,4,3};
    for(unsigned r=0;r<ROUNDS;r++)
        for(unsigned s=0;s<TASKS;s++){
            unsigned id=(s+r+3*trial)%TASKS;
            unsigned row=(r+id+3*trial)%6;
            for(unsigned rank=0;rank<METHODS;rank++){
                unsigned index=rank;
                unsigned m=(sequence[index]+row)%6;
                if(!block(id,m,(int)r,rank)) return 69;
            }
        }
    return sched_getcpu()==(int)cpu?0:71;
}
