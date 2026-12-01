.intel_syntax noprefix
.text
.globl hia_program_llvm_public_record
.type hia_program_llvm_public_record,@function
hia_program_llvm_public_record:
.Lrecord_entry:
 mov eax,1
 jmp .Lrecord_common
.Lrecord_bind:
 xor eax,eax
.Lrecord_common:
 push rbx
 push rbp
 push r12
 push r13
 push r14
 push r15
 sub rsp,88
 mov [rsp],rax
 mov r12,rdi
 mov r13,rsi
 mov r14,rdx
 mov r15,rcx
 mov rbx,r8
 mov rbp,r9
 cmp rbp,4194304
 jne .Lrecord_bad_unlocked
 cmp r15,128
 jb .Lrecord_bad_unlocked
 test rbx,rbx
 jz .Lrecord_bad_unlocked
 test r14,r14
 jz .Lrecord_bad_unlocked
 mov rax,rbx
 add rax,rbp
 jc .Lrecord_bad_unlocked
 mov rdx,r14
 add rdx,r15
 jc .Lrecord_bad_unlocked
 cmp rbx,rdx
 jae .Lrecord_ow_ok
 cmp r14,rax
 jb .Lrecord_bad_unlocked
.Lrecord_ow_ok:
 mov rdx,r12
 add rdx,r13
 jc .Lrecord_bad_unlocked
 test r13,r13
 jz .Lrecord_bad_unlocked
 test r12,r12
 jz .Lrecord_bad_unlocked
 cmp r12,rax
 jae .Lrecord_sw_ok
 cmp rbx,rdx
 jae .Lrecord_sw_ok
 cmp qword ptr [rsp],1
 jne .Lrecord_bad_unlocked
 cmp r13,536870912
 jne .Lrecord_bad_unlocked
 lea rax,[r12+306184192]
 cmp rbx,rax
 jne .Lrecord_bad_unlocked
.Lrecord_sw_ok:
 mov rax,r14
 add rax,r15
 cmp r12,rax
 jae .Lrecord_so_ok
 cmp r14,rdx
 jae .Lrecord_so_ok
 cmp qword ptr [rsp],1
 jne .Lrecord_bad_unlocked
 cmp r13,536870912
 jne .Lrecord_bad_unlocked
 lea rax,[r12+8192]
 cmp r14,rax
 jne .Lrecord_bad_unlocked
 cmp r15,128
 jne .Lrecord_bad_unlocked
.Lrecord_so_ok:
 xor eax,eax
 mov edx,1
 lock cmpxchg dword ptr [rbx+120],edx
 jnz .Lrecord_busy_unlocked
 cmp qword ptr [rsp],0
 jne .Lrecord_existing
 cmp r13,128
 jne .Lrecord_bad
 movabs rax,0x3142524c50414948
 cmp [r12],rax
 jne .Lrecord_bad
 mov ecx,112
.Lrecord_bind_reserved:
 cmp qword ptr [r12+rcx],0
 jne .Lrecord_bad
 add ecx,8
 cmp ecx,128
 jb .Lrecord_bind_reserved
 cmp qword ptr [r12+8],0
 je .Lrecord_bad
 cmp qword ptr [r12+16],0
 je .Lrecord_bad
 cmp qword ptr [r12+24],256
 jne .Lrecord_bad
 cmp qword ptr [r12+32],0
 je .Lrecord_bad
 cmp qword ptr [r12+40],0
 je .Lrecord_bad
 cmp qword ptr [r12+48],536870912
 jne .Lrecord_bad
 cmp qword ptr [r12+56],0
 jne .Lrecord_bad
 mov rax,[r12+40]
 add rax,306184192
 jc .Lrecord_bad
 cmp rax,rbx
 jne .Lrecord_bad
 mov ecx,64
.Lrecord_bind_caps:
 cmp qword ptr [r12+rcx],0
 je .Lrecord_bad
 add ecx,8
 cmp ecx,112
 jb .Lrecord_bind_caps
 xor ecx,ecx
.Lrecord_blank:
 cmp ecx,120
 je .Lrecord_blank_next
 cmp qword ptr [rbx+rcx],0
 jne .Lrecord_bad
.Lrecord_blank_next:
 add ecx,8
 cmp ecx,65536
 jb .Lrecord_blank
 mov eax,39
 syscall
 test rax,rax
 jle .Lrecord_bad
 mov [rbx+16],rax
 movabs rax,0x3157524c50414948
 mov [rbx],rax
 mov [rbx+8],rbx
 mov [rbx+24],rbp
 lea rax,[rip+.Lrecord_entry]
 mov [rbx+32],rax
 mov rax,[r12+8]
 mov [rbx+40],rax
 mov rax,[r12+16]
 mov [rbx+48],rax
 mov qword ptr [rbx+56],256
 mov rax,[r12+32]
 mov [rbx+64],rax
 mov rax,[r12+40]
 mov [rbx+128],rax
 mov rax,[r12+48]
 mov [rbx+136],rax
 mov rax,[r12+40]
 sub rax,2097152
 mov [rbx+144],rax
 jmp .Lrecord_start
.Lrecord_existing:
 movabs rax,0x3157524c50414948
 cmp [rbx],rax
 jne .Lrecord_bad
 cmp [rbx+8],rbx
 jne .Lrecord_bad
 cmp [rbx+24],rbp
 jne .Lrecord_bad
 lea rax,[rip+.Lrecord_entry]
 cmp [rbx+32],rax
 jne .Lrecord_bad
 cmp qword ptr [rbx+40],0
 je .Lrecord_bad
 cmp qword ptr [rbx+48],0
 je .Lrecord_bad
 cmp qword ptr [rbx+56],256
 jne .Lrecord_bad
 cmp qword ptr [rbx+64],0
 je .Lrecord_bad
 mov eax,39
 syscall
 cmp [rbx+16],rax
 jne .Lrecord_bad
.Lrecord_start:
 mov rax,[rsp]
 mov [rbx+112],rax
 mov [rbx+312],rbx
 mov [rbx+320],r12
 mov [rbx+328],r13
 mov [rbx+336],r14
 mov [rbx+344],r15
 mov qword ptr [rbx+256],0
 mov qword ptr [rbx+264],0
.Lrecord_loop:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 call hia_program_llvm_public_record_policy_hole
 test eax,eax
 jz .Lrecord_return
 cmp eax,10
 je .Lrecord_loop
 cmp eax,1
 je .Lrecord_syscall
 cmp eax,2
 jne .Lrecord_bad
 mov rax,[rbx+160]
 test rax,rax
 jz .Lrecord_copy
 cmp rax,1
 jne .Lrecord_bad
 cmp qword ptr [rbx+192],16384
 jne .Lrecord_bad
 lea rax,[rbx+4096]
 cmp [rbx+184],rax
 jne .Lrecord_bad
 cmp qword ptr [rbx+200],0
 jne .Lrecord_bad
 cmp qword ptr [rbx+208],0
 jne .Lrecord_bad
 mov rax,[rbx+168]
 mov rdx,[rbx+176]
 call .Lrecord_read_range
 jc .Lrecord_bad
 mov rdi,[rbx+168]
 mov rsi,[rbx+176]
 lea rdx,[rbx+4096]
 mov ecx,16384
 mov r8,[rbx+48]
 mov r9,[rbx+56]
 call qword ptr [rbx+40]
 mov eax,eax
 mov [rbx+264],rax
 jmp .Lrecord_loop
.Lrecord_copy:
 mov rax,[rbx+176]
 cmp rax,[rbx+192]
 ja .Lrecord_bad
 mov rax,[rbx+168]
 mov rdx,[rbx+176]
 call .Lrecord_read_range
 jc .Lrecord_bad
 mov rax,[rbx+184]
 mov rdx,[rbx+176]
 call .Lrecord_write_range
 jc .Lrecord_bad
 mov rsi,[rbx+168]
 mov rdi,[rbx+184]
 mov rcx,[rbx+176]
 cmp rdi,rsi
 je .Lrecord_copy_done
 mov rax,rsi
 add rax,rcx
 cmp rdi,rax
 jae .Lrecord_copy_ok
 mov rax,rdi
 add rax,rcx
 cmp rsi,rax
 jb .Lrecord_bad
.Lrecord_copy_ok:
 cld
 rep movsb
.Lrecord_copy_done:
 mov qword ptr [rbx+264],0
 jmp .Lrecord_loop
.Lrecord_syscall:
 cmp qword ptr [r14+56],0
 jne .Lrecord_bad
 mov rdi,[r14+8]
 mov rsi,[r14+16]
 mov rdx,[r14+24]
 mov r10,[r14+32]
 mov r8,[r14+40]
 mov r9,[r14+48]
 mov rax,[r14]
 syscall
 mov [rbx+264],rax
 jmp .Lrecord_loop
.Lrecord_bad:
 mov eax,0xfffffffd
.Lrecord_return:
 mov [rsp],eax
 xor eax,eax
 xchg dword ptr [rbx+120],eax
 mov eax,[rsp]
 jmp .Lrecord_epilogue
.Lrecord_bad_unlocked:
 mov eax,0xfffffffd
 jmp .Lrecord_epilogue
.Lrecord_busy_unlocked:
 mov eax,0xfffffffc
.Lrecord_epilogue:
 add rsp,88
 pop r15
 pop r14
 pop r13
 pop r12
 pop rbp
 pop rbx
 ret
.Lrecord_read_range:
 mov r10,rax
 add r10,rdx
 jc .Lrecord_range_bad
 cmp rax,r12
 jb .Lrecord_work_range
 mov r11,r12
 add r11,r13
 cmp r10,r11
 jbe .Lrecord_range_ok
.Lrecord_work_range:
 cmp rax,rbx
 jb .Lrecord_map_range
 mov r11,rbx
 add r11,rbp
 cmp r10,r11
 jbe .Lrecord_range_ok
.Lrecord_map_range:
 mov r11,[rbx+352]
 test r11,r11
 jz .Lrecord_range_bad
 cmp rax,r11
 jb .Lrecord_range_bad
 add r11,[rbx+360]
 jc .Lrecord_range_bad
 cmp r10,r11
 jbe .Lrecord_range_ok
.Lrecord_range_bad:
 stc
 ret
.Lrecord_range_ok:
 clc
 ret
.Lrecord_write_range:
 mov r10,rax
 add r10,rdx
 jc .Lrecord_range_bad
 jmp .Lrecord_work_range
.size hia_program_llvm_public_record,.-hia_program_llvm_public_record

.section .note.GNU-stack,"",@progbits
