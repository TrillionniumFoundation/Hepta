// Typed indirect calls shared between each method pair. Verification stays outside timing.
#define _DARWIN_C_SOURCE 1
#define _GNU_SOURCE 1
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
typedef uint64_t U;
typedef U (*F3)(U,U,U);
typedef U (*F4)(U,U,U,U);
typedef U (*F5)(U,U,U,U,U);
typedef U (*F6)(U,U,U,U,U,U);
#define DECL(name, ...) extern U name(__VA_ARGS__); extern U cpp_##name(__VA_ARGS__)
DECL(wsp_quality_gate,U,U,U,U,U,U);
DECL(wsp_clock_select,U,U,U,U);
DECL(wsp_local_fosd_select,U,U,U,U,U);
DECL(weighted,U,U,U,U);
DECL(merge_bits,U,U,U);
#define ENTRIES(name) {name,cpp_##name}
static F6 volatile quality[2]=ENTRIES(wsp_quality_gate);
static F4 volatile clocks[2]=ENTRIES(wsp_clock_select);
static F5 volatile fosd[2]=ENTRIES(wsp_local_fosd_select);
static F4 volatile weights[2]=ENTRIES(weighted);
static F3 volatile masks[2]=ENTRIES(merge_bits);

enum {TASKS=11,N=8192,BLOCK=1<<19,ROUNDS=12};
struct row { U x[6], expected; };
struct task { uint32_t n,repeat; struct row rows[N]; };
static struct task tasks[TASKS];
static U out[BLOCK];
static uint32_t lengths[10];
_Static_assert(sizeof(struct row)==56,"row layout");

static int inputs(void) {
    const unsigned counts[]={320,N,N,255,N,N,309,N,N,4102,4102};
    if (fread(lengths,4,10,stdin)!=10) return 0;
    for(unsigned i=0;i<10;i++) if(lengths[i]<1 || lengths[i]>2048) return 0;
    for(unsigned id=0;id<TASKS;id++){
        struct task *t=&tasks[id];
        if(fread(&t->n,4,1,stdin)!=1 || fread(&t->repeat,4,1,stdin)!=1 ||
           t->n!=counts[id] || t->repeat!=BLOCK/t->n ||
           fread(t->rows,sizeof(struct row),t->n,stdin)!=t->n) return 0;
    }
    return fgetc(stdin)==EOF && !ferror(stdin);
}

static int live_text(void) {
    for(unsigned i=0;i<2;i++){
        const uintptr_t a[5]={(uintptr_t)quality[i],(uintptr_t)clocks[i],(uintptr_t)fosd[i],
                              (uintptr_t)weights[i],(uintptr_t)masks[i]};
        for(unsigned j=0;j<5;j++) {
            size_t len=lengths[i*5+j];
            if(fwrite((const void *)a[j],1,len,stdout)!=len) return 0;
        }
    }
    return 1;
}

#define LOOP(fn,type,...) \
    __attribute__((noinline)) void fn(const struct task *t, unsigned reps, type f) { \
        unsigned pos=0; \
        for(unsigned r=0;r<reps;r++) for(unsigned i=0;i<t->n;i++){ \
            const U *v=t->rows[i].x; out[pos++]=f(__VA_ARGS__); \
        } \
    }
LOOP(run3,F3,v[0],v[1],v[2])
LOOP(run4,F4,v[0],v[1],v[2],v[3])
LOOP(run5,F5,v[0],v[1],v[2],v[3],v[4])
LOOP(run6,F6,v[0],v[1],v[2],v[3],v[4],v[5])

static void drive(unsigned id,unsigned reps,unsigned method) {
    struct task *t=&tasks[id];
    if(id<3) run6(t,reps,quality[method]);
    else if(id<6) run4(t,reps,clocks[method]);
    else if(id<9) run5(t,reps,fosd[method]);
    else if(id==9) run4(t,reps,weights[method]);
    else run3(t,reps,masks[method]);
}

static U tick(clockid_t which) {
    struct timespec ts;
    if(clock_gettime(which,&ts)!=0) exit(73);
    return (U)ts.tv_sec*1000000000+ts.tv_nsec;
}

static int block(unsigned id,unsigned method,int round,unsigned rank) {
    struct task *t=&tasks[id];
    U wall=tick(CLOCK_MONOTONIC_RAW),cpu=tick(CLOCK_THREAD_CPUTIME_ID);
    drive(id,t->repeat,method);
    cpu=tick(CLOCK_THREAD_CPUTIME_ID)-cpu;
    wall=tick(CLOCK_MONOTONIC_RAW)-wall;
    U sum=0;
    unsigned pos=0;
    for(unsigned r=0;r<t->repeat;r++) for(unsigned i=0;i<t->n;i++) {
        U got=out[pos++];
        if (got!=t->rows[i].expected) return 0;
        sum+=got;
    }
    if(round>=0) {
        unsigned char info[4]={(unsigned char)round,(unsigned char)id,(unsigned char)rank,(unsigned char)method};
        const U words[]={wall,cpu,sum};
        if(fwrite(info,1,4,stdout)!=4 || fwrite(&pos,4,1,stdout)!=1 || fwrite(words,8,3,stdout)!=3) return 0;
    }
    return 1;
}

int main(int argc,char **argv) {
    if(argc!=2 || argv[1][0]<'0' || argv[1][0]>'7' || argv[1][1]) return 64;
    unsigned order=argv[1][0]-'0';
    if(!inputs() || !live_text()) return 65;
    // Independent Python compares every preflight answer after this process exits.
    for(unsigned id=0;id<TASKS;id++) for(unsigned m=0;m<2;m++) {
        drive(id,1,m);
        for(unsigned i=0;i<tasks[id].n;i++) if(out[i]!=tasks[id].rows[i].expected) return 66;
        if(fwrite(out,8,tasks[id].n,stdout)!=tasks[id].n) return 67;
    }
    for(unsigned id=0;id<TASKS;id++) for(unsigned m=0;m<2;m++)
        if(!block(id,m,-1,0)) return 68;
    for(unsigned r=0;r<ROUNDS;r++) for(unsigned s=0;s<TASKS;s++){
        unsigned id=(s+3*r+order)%TASKS;
        for(unsigned rank=0;rank<2;rank++)
            if(!block(id,(rank+r+id+order)%2,(int)r,rank)) return 69;
    }
    return live_text() && fflush(stdout)==0 ? 0:70;
}
