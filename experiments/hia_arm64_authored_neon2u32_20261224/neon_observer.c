/* Packed raw-u64 NEON conformance caller. Prior exact FP assembly is reused
 * unchanged except its established GNU macro spelling; no target code here. */
#define observer_main retained_scalar_reference_main
#include "observer.c"
#undef observer_main
struct fp_context {
    uint64_t function,left,right,requested_cr,requested_sr,
             result_x0,ignored_x1,before_cr,after_cr,before_sr,after_sr,
             original_cr,original_sr,restored_cr,restored_sr,
             before_sp,after_sp,before_x18,after_x18,lr_ok,gpr_ok,fpr_ok;
};
struct fp_context *fp_context;
extern void observe_fp(struct fp_context *);
_Static_assert(sizeof(struct fp_context)==176,"exact unchanged FP observer context");
_Static_assert(__builtin_offsetof(struct fp_context,result_x0)==40,"raw u64 X0 ABI offset");
_Static_assert(__builtin_offsetof(struct fp_context,fpr_ok)==168,"exact unchanged FP flags");
struct mode { uint64_t cr,sr; };
static const struct mode modes[]={ {0,0}, {UINT64_C(0x400000),UINT64_C(0x1f)}, {UINT64_C(0x800000),UINT64_C(0x8000000)}, {UINT64_C(0xc00000),UINT64_C(0x800009f)} };
int stock_observer_main(void){
    /* Prior scalar observer sets its original timer and verifies all whole
     * GPR/loaded-byte cases. Do not restart timer in this second phase. */
    if(retained_scalar_reference_main()!=0) fail("original integer ABI observer");
    literal("neon_begin\n");flush();size_t mapping_bytes=mapping_snapshot();
    for(size_t i=0;i<COUNT(targets);i++) loaded(&targets[i],i,"before",mapping_bytes);
    size_t count=0;
    for(size_t i=0;i<COUNT(cases);i++){
        const struct test_case *c=&cases[i];
        for(size_t m=0;m<COUNT(modes);m++){
            struct fp_context ctx;volatile unsigned char *z=(volatile unsigned char*)&ctx;
            for(size_t j=0;j<sizeof(ctx);j++)z[j]=0;
            ctx.function=(uint64_t)(uintptr_t)targets[c->target].code;
            ctx.left=c->arguments[0];ctx.right=c->arguments[1];
            ctx.requested_cr=modes[m].cr;ctx.requested_sr=modes[m].sr;
            observe_fp(&ctx);
            /* Only X0 is specified; X1 is caller-clobbered raw GPR state. */
            if(ctx.result_x0!=c->expected)fail("packed raw X0 result");
            if(ctx.before_cr!=ctx.after_cr||ctx.before_sr!=ctx.after_sr||ctx.original_cr!=ctx.restored_cr||ctx.original_sr!=ctx.restored_sr)fail("NEON FP environment restoration");
            if((ctx.before_cr&UINT64_C(0xc00000))!=modes[m].cr||(ctx.before_sr&UINT64_C(0x0800009f))!=modes[m].sr)fail("actual supported FP mode and status sentinel");
            if((ctx.before_cr&4)||(ctx.original_cr&4)||ctx.before_sp!=ctx.after_sp||ctx.before_sp%16||ctx.before_x18!=ctx.after_x18||ctx.lr_ok!=1||ctx.gpr_ok!=1||ctx.fpr_ok!=1)fail("NEON exact GPR/LR/SP/D8-D15 ABI");
            const uint64_t vals[]={ctx.result_x0,ctx.before_cr,ctx.after_cr,ctx.before_sr,ctx.after_sr,ctx.original_cr,ctx.restored_cr,ctx.original_sr,ctx.restored_sr,ctx.before_sp,ctx.after_sp,ctx.before_x18,ctx.after_x18,ctx.lr_ok,ctx.gpr_ok,ctx.fpr_ok};
            literal("neon_case ");decimal(i);character(' ');decimal(m);
            for(size_t j=0;j<COUNT(vals);j++){character(' ');word(vals[j]);}
            character('\n');count++;
        }
    }
    mapping_bytes=mapping_snapshot();for(size_t i=0;i<COUNT(targets);i++)loaded(&targets[i],i,"after",mapping_bytes);
    literal("neon_terminal ");decimal(count);character(' ');decimal(COUNT(modes));character('\n');flush();return 0;
}
