.intel_syntax noprefix
.text
.global hia_generation_public_compile
.global hia_generation_public_compile_bind
.global hia_generation_public_compile_exception
.global hia_generation_public_compile_engine
.global hia_generation_public_compile_metadata
hia_generation_public_compile:
.Gpc_base:
 mov r10d,1
 jmp .Gpc_entry
.p2align 4
hia_generation_public_compile_bind:
 xor r10d,r10d
 jmp .Gpc_entry
.p2align 4
hia_generation_public_compile_exception:
 mov r10d,2
 jmp .Gpc_entry
.p2align 4
hia_generation_public_compile_engine:
 mov r10d,3
 jmp .Gpc_entry
.p2align 4
hia_generation_public_compile_metadata:
 mov r10d,4
 jmp .Gpc_entry
.Gpc_entry:
 cmp r9,20971520
 jne .Gpc_reject
 test rdi,rdi
 jz .Gpc_reject
 test rdx,rdx
 jz .Gpc_reject
 test r8,r8
 jz .Gpc_reject
 test r8,7
 jnz .Gpc_reject
 test rsi,rsi
 jz .Gpc_reject
 cmp rcx,64
 jb .Gpc_reject
 mov rax,rdi
 add rax,rsi
 jc .Gpc_reject
 test rax,rax
 js .Gpc_reject
 mov r11,rdx
 add r11,rcx
 jc .Gpc_reject
 test r11,r11
 js .Gpc_reject
 push rax
 mov rax,r8
 add rax,r9
 jc .Gpc_range_pop_reject
 test rax,rax
 js .Gpc_range_pop_reject
 cmp rdi,r11
 jae .Gpc_so_ok
 cmp rdx,[rsp]
 jb .Gpc_range_pop_reject
.Gpc_so_ok:
 cmp rdi,rax
 jae .Gpc_sw_ok
 cmp r8,[rsp]
 jb .Gpc_range_pop_reject
.Gpc_sw_ok:
 cmp rdx,rax
 jae .Gpc_ow_ok
 cmp r8,r11
 jb .Gpc_range_pop_reject
.Gpc_ow_ok:
 add rsp,8
 cmp r10d,0
 je .Gpc_bind_wire
 cmp r10d,1
 je .Gpc_compile_wire
 cmp r10d,2
 je .Gpc_exception_wire
 cmp r10d,3
 je .Gpc_engine_wire
 cmp rsi,32
 jne .Gpc_reject
 movabs rax,0x31304d4c4c414948
 cmp [rdi],rax
 jne .Gpc_reject
 mov rax,[rdi+8]
 or rax,[rdi+16]
 or rax,[rdi+24]
 jnz .Gpc_reject
 jmp .Gpc_identity
.Gpc_engine_wire:
 cmp rsi,64
 jb .Gpc_reject
 movabs rax,0x3130564c4c414948
 cmp [rdi],rax
 jne .Gpc_reject
 cmp QWORD PTR [rdi+8],2
 ja .Gpc_reject
 cmp QWORD PTR [rdi+16],1
 ja .Gpc_reject
 mov rax,rsi
 sub rax,64
 cmp rax,[rdi+24]
 jne .Gpc_reject
 mov rax,[rdi+32]
 or rax,[rdi+40]
 or rax,[rdi+48]
 or rax,[rdi+56]
 jnz .Gpc_reject
 jmp .Gpc_identity
.Gpc_bind_wire:
 cmp rsi,256
 jne .Gpc_reject
 cmp rcx,128
 jb .Gpc_reject
 movabs rax,0x3142435047414948
 cmp [rdi],rax
 jne .Gpc_reject
 mov r11d,136
.Gpc_bind_reserved:
 cmp QWORD PTR [rdi+r11],0
 jne .Gpc_reject
 add r11,8
 cmp r11,256
 jb .Gpc_bind_reserved
 jmp .Gpc_save
.Gpc_compile_wire:
 cmp rsi,256
 jb .Gpc_reject
 cmp rcx,512
 jb .Gpc_reject
 movabs rax,0x314342564d414948
 cmp [rdi],rax
 jne .Gpc_reject
 cmp QWORD PTR [rdi+8],1
 ja .Gpc_reject
 je .Gpc_retire_wire
 cmp rcx,1049088
 jb .Gpc_reject
 cmp QWORD PTR [rdi+16],0
 jne .Gpc_reject
 cmp QWORD PTR [rdi+88],0
 jne .Gpc_reject
 mov rax,[rdi+40]
 test rax,rax
 jz .Gpc_reject
 cmp rax,8388608
 ja .Gpc_reject
 mov r11,[rdi+48]
 cmp r11,5136
 ja .Gpc_reject
 add rax,r11
 jc .Gpc_reject
 mov r11,[rdi+56]
 test r11,r11
 jz .Gpc_reject
 cmp r11,4095
 ja .Gpc_reject
 add rax,r11
 jc .Gpc_reject
 add rax,256
 jc .Gpc_reject
 cmp rax,rsi
 jne .Gpc_reject
 mov r11d,96
 jmp .Gpc_compile_reserved
.Gpc_retire_wire:
 cmp rsi,256
 jne .Gpc_reject
 mov r11d,16
.Gpc_compile_reserved:
 cmp QWORD PTR [rdi+r11],0
 jne .Gpc_reject
 add r11,8
 cmp r11,256
 jb .Gpc_compile_reserved
 jmp .Gpc_identity
.Gpc_exception_wire:
 cmp rsi,128
 jne .Gpc_reject
 cmp rcx,128
 jb .Gpc_reject
 movabs rax,0x314543564d414948
 cmp [rdi],rax
 jne .Gpc_reject
 cmp QWORD PTR [rdi+8],1
 ja .Gpc_reject
 mov r11d,16
.Gpc_exception_reserved:
 cmp QWORD PTR [rdi+r11],0
 jne .Gpc_reject
 add r11,8
 cmp r11,128
 jb .Gpc_exception_reserved
.Gpc_identity:
 movabs rax,0x3157435047414948
 cmp [r8],rax
 jne .Gpc_reject
 cmp [r8+8],r8
 jne .Gpc_reject
 lea rax,[rip+.Gpc_base]
 cmp [r8+24],rax
 jne .Gpc_reject
.Gpc_save:
 push rbx
 push rbp
 push r12
 push r13
 push r14
 push r15
 sub rsp,24
 mov r12,rdi
 mov r13,rsi
 mov r14,rdx
 mov r15,rcx
 mov rbx,r8
 mov rbp,r9
 mov [rsp],r10
 mov eax,39
 syscall
 cmp rax,-4095
 jae .Gpc_saved_reject
 cmp QWORD PTR [rsp],0
 je .Gpc_lock
 cmp [rbx+16],rax
 jne .Gpc_saved_reject
.Gpc_lock:
 xor eax,eax
 mov r11d,1
 lock cmpxchg QWORD PTR [rbx+120],r11
 jnz .Gpc_saved_reject
 mov rax,[rsp]
 mov [rbx+40],rax
 mov QWORD PTR [rbx+48],0
 mov QWORD PTR [rbx+56],0
.Gpc_policy:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 .byte 0xe8
.global generation_public_compile_policy_hole
generation_public_compile_policy_hole: .long 0
 cmp eax,0
 je .Gpc_done
 cmp eax,1
 je .Gpc_syscall
 cmp eax,2
 je .Gpc_self
 cmp eax,3
 je .Gpc_actual_entry
 cmp eax,4
 je .Gpc_pid
 cmp eax,5
 je .Gpc_value
 cmp eax,6
 je .Gpc_public_bind
 cmp eax,7
 je .Gpc_public
 cmp eax,8
 je .Gpc_codec
 cmp eax,9
 je .Gpc_facts
 cmp eax,10
 je .Gpc_hash
 cmp eax,11
 je .Gpc_engine
 cmp eax,12
 je .Gpc_meta
 cmp eax,13
 je .Gpc_native_result
 cmp eax,14
 je .Gpc_policy
 jmp .Gpc_done
.Gpc_syscall:
 mov rax,[r14]
 mov rdi,[r14+16]
 mov rsi,[r14+24]
 mov rdx,[r14+32]
 mov r10,[r14+40]
 mov r8,[r14+48]
 mov r9,[r14+56]
 syscall
 jmp .Gpc_child_return
.Gpc_self:
 mov rax,rbx
 jmp .Gpc_child_return
.Gpc_actual_entry:
 lea rax,[rip+.Gpc_base]
 jmp .Gpc_child_return
.Gpc_pid:
 mov eax,39
 syscall
 jmp .Gpc_child_return
.Gpc_frame:
 mov rdi,[r14]
 add rdi,rbx
 mov rsi,[r14+8]
 mov rdx,[r14+16]
 add rdx,rbx
 mov rcx,[r14+24]
 ret
.Gpc_value:
 call .Gpc_frame
 mov r8,[rbx+136]
 mov r9,[rbx+144]
 mov rax,[rbx+128]
 call rax
 jmp .Gpc_child_return
.Gpc_public_bind:
 call .Gpc_frame
 mov r8,[rbx+64]
 mov r9,538968064
 mov rax,[rbx+216]
 call rax
 jmp .Gpc_child_return
.Gpc_public:
 call .Gpc_frame
 mov r8,[rbx+64]
 mov r9,538968064
 mov rax,[rbx+208]
 call rax
 jmp .Gpc_child_return
.Gpc_codec:
 call .Gpc_frame
 lea r8,[rbx+13762560]
 mov r9d,32
 .byte 0xe8
.global generation_public_compile_codec_hole
generation_public_compile_codec_hole: .long 0
 jmp .Gpc_child_return
.Gpc_facts:
 call .Gpc_frame
 mov r8,[rbx+64]
 mov r9,538968064
 mov rax,[rbx+248]
 call rax
 jmp .Gpc_child_return
.Gpc_hash:
 call .Gpc_frame
 lea r8,[rbx+16777216]
 mov r9d,1184
 .byte 0xe8
.global generation_public_compile_hash_hole
generation_public_compile_hash_hole: .long 0
 jmp .Gpc_child_return
.Gpc_engine:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,[rbx+64]
 mov r9,538968064
 mov rax,[rbx+232]
 call rax
 jmp .Gpc_child_return
.Gpc_meta:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,[rbx+64]
 mov r9,538968064
 mov rax,[rbx+240]
 call rax
.Gpc_child_return:
 mov [rbx+56],rax
 jmp .Gpc_policy
.Gpc_native_result:
 mov rax,[rbx+256]
.Gpc_done:
 mov [rsp+8],rax
 xor eax,eax
 xchg QWORD PTR [rbx+120],rax
 mov rax,[rsp+8]
.Gpc_saved_return:
 add rsp,24
 pop r15
 pop r14
 pop r13
 pop r12
 pop rbp
 pop rbx
 ret
.Gpc_saved_reject:
 mov eax,0xfffffffd
 jmp .Gpc_saved_return
.Gpc_range_pop_reject:
 add rsp,8
.Gpc_reject:
 mov eax,0xfffffffd
 ret
.section .note.GNU-stack,"",@progbits
