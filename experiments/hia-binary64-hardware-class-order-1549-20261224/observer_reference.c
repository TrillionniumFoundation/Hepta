#include <stdint.h>
#include <xmmintrin.h>
#include <string.h>
typedef uint64_t (*leaf_fn)(uint64_t,uint64_t);
typedef struct {uint64_t result,sp_before,sp_after,gpr_ok;uint32_t before,after,original,restored;} observation;
uint32_t supported_mxcsr_mask(void) {
 unsigned char state[512] __attribute__((aligned(16)));
 __asm__ volatile("fxsave %0" : "=m"(state));
 uint32_t mask;memcpy(&mask,state+28,sizeof(mask));return mask?mask:0xffbfU;
}
int observe_leaf(leaf_fn leaf,uint64_t a,uint64_t b,uint32_t chosen,observation *out) {
 uint32_t original=_mm_getcsr();if(chosen&~supported_mxcsr_mask())return -1;
 register uint64_t bx __asm__("rbx")=UINT64_C(0x13579bdf24680003);
 register uint64_t bp __asm__("rbp")=UINT64_C(0x13579bdf24680005);
 register uint64_t r12 __asm__("r12")=UINT64_C(0x13579bdf2468000c);
 register uint64_t r13 __asm__("r13")=UINT64_C(0x13579bdf2468000d);
 register uint64_t r14 __asm__("r14")=UINT64_C(0x13579bdf2468000e);
 register uint64_t r15 __asm__("r15")=UINT64_C(0x13579bdf2468000f);
 uintptr_t sp0,sp1;
 _mm_setcsr(chosen);out->before=_mm_getcsr();
 __asm__ volatile("" : "+r"(bx),"+r"(bp),"+r"(r12),"+r"(r13),"+r"(r14),"+r"(r15) : : "memory");
 __asm__ volatile("mov %%rsp,%0":"=r"(sp0)::"memory");
 uint64_t result=leaf(a,b);
 __asm__ volatile("mov %%rsp,%0":"=r"(sp1)::"memory");
 __asm__ volatile("" : "+r"(bx),"+r"(bp),"+r"(r12),"+r"(r13),"+r"(r14),"+r"(r15) : : "memory");
 out->after=_mm_getcsr();_mm_setcsr(original);
 out->original=original;out->restored=_mm_getcsr();out->result=result;out->sp_before=sp0;out->sp_after=sp1;
 out->gpr_ok=(bx==UINT64_C(0x13579bdf24680003)&&bp==UINT64_C(0x13579bdf24680005)&&r12==UINT64_C(0x13579bdf2468000c)&&r13==UINT64_C(0x13579bdf2468000d)&&r14==UINT64_C(0x13579bdf2468000e)&&r15==UINT64_C(0x13579bdf2468000f));
 return out->restored==original?0:-2;
}

typedef uint32_t (*class_fn)(uint64_t);
typedef uint32_t (*order_fn)(uint64_t,uint64_t);
int observe_class(class_fn leaf,uint64_t a,uint32_t chosen,observation *out) {
 uint32_t original=_mm_getcsr();if(chosen&~supported_mxcsr_mask())return -1;
 register uint64_t bx __asm__("rbx")=UINT64_C(0x13579bdf24680003);
 register uint64_t bp __asm__("rbp")=UINT64_C(0x13579bdf24680005);
 register uint64_t r12 __asm__("r12")=UINT64_C(0x13579bdf2468000c);
 register uint64_t r13 __asm__("r13")=UINT64_C(0x13579bdf2468000d);
 register uint64_t r14 __asm__("r14")=UINT64_C(0x13579bdf2468000e);
 register uint64_t r15 __asm__("r15")=UINT64_C(0x13579bdf2468000f);
 uintptr_t sp0,sp1;
 _mm_setcsr(chosen);out->before=_mm_getcsr();
 __asm__ volatile("" : "+r"(bx),"+r"(bp),"+r"(r12),"+r"(r13),"+r"(r14),"+r"(r15) : : "memory");
 __asm__ volatile("mov %%rsp,%0":"=r"(sp0)::"memory");
 uint32_t result=leaf(a);
 __asm__ volatile("mov %%rsp,%0":"=r"(sp1)::"memory");
 __asm__ volatile("" : "+r"(bx),"+r"(bp),"+r"(r12),"+r"(r13),"+r"(r14),"+r"(r15) : : "memory");
 out->after=_mm_getcsr();_mm_setcsr(original);
 out->original=original;out->restored=_mm_getcsr();out->result=result;out->sp_before=sp0;out->sp_after=sp1;
 out->gpr_ok=(bx==UINT64_C(0x13579bdf24680003)&&bp==UINT64_C(0x13579bdf24680005)&&r12==UINT64_C(0x13579bdf2468000c)&&r13==UINT64_C(0x13579bdf2468000d)&&r14==UINT64_C(0x13579bdf2468000e)&&r15==UINT64_C(0x13579bdf2468000f));
 return out->restored==original?0:-2;
}
int observe_order(order_fn leaf,uint64_t a,uint64_t b,uint32_t chosen,observation *out) {
 uint32_t original=_mm_getcsr();if(chosen&~supported_mxcsr_mask())return -1;
 register uint64_t bx __asm__("rbx")=UINT64_C(0x13579bdf24680003);
 register uint64_t bp __asm__("rbp")=UINT64_C(0x13579bdf24680005);
 register uint64_t r12 __asm__("r12")=UINT64_C(0x13579bdf2468000c);
 register uint64_t r13 __asm__("r13")=UINT64_C(0x13579bdf2468000d);
 register uint64_t r14 __asm__("r14")=UINT64_C(0x13579bdf2468000e);
 register uint64_t r15 __asm__("r15")=UINT64_C(0x13579bdf2468000f);
 uintptr_t sp0,sp1;
 _mm_setcsr(chosen);out->before=_mm_getcsr();
 __asm__ volatile("" : "+r"(bx),"+r"(bp),"+r"(r12),"+r"(r13),"+r"(r14),"+r"(r15) : : "memory");
 __asm__ volatile("mov %%rsp,%0":"=r"(sp0)::"memory");
 uint32_t result=leaf(a,b);
 __asm__ volatile("mov %%rsp,%0":"=r"(sp1)::"memory");
 __asm__ volatile("" : "+r"(bx),"+r"(bp),"+r"(r12),"+r"(r13),"+r"(r14),"+r"(r15) : : "memory");
 out->after=_mm_getcsr();_mm_setcsr(original);
 out->original=original;out->restored=_mm_getcsr();out->result=result;out->sp_before=sp0;out->sp_after=sp1;
 out->gpr_ok=(bx==UINT64_C(0x13579bdf24680003)&&bp==UINT64_C(0x13579bdf24680005)&&r12==UINT64_C(0x13579bdf2468000c)&&r13==UINT64_C(0x13579bdf2468000d)&&r14==UINT64_C(0x13579bdf2468000e)&&r15==UINT64_C(0x13579bdf2468000f));
 return out->restored==original?0:-2;
}
