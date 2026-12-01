.text
.p2align 4
.globl hia_program_llvm_budget_values
.type hia_program_llvm_budget_values,@function
hia_program_llvm_budget_values:
 push %rbp
 push %rbx
 push %r12
 push %r13
 push %r14
 push %r15
 sub $8,%rsp
 mov %rdi,%r12
 mov %rsi,%r13
 mov %rdx,%r14
 mov %rcx,%r15
 mov %r8,%rbx
 mov %r9,%rbp
 test %r12,%r12
 jz .Lbad
 test %r14,%r14
 jz .Lbad
 test %rbx,%rbx
 jz .Lbad
 cmp $128,%r13
 jb .Lbad
 cmp $167772160,%r15
 jb .Lbad
 cmp $2048,%rbp
 jne .Lbad
 test $7,%rbx
 jnz .Lbad
 test $7,%r14
 jnz .Lbad
 mov %r12,%rax
 add %r13,%rax
 jc .Lbad
 mov %r14,%rcx
 add %r15,%rcx
 jc .Lbad
 mov %rbx,%rdx
 add %rbp,%rdx
 jc .Lbad
 cmp %rcx,%r12
 jae .Lone
 cmp %rax,%r14
 jb .Lbad
.Lone:
 cmp %rdx,%r12
 jae .Ltwo
 cmp %rax,%rbx
 jb .Lbad
.Ltwo:
 cmp %rdx,%r14
 jae .Lthree
 cmp %rcx,%rbx
 jb .Lbad
.Lthree:
 movabs $0x3130564742414948,%rax
 cmp %rax,(%r12)
 jne .Lbad
 cmpq $1,8(%r12)
 ja .Lbad
 mov %r14,568(%r14)
 mov %rbx,576(%r14)
 mov %r12,584(%r14)
 mov %r13,592(%r14)
 movq $0,256(%r14)
.Lloop:
 mov %r12,%rdi
 mov %r13,%rsi
 mov %r14,%rdx
 mov %r15,%rcx
 mov %rbx,%r8
 mov %rbp,%r9
 call budget_values_policy_hole
 test %eax,%eax
 jz .Lreturn
 cmp $1,%eax
 je .Lsyscall
 cmp $2,%eax
 je .Llock
 cmp $3,%eax
 je .Lunlock
 cmp $4,%eax
 je .Lvalue
 cmp $5,%eax
 je .Lcopy
 cmp $6,%eax
 je .Lpipe
 cmp $7,%eax
 je .Lloop
 jmp .Lreturn
.Lsyscall:
 mov 480(%r14),%rax
 mov 488(%r14),%rdi
 mov 496(%r14),%rsi
 mov 504(%r14),%rdx
 mov 512(%r14),%r10
 mov 520(%r14),%r8
 mov 528(%r14),%r9
 syscall
 jmp .Lfeedback
.Llock:
 xor %eax,%eax
 mov $1,%edx
 lock cmpxchgl %edx,64(%rbx)
 jmp .Lfeedback
.Lunlock:
 movl $0,64(%rbx)
 mov $202,%eax
 lea 64(%rbx),%rdi
 mov $129,%esi
 mov $2147483647,%edx
 xor %r10d,%r10d
 xor %r8d,%r8d
 xor %r9d,%r9d
 syscall
 jmp .Lfeedback
.Lvalue:
 mov 440(%r14),%rdi
 mov 448(%r14),%rsi
 lea 16384(%r14),%rdx
 mov $65536,%ecx
 mov 48(%rbx),%r8
 mov 56(%rbx),%r9
 call *40(%rbx)
 mov %eax,%eax
 jmp .Lfeedback
.Lcopy:
 mov 480(%r14),%rsi
 mov 488(%r14),%rdi
 mov 496(%r14),%rcx
 rep movsb
 xor %eax,%eax
 jmp .Lfeedback
.Lpipe:
 mov 440(%r14),%rdi
 mov 448(%r14),%rsi
 mov 456(%r14),%rdx
 mov 464(%r14),%rcx
 lea 33554432(%r14),%r8
 mov $134217728,%r9d
 call budget_values_analysis_hole
 mov %eax,%eax
.Lfeedback:
 mov %rax,264(%r14)
 jmp .Lloop
.Lbad:
 mov $4294967293,%eax
.Lreturn:
 add $8,%rsp
 pop %r15
 pop %r14
 pop %r13
 pop %r12
 pop %rbx
 pop %rbp
 ret
.size hia_program_llvm_budget_values,.-hia_program_llvm_budget_values
.section .note.GNU-stack,"",@progbits
