/* Independent freestanding Linux/Android bounded dynamic disjoint copy copy observer.
 * Retains the original reviewed observer body with exact 1/413 workload
 * assertion in the disposable included copy; original entry is not used. */
#define observer_main retained_scalar_reference_main
#include "android_dynamic_base_observer.c"
#undef observer_main

enum { SYS_MUNMAP_OWN=215, SYS_MMAP_OWN=222, SYS_MPROTECT_OWN=226,
       OWN_GUARD=65536, OWN_LENGTH=3*OWN_GUARD, OWN_CONTENT=65534 };

static unsigned char pattern(size_t i){return (unsigned char)((i*137+(i/256)*53+23)&255);}
static void initialize(unsigned char *base) {
    base[0]=0x4c;base[OWN_CONTENT+1]=0x52;
    for(size_t i=0;i<OWN_CONTENT;i++)base[i+1]=pattern(i);
}
static void check_owned_bytes(const unsigned char *base,uint64_t count,uint64_t at,uint64_t source_at) {
    if(base[0]!=0x4c||base[OWN_CONTENT+1]!=0x52)fail("copy range surrounding canaries");
    for(size_t i=0;i<OWN_CONTENT;i++){
        unsigned char want=count&&i>=at&&i-at<count?pattern(source_at+(i-at)):pattern(i);
        if(base[i+1]!=want)fail("actual full backing differs from precise dynamic range copy or unchanged");
    }
}
static void check_scratch(const struct context *ctx,uint64_t count,uint64_t source_at){
    for(size_t j=0;j<64;j++){
        unsigned char want=j<count?pattern(source_at+j):0xa5;
        if(ctx->scratch[j]!=want)fail("actual private stack scratch snapshot/untouched suffix");
    }
}
static uint64_t actual_pointer(unsigned char *base,uint64_t off,uint64_t n){
    if(off==((uint64_t)-1))return 0;
    if(off>=OWN_CONTENT||n>OWN_CONTENT-off)fail("only actual allocated descriptor or null");
    return (uint64_t)(uintptr_t)(base+1+off);
}
/* Use the original bounded /proc maps hex parser, but require the exact
 * data/guard permission for each complete newly owned region. */
static void owned_mapping(const char *phase,const char *kind,uintptr_t subject,
                          size_t length,const char permission[4],size_t bytes) {
    const char *at=mappings,*end=mappings+bytes;
    hia_maps_word previous=0,region_start=0,region_end=0;
    int found=0;
    if(!bytes||!length||length>(uintptr_t)-1-subject)fail("bounded owned mapping");
    while(at<end) {
        hia_maps_word low,high;
        char perms[4];
        if(!hia_maps_hex(&at,end,&low)||at==end||*at++!='-'||
           !hia_maps_hex(&at,end,&high)||low>=high||low<previous||
           at==end||*at++!=' '||end-at<5)fail("complete owned maps syntax");
        for(unsigned i=0;i<4;i++)perms[i]=*at++;
        if((perms[0]!='r'&&perms[0]!='-')||(perms[1]!='w'&&perms[1]!='-')||
           (perms[2]!='x'&&perms[2]!='-')||(perms[3]!='p'&&perms[3]!='s')||*at++!=' ')
            fail("complete owned permission syntax");
        previous=high;
        while(at<end&&*at!='\n'){if(!*at)fail("owned mapping row");++at;}
        if(at==end)fail("complete owned snapshot");
        ++at;
        if(low<=subject&&subject<high){
            if(found||subject+length>high)fail("owned full range");
            for(unsigned i=0;i<4;i++)if(perms[i]!=permission[i])fail("owned mapping permissions");
            found=1;region_start=low;region_end=high;
        }
    }
    if(!found)fail("owned mapping missing");
    literal("buffer_mapping ");literal(phase);character(' ');literal(kind);character(' ');
    word(subject);character(' ');word(length);character(' ');word(region_start);character(' ');word(region_end);character(' ');
    for(unsigned i=0;i<4;i++)character(permission[i]);
    character('\n');
}

static void check_owned_map(const char *phase,unsigned char *mapped,size_t bytes) {
    owned_mapping(phase,"left",(uintptr_t)mapped,OWN_GUARD,"---p",bytes);
    owned_mapping(phase,"data",(uintptr_t)(mapped+OWN_GUARD),OWN_GUARD,"rw-p",bytes);
    owned_mapping(phase,"right",(uintptr_t)(mapped+2*OWN_GUARD),OWN_GUARD,"---p",bytes);
}

int observer_main(void) {
    limits();
    if(COUNT(targets)!=1 || COUNT(cases)!=413)fail("exact 413 bounded dynamic copy cases");
    long allocated=system_call(SYS_MMAP_OWN,0,OWN_LENGTH,0,0x22,-1,0);
    if(allocated<0)fail("new private guard-backed mapping");
    unsigned char *mapped=(unsigned char*)(uintptr_t)allocated;
    unsigned char *buf=mapped+OWN_GUARD;
    if(system_call(SYS_MPROTECT_OWN,(long)(uintptr_t)buf,OWN_GUARD,3,0,0,0))
        fail("initialize own writable allocation");
    initialize(buf);
    size_t bytes=mapping_snapshot();
    loaded(&targets[0],0,"before",bytes);check_owned_map("before",mapped,bytes);check_owned_bytes(buf,0,0,0);
    size_t updated=0,zero_count=0,changed_bytes=0;
    for(size_t i=0;i<COUNT(cases);i++) {
        const struct test_case *t=&cases[i];
        if(t->target!=0)fail("actual own pointer or explicit null only");
        initialize(buf);check_owned_bytes(buf,0,0,0);
        struct context ctx;
        volatile unsigned char *zero=(volatile unsigned char *)&ctx;
        for(size_t j=0;j<sizeof(ctx);j++)zero[j]=0;
        ctx.function=(uint64_t)(uintptr_t)targets[0].code;
        for(size_t j=0;j<7;j++)ctx.arguments[j]=t->arguments[j];
        ctx.arguments[0]=actual_pointer(buf,t->arguments[0],t->arguments[1]);
        ctx.arguments[2]=actual_pointer(buf,t->arguments[2],t->arguments[3]);
        observe_leaf(&ctx);
        if(ctx.observation[0]!=t->expected)fail("actual source and ABI result");
        if(ctx.observation[1]!=ctx.observation[2]||ctx.observation[1]%16||ctx.observation[14]!=ctx.observation[15])
            fail("SP/x18 ABI");
        for(size_t reg=19;reg<=29;reg++)
            if(ctx.observation[reg-16]!=(UINT64_C(0x13579bdf24680000)|reg))
                fail("callee-saved integer ABI");
        uint64_t n=t->expected==0?t->arguments[6]:0;
        uint64_t at=0,source_at=0;
        if(n){
            if(n>64||t->arguments[0]==((uint64_t)-1)||t->arguments[2]==((uint64_t)-1)
               ||t->arguments[4]>t->arguments[1]||t->arguments[5]>t->arguments[3]
               ||n>t->arguments[1]-t->arguments[4]||n>t->arguments[3]-t->arguments[5])
                fail("dynamic copy oracle would exceed own allocation");
            at=t->arguments[2]+t->arguments[5];
            source_at=t->arguments[0]+t->arguments[4];
            for(size_t k=0;k<n;k++)
                if(pattern(source_at+k)==pattern(at+k))fail("all copied bytes must actually change");
        }
        check_owned_bytes(buf,n,at,source_at);
        check_scratch(&ctx,n,source_at);
        updated+=(size_t)(n!=0);zero_count+=(size_t)(t->expected==0&&n==0);changed_bytes+=n;
        literal("case ");decimal(i);character(' ');word(ctx.observation[0]);
        for(size_t j=0;j<16;j++){character(' ');word(ctx.observation[j]);}
        character('\n');
        literal("scratch ");decimal(i);character(' ');
        for(size_t j=0;j<64;j++){character(hex[ctx.scratch[j]>>4]);character(hex[ctx.scratch[j]&15]);}
        character('\n');
    }
    bytes=mapping_snapshot();loaded(&targets[0],0,"after",bytes);check_owned_map("after",mapped,bytes);
    if(system_call(SYS_MUNMAP_OWN,(long)(uintptr_t)mapped,OWN_LENGTH,0,0,0,0))fail("unmap only own allocation");
    literal("buffer dynamic_guarded_snapshot_copy_stack_canaries_LR 413 ");decimal(updated);character(' ');decimal(zero_count);character(' ');decimal(changed_bytes);character('\n');flush();return 0;
}
