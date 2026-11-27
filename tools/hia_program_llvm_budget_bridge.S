.text
.globl hia_program_llvm_budget
.type hia_program_llvm_budget,@function
hia_program_llvm_budget:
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
 jz .Linvalid
 test %r14,%r14
 jz .Linvalid
 test %rbx,%rbx
 jz .Linvalid
 cmp $64,%r13
 jb .Linvalid
 cmp $65536,%r15
 jb .Linvalid
 cmp $134217728,%rbp
 jne .Linvalid
 test $7,%rbx
 jnz .Linvalid
 mov %r12,%rax
 add %r13,%rax
 jc .Linvalid
 mov %r14,%rcx
 add %r15,%rcx
 jc .Linvalid
 mov %rbx,%rdx
 add %rbp,%rdx
 jc .Linvalid
 cmp %rcx,%r12
 jae .Ldisjoint_so
 cmp %rax,%r14
 jb .Linvalid
.Ldisjoint_so:
 cmp %rdx,%r12
 jae .Ldisjoint_sw
 cmp %rax,%rbx
 jb .Linvalid
.Ldisjoint_sw:
 cmp %rdx,%r14
 jae .Ldisjoint_ow
 cmp %rcx,%rbx
 jb .Linvalid
.Ldisjoint_ow:
 movq $0,(%rsp)
 movabs $3549761501701163336,%rax
 cmp %rax,(%r12)
 jne .Lpipeline_begin
 movq $1,(%rsp)
 jmp .Lpolicy
.Lpipeline_begin:
 mov %r14,%rdi
 xor %eax,%eax
 mov $512,%ecx
 rep stosb
.Lpolicy:
 mov %r12,%rdi
 mov %r13,%rsi
 mov %r14,%rdx
 mov %r15,%rcx
 mov %rbx,%r8
 mov %rbp,%r9
 call budget_owner_hole
 cmpq $1,(%rsp)
 je .Lreturn
 test %eax,%eax
 jz .Lreturn
 cmp $1,%eax
 je .Ldecode
 cmp $2,%eax
 je .Lgraph
 cmp $3,%eax
 je .Lheap
 cmp $4,%eax
 je .Lreport
 cmp $5,%eax
 je .Lhash
 jmp .Linvalid
.Ldecode:
 lea 64(%r12),%rdi
 mov 16(%r12),%rsi
 mov %rbx,%rdx
 mov $25165824,%ecx
 lea 109051904(%rbx),%r8
 mov $25165824,%r9d
 call budget_decode_hole
 jmp .Lfeedback
.Lgraph:
 mov %r12,%rdi
 mov %r13,%rsi
 lea 4096(%r14),%rdx
 mov $32896,%ecx
 mov %rbx,%r8
 mov %rbp,%r9
 call budget_graph_hole
 jmp .Lfeedback
.Lheap:
 mov %r12,%rdi
 mov %r13,%rsi
 lea 4096(%r14),%rdx
 mov $32896,%ecx
 mov %rbx,%r8
 mov %rbp,%r9
 call budget_heap_hole
 jmp .Lfeedback
.Lreport:
 mov %r12,%rdi
 mov %r13,%rsi
 lea 65536(%r14),%rdx
 mov %r15,%rcx
 sub $65536,%rcx
 mov %rbx,%r8
 mov %rbp,%r9
 call budget_report_hole
 jmp .Lfeedback
.Lhash:
 lea 121667584(%rbx),%rdi
 xor %eax,%eax
 mov $1184,%ecx
 rep stosb
 cmpq $0,272(%r14)
 jne .Lhash_report
 lea 64(%r12),%rdi
 mov 16(%r12),%rsi
 jmp .Lhash_arguments
.Lhash_report:
 cmpq $1,272(%r14)
 jne .Linvalid
 lea 65536(%r14),%rdi
 mov 280(%r14),%rsi
 mov %r15,%rax
 sub $65536,%rax
 cmp %rax,%rsi
 ja .Linvalid
.Lhash_arguments:
 mov 288(%r14),%rax
 cmp $134217696,%rax
 ja .Linvalid
 lea (%rbx,%rax),%rdx
 mov $32,%ecx
 lea 121667584(%rbx),%r8
 mov $1184,%r9d
 call budget_hash_hole
.Lfeedback:
 mov %eax,%eax
 mov %rax,264(%r14)
 jmp .Lpolicy
.Linvalid:
 mov $0xfffffffd,%eax
.Lreturn:
 add $8,%rsp
 pop %r15
 pop %r14
 pop %r13
 pop %r12
 pop %rbx
 pop %rbp
 ret
.size hia_program_llvm_budget,.-hia_program_llvm_budget
.section .note.GNU-stack,"",@progbits
