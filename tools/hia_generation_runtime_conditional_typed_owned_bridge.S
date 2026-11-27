.text
.p2align 4
.global hia_generation_runtime_conditional_owned
.type hia_generation_runtime_conditional_owned,@function
.hidden hia_runtime_conditional_owned_policy
.hidden hia_runtime_conditional_owned_value
hia_generation_runtime_conditional_owned:
    cmp $128,%rsi
    jne .Lbad
    cmp $2048,%r9
    jne .Lbad
    test %rdi,%rdi
    jz .Lbad
    test %rdx,%rdx
    jz .Lbad
    test %r8,%r8
    jz .Lbad
    test $7,%rdx
    jnz .Lbad
    test $7,%r8
    jnz .Lbad
    movabs $3625751005423028552,%rax
    cmp %rax,(%rdi)
    jne .Lbad
    cmpq $2,8(%rdi)
    ja .Lbad
    jne .Llarge
    cmp $512,%rcx
    je .Lsize_ok
.Llarge:
    cmp $1048576,%rcx
    jne .Lbad
.Lsize_ok:
    mov %rdi,%r10
    add $128,%r10
    jc .Lbad
    mov %rdx,%r11
    add %rcx,%r11
    jc .Lbad
    mov %r8,%rax
    add $2048,%rax
    jc .Lbad
    cmp %r11,%rdi
    jae .Lso_ok
    cmp %r10,%rdx
    jb .Lbad
.Lso_ok:
    cmp %rax,%rdi
    jae .Lsw_ok
    cmp %r10,%r8
    jb .Lbad
.Lsw_ok:
    cmp %rax,%rdx
    jae .Low_ok
    cmp %r11,%r8
    jb .Lbad
.Low_ok:
    push %rbp
    push %rbx
    push %r12
    push %r13
    push %r14
    push %r15
    sub $65544,%rsp
    mov %rdi,%r12
    mov %rdx,%r15
    mov %r8,%r14
    mov %rcx,%rbx
    mov %rsp,%r13
    mov %rsp,%rdi
    xor %eax,%eax
    mov $8192,%ecx
    cld
    rep stosq
    mov %r14,16400(%r13)
    mov %rbx,16424(%r13)
    lea .Lvalue_after(%rip),%rax
    movslq -4(%rax),%rdx
    add %rdx,%rax
    mov %rax,16408(%r13)
    xor %ebp,%ebp
.Lloop:
    mov %r12,%rdi
    mov $128,%esi
    mov %r13,%rdx
    mov $65536,%ecx
    test %ebp,%ebp
    jz .Lcall
    lea 19328(%r13),%rdi
    mov 16488(%r13),%rdx
    add $4096,%rdx
    mov $1048576,%ecx
.Lcall:
    mov %r14,%r8
    mov $2048,%r9d
    call hia_runtime_conditional_owned_policy
    test %ebp,%ebp
    jnz .Linner_result
    cmp $2,%eax
    je .Lloop
    cmp $3,%eax
    je .Lsyscall
    cmp $4,%eax
    je .Llock
    cmp $5,%eax
    je .Lunlock
    cmp $6,%eax
    je .Lmemory
    cmp $7,%eax
    je .Linner_start
    test %eax,%eax
    jz .Lcopy
    jmp .Lreturn
.Linner_start:
    mov 16488(%r13),%rax
    add $4096,%rax
    movq $0,16408(%rax)
    mov $1,%ebp
    jmp .Lloop
.Linner_result:
    cmp $2,%eax
    je .Lloop
    cmp $1,%eax
    je .Lvalue
.Linner_done:
    mov %eax,%eax
    mov %rax,16392(%r13)
    xor %ebp,%ebp
    jmp .Lloop
.Lvalue:
    mov 16488(%r13),%rax
    add $4096,%rax
    mov 16424(%rax),%rsi
    cmp $128,%rsi
    jb .Linner_bad
    cmp $16384,%rsi
    ja .Linner_bad
    lea 65536(%rax),%rdi
    lea 98304(%rax),%rdx
    mov $32768,%ecx
    lea 512(%r14),%r8
    mov $256,%r9d
    call hia_runtime_conditional_owned_value
.Lvalue_after:
    mov %eax,%eax
    mov 16488(%r13),%rdx
    mov %rax,20512(%rdx)
    jmp .Lloop
.Linner_bad:
    mov $0xfffffffd,%eax
    jmp .Linner_done
.Llock:
    xor %eax,%eax
    mov $1,%edx
    lock cmpxchgl %edx,64(%r14)
    mov %eax,%eax
    mov %rax,16392(%r13)
    jmp .Lloop
.Lunlock:
    movl $0,64(%r14)
    lea 64(%r14),%rdi
    mov $129,%esi
    mov $2147483647,%edx
    xor %r10d,%r10d
    xor %r8d,%r8d
    xor %r9d,%r9d
    mov $202,%eax
    syscall
    mov %rax,16392(%r13)
    jmp .Lloop
.Lmemory:
    mov 16688(%r13),%rax
    mov 16696(%r13),%rcx
    cmp $65536,%rax
    ja .Lowned_bad
    mov %rax,%rdx
    add %rcx,%rdx
    jc .Lowned_bad
    cmp $65536,%rdx
    ja .Lowned_bad
    lea (%r13,%rax),%rdi
    mov 16680(%r13),%rsi
    cmpq $0,16704(%r13)
    je .Lmemory_copy
    xchg %rsi,%rdi
.Lmemory_copy:
    cld
    rep movsb
    movq $0,16392(%r13)
    jmp .Lloop
.Lsyscall:
    mov 16616(%r13),%rdi
    mov 16624(%r13),%rsi
    mov 16632(%r13),%rdx
    mov 16640(%r13),%r10
    mov 16648(%r13),%r8
    mov 16656(%r13),%r9
    mov 16664(%r13),%rax
    test $1,%rax
    jz .La1r
    add %r13,%rdi
.La1r:
    test $64,%rax
    jz .La2l
    add %r14,%rdi
.La2l:
    test $2,%rax
    jz .La2r
    add %r13,%rsi
.La2r:
    test $128,%rax
    jz .La3l
    add %r14,%rsi
.La3l:
    test $4,%rax
    jz .La3r
    add %r13,%rdx
.La3r:
    test $256,%rax
    jz .La4l
    add %r14,%rdx
.La4l:
    test $8,%rax
    jz .La4r
    add %r13,%r10
.La4r:
    test $512,%rax
    jz .La5l
    add %r14,%r10
.La5l:
    test $16,%rax
    jz .La5r
    add %r13,%r8
.La5r:
    test $1024,%rax
    jz .La6l
    add %r14,%r8
.La6l:
    test $32,%rax
    jz .La6r
    add %r13,%r9
.La6r:
    test $2048,%rax
    jz .Lsyscall_go
    add %r14,%r9
.Lsyscall_go:
    mov 16608(%r13),%rax
    syscall
    mov %rax,16392(%r13)
    jmp .Lloop
.Lcopy:
    mov $512,%ecx
    cmpq $2,16432(%r13)
    je .Lcopy_header
    mov 160(%r13),%rax
    cmp $128,%rax
    ja .Lowned_bad
    shl $6,%rax
    add %rax,%rcx
.Lcopy_header:
    mov %r13,%rsi
    mov %r15,%rdi
    cld
    rep movsb
    cmpq $2,16432(%r13)
    je .Lcopied
    cmpq $1,232(%r13)
    jne .Lcopied
    mov 216(%r13),%rcx
    cmp $7175,%rcx
    ja .Lowned_bad
    lea 41472(%r13),%rsi
    lea 524288(%r15),%rdi
    rep movsb
    cmpq $1,392(%r13)
    jne .Lowned_bad
    mov 376(%r13),%rcx
    cmp $16321,%rcx
    ja .Lowned_bad
    lea 49152(%r13),%rsi
    lea 565248(%r15),%rdi
    rep movsb
.Lcopied:
    xor %eax,%eax
    jmp .Lreturn
.Lowned_bad:
    mov $0xfffffffd,%eax
.Lreturn:
    add $65544,%rsp
    pop %r15
    pop %r14
    pop %r13
    pop %r12
    pop %rbx
    pop %rbp
    ret
.Lbad:
    mov $0xfffffffd,%eax
    ret
.size hia_generation_runtime_conditional_owned,.-hia_generation_runtime_conditional_owned
.section .note.GNU-stack,"",@progbits
