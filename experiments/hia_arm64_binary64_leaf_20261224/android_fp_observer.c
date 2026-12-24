/* Independent bitpattern finite-RNE actual observer, no HIA code generation. */
struct fp_case { __UINT64_TYPE__ left,right,status,bits; };
struct fp_mode { __UINT64_TYPE__ fpcr,fpsr; };
struct fp_result { __UINT64_TYPE__ status,bits; };
#define observer_main retained_scalar_reference_main
#include "observer.c"
#undef observer_main
struct fp_context {
    uint64_t function,left,right,requested_cr,requested_sr,
             status,bits,before_cr,after_cr,before_sr,after_sr,
             original_cr,original_sr,restored_cr,restored_sr,
             before_sp,after_sp,before_x18,after_x18,lr_ok,gpr_ok,fpr_ok;
};
struct fp_context *fp_context;
extern void observe_fp(struct fp_context *);
_Static_assert(sizeof(struct fp_context)==176,"exact FP observer ABI context");
_Static_assert(__builtin_offsetof(struct fp_context,status)==40,"exact result offset");
_Static_assert(__builtin_offsetof(struct fp_context,fpr_ok)==168,"exact observer terminal flags");
int observer_main(void){
    limits();size_t mapping_bytes=mapping_snapshot();
    if(sizeof(targets)/sizeof(targets[0])!=1||sizeof(fp_cases)/sizeof(fp_cases[0])!=1154||sizeof(fp_modes)/sizeof(fp_modes[0])!=8)fail("exact finite workload");
    uint64_t observed_cr[8],observed_sr[8];
    size_t calls=0,nonfinite=0,overflow=0,subnormal=0,negative_zero=0;
    loaded(&targets[0],0,"before",mapping_bytes);
    for(size_t i=0;i<sizeof(fp_cases)/sizeof(fp_cases[0]);i++){
        const struct fp_case *c=&fp_cases[i];
        for(size_t m=0;m<8;m++){
            struct fp_context ctx;
            volatile unsigned char *zero=(volatile unsigned char*)&ctx;
            for(size_t j=0;j<sizeof(ctx);j++)zero[j]=0;
            ctx.function=(uint64_t)(uintptr_t)targets[0].code;
            ctx.left=c->left;ctx.right=c->right;
            ctx.requested_cr=fp_modes[m].fpcr;ctx.requested_sr=fp_modes[m].fpsr;
            observe_fp(&ctx);
            if(ctx.status!=c->status||ctx.bits!=c->bits)fail("exact independent integer oracle bits/status");
            if(ctx.before_cr!=ctx.after_cr||ctx.before_sr!=ctx.after_sr||
               ctx.original_cr!=ctx.restored_cr||ctx.original_sr!=ctx.restored_sr)
                fail("exact actual FPCR/FPSR restoration and observer entry restoration");
            if((ctx.original_cr&4)!=0||(ctx.before_cr&4)!=0||ctx.before_sp!=ctx.after_sp||ctx.before_sp%16||
               ctx.before_x18!=ctx.after_x18||ctx.lr_ok!=1||ctx.gpr_ok!=1||ctx.fpr_ok!=1)
                fail("actual ABI/LR/nonvolatile GPR and D8-D15 check");
            if(i==0){observed_cr[m]=ctx.before_cr;observed_sr[m]=ctx.before_sr;
                literal("mode ");decimal(m);character(' ');word(ctx.requested_cr);character(' ');word(ctx.requested_sr);character(' ');word(ctx.before_cr);character(' ');word(ctx.before_sr);character('\n');
            }else if(ctx.before_cr!=observed_cr[m]||ctx.before_sr!=observed_sr[m])fail("actual effective mode stable across inputs");
            // Every raw row independently retains actual before/after
            // FPCR/FPSR and returned status+bits. Callee state checks
            // and observer-entry restoration above must pass before row.
            literal("case ");decimal(i);character(' ');decimal(m);character(' ');decimal(ctx.status);character(' ');word(ctx.bits);character(' ');word(ctx.before_cr);character(' ');word(ctx.after_cr);character(' ');word(ctx.before_sr);character(' ');word(ctx.after_sr);character('\n');
            calls++;
            if(ctx.status)nonfinite++;
            else{
                if((ctx.bits&UINT64_C(0x7fffffffffffffff))==UINT64_C(0x7ff0000000000000))overflow++;
                if(ctx.bits==UINT64_C(0x8000000000000000))negative_zero++;
                uint64_t m=ctx.bits&UINT64_C(0x7fffffffffffffff);
                if(m>0&&m<UINT64_C(0x0010000000000000))subnormal++;
            }
        }
    }
    mapping_bytes=mapping_snapshot();loaded(&targets[0],0,"after",mapping_bytes);
    literal("fp_terminal ");decimal(calls);character(' ');decimal(nonfinite);character(' ');decimal(overflow);character(' ');decimal(subnormal);character(' ');decimal(negative_zero);literal(" ABI_X30_D8D15_FPCR_FPSR ");decimal(calls);character('\n');flush();return 0;
}
