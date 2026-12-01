.text
.global hia_generation_runtime_publication_owner_bridge
.type hia_generation_runtime_publication_owner_bridge,@function
hia_generation_runtime_publication_owner_bridge:
 push %r12
 push %r13
 push %r14
 push %r15
 push %rbx
 push %rbp
 sub $24,%rsp
 mov %rdi,%r12
 mov %rsi,%r13
 mov %rdx,%r14
 mov %rcx,%r15
 mov %r8,%rbx
 mov %r9,%rbp
.Lowner:
 mov %r12,%rdi
 mov %r13,%rsi
 mov %r14,%rdx
 mov %r15,%rcx
 mov %rbx,%r8
 mov %rbp,%r9
 .byte 0xe8
.global public_methods_owner_hole
public_methods_owner_hole:
 .long 0
 cmp $27,%eax
 jne .Laction
 mov %r12,%rdi
 mov %r13,%rsi
 mov %r14,%rdx
 mov %r15,%rcx
 mov %rbx,%r8
 mov %rbp,%r9
 .byte 0xe8
.global public_methods_policy_hole
public_methods_policy_hole:
 .long 0
.Laction:
 cmp $27,%eax
 je .Lowner
 cmp $31,%eax
 je .Lpc2_borrow
 cmp $32,%eax
 je .Lpublication_clock
 cmp $33,%eax
 je .Lpublication_large_handles
 cmp $34,%eax
 je .Lpublication_arguments
 cmp $29,%eax
 je .Lcoord_read
 cmp $30,%eax
 je .Lcoord_write
 cmp $28,%eax
 jne .Lextra_action
 movq $0,(%rsp)
 movq $10000000,8(%rsp)
 mov 1088(%rbx),%rdi
 add $7343144,%rdi
 jc .Lcoord_bad
 mov $128,%esi
 mov $1,%edx
 mov %rsp,%r10
 xor %r8d,%r8d
 xor %r9d,%r9d
 mov $202,%eax
 syscall
 mov %rax,384(%r14)
 jmp .Lowner
.Lcoord_read:
 cmpq $1,64(%rbx)
 jne .Lcoord_bad
 cmpq $8388608,1096(%rbx)
 jne .Lcoord_bad
 mov 1088(%rbx),%rsi
 test %rsi,%rsi
 jz .Lcoord_bad
 add $7343104,%rsi
 jc .Lcoord_bad
 lea 7680(%r14),%rdi
 mov $64,%ecx
 cld
 rep movsq
 xor %eax,%eax
 jmp .Lcoord_done
.Lcoord_write:
 cmpq $1,64(%rbx)
 jne .Lcoord_bad
 cmpq $8388608,1096(%rbx)
 jne .Lcoord_bad
 mov 1088(%rbx),%rdi
 test %rdi,%rdi
 jz .Lcoord_bad
 add $7343104,%rdi
 jc .Lcoord_bad
 lea 7680(%r14),%rsi
 mov $64,%ecx
 cld
 rep movsq
 mov 1088(%rbx),%rdi
 add $7343144,%rdi
 mov $129,%esi
 mov $2147483647,%edx
 xor %r10d,%r10d
 xor %r8d,%r8d
 xor %r9d,%r9d
 mov $202,%eax
 syscall
 xor %eax,%eax
 jmp .Lcoord_done
.Lcoord_bad:
 mov $-22,%rax
.Lcoord_done:
 mov %rax,384(%r14)
 jmp .Lowner
.Lpc2_borrow:
 lea 4096(%r14),%rdi
 mov $128,%esi
 lea 16384(%r14),%rdx
 mov $100679680,%ecx
 mov %rbx,%r8
 mov $2048,%r9d
 .byte 0xe8
.global public_methods_publication_borrow_hole
public_methods_publication_borrow_hole:
 .long 0
 mov %rax,384(%r14)
 jmp .Lowner
.Lpublication_clock:
 mov $1,%edi
 lea 3072(%r14),%rsi
 mov $228,%eax
 syscall
 mov %rax,384(%r14)
 jmp .Lowner
.Lpublication_large_handles:
 lea 100696064(%r14),%rdi
 mov 568(%r14),%rsi
 lea 16384(%r14),%rdx
 mov $100663296,%ecx
 lea 256(%rbx),%r8
 mov $256,%r9d
 .byte 0xe8
.global public_methods_publication_large_handles_hole
public_methods_publication_large_handles_hole:
 .long 0
 mov %rax,384(%r14)
 jmp .Lowner
.Lpublication_arguments:
 lea 4096(%r14),%rdi
 mov $128,%esi
 lea 16384(%r14),%rdx
 mov $1048576,%ecx
 mov %rbx,%r8
 mov $2048,%r9d
 .byte 0xe8
.global public_methods_publication_arguments_hole
public_methods_publication_arguments_hole:
 .long 0
 mov %rax,384(%r14)
 jmp .Lowner
.Lreturn:
 add $24,%rsp
 pop %rbp
 pop %rbx
 pop %r15
 pop %r14
 pop %r13
 pop %r12
 ret
.global public_methods_control_read_entry
public_methods_control_read_entry:
.Lextra_action:
 cmp $35,%eax
 jne .Lreturn
 cmpq $1,64(%rbx)
 jne .Lcoord_bad
 cmpq $8388608,1096(%rbx)
 jne .Lcoord_bad
 mov 1088(%rbx),%rsi
 test %rsi,%rsi
 jz .Lcoord_bad
 mov %rsi,%rax
 add $8388608,%rax
 jc .Lcoord_bad
 add $7340032,%rsi
 lea 16384(%r14),%rdi
 mov $64,%ecx
 cld
 rep movsq
 xor %eax,%eax
 jmp .Lcoord_done
.p2align 10
