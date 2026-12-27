#include <stdint.h>
#include <time.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>

typedef uint64_t U;
typedef U (*gate)(U, U, U);
enum { METHODS=7, TASKS=5, N=8192, LIMIT=1<<19, ROUNDS=20 };
struct input { U a,lower,upper,want; };
struct table { uint32_t n,reps; struct input rows[N]; };
static struct table tables[TASKS];
static U results[LIMIT];
_Static_assert(sizeof(struct input)==32, "expected tightly packed u64 inputs");
extern U wsp_interval_choice_a(U,U,U), wsp_interval_choice_b(U,U,U);
extern U wsp_terminal_interval(U,U,U), rust_rule(U,U,U), rust_select(U,U,U), cpp_rule(U,U,U), cpp_select(U,U,U);
static gate functions[METHODS]={wsp_terminal_interval,wsp_interval_choice_a,wsp_interval_choice_b,rust_rule,rust_select,cpp_rule,cpp_select};
static unsigned lengths[METHODS];
static unsigned char plan[2*METHODS*TASKS*ROUNDS];
static U records[4*METHODS*TASKS*ROUNDS];

static U now(clockid_t which) {
    struct timespec stamp;
    if(clock_gettime(which,&stamp)!=0) abort();
    return (U)stamp.tv_sec*1000000000ULL+(U)stamp.tv_nsec;
}

__attribute__((noinline)) void dispatch(const struct table *table, gate f) {
    unsigned pos=0;
    for(unsigned outer=0;outer<table->reps;outer++) {
        for(unsigned i=0;i<table->n;i++) {
            results[pos++]=f(table->rows[i].a,table->rows[i].lower,table->rows[i].upper);
        }
    }
}

static int sample(const struct table *t,gate f,U *summary) {
    U wall=now(CLOCK_MONOTONIC_RAW);
    U cpu=now(CLOCK_THREAD_CPUTIME_ID);
    dispatch(t,f);
    cpu=now(CLOCK_THREAD_CPUTIME_ID)-cpu;
    wall=now(CLOCK_MONOTONIC_RAW)-wall;
    U sum=0;
    unsigned pos=0;
    for(unsigned outer=0;outer<t->reps;outer++) {
        for(unsigned i=0;i<t->n;i++) {
            U got=results[pos++];
            if(got!=t->rows[i].want) return 0;
            sum+=got;
        }
    }
    if(summary) {
        summary[0]=wall; summary[1]=cpu;
        summary[2]=pos; summary[3]=sum;
    }
    return 1;
}

static void take(void *dest,size_t n) { if(fread(dest,1,n,stdin)!=n) exit(11); }
static void output(const void *v,size_t n) { if(fwrite(v,1,n,stdout)!=n) exit(12); }
static void observe(void) {
    for(unsigned i=0;i<METHODS;i++) {
        if(lengths[i]==0 || lengths[i]>2048) exit(14);
        output((const void *)functions[i],lengths[i]);
    }
}

int main(void) {
    take(lengths,sizeof(lengths));
    for(unsigned j=0;j<TASKS;j++) {
        struct table *t=&tables[j];
        take(&t->n,4); take(&t->reps,4);
        if(t->n!=(j?N:4410) || t->reps!=LIMIT/t->n) return 2;
        take(t->rows,t->n*sizeof(struct input));
    }
    take(plan,sizeof(plan));
    if(getchar()!=EOF)return 13;
    observe();
    for(unsigned i=0;i<TASKS*METHODS;i++) {
        unsigned task=plan[2*i],method=plan[2*i+1];
        if(task>=TASKS || method>=METHODS || !sample(&tables[task],functions[method],NULL)) return 3;
    }
    for(unsigned i=0;i<TASKS*METHODS*ROUNDS;i++) {
        unsigned task=plan[2*i],method=plan[2*i+1];
        if(task>=TASKS || method>=METHODS) return 4;
        if(!sample(&tables[task],functions[method],records+4*i)) return 5;
    }
    output(records,sizeof(records));
    observe();
    return fflush(stdout)?15:0;
}
