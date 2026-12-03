.intel_syntax noprefix
.text
.globl hia_program_llvm_public_record_fresh
.type hia_program_llvm_public_record_fresh,@function
hia_program_llvm_public_record_fresh:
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
 mov qword ptr [rsp+8],0
 cmp r13,128
 jne .Lrecord_new_bind
 movabs rax,0x3142524c50414948
 cmp [r12],rax
 jne .Lrecord_bad
 mov ecx,112
 jmp .Lrecord_bind_reserved
.Lrecord_new_bind:
 cmp r13,192
 jne .Lrecord_bad
 movabs rax,0x3242524c50414948
 cmp [r12],rax
 jne .Lrecord_bad
 mov qword ptr [rsp+8],2
 jmp .Lrecord_bind_common_fields
.Lrecord_old_bind_continuation:
 mov ecx,112
.Lrecord_bind_reserved:
 cmp qword ptr [r12+rcx],0
 jne .Lrecord_bad
 add ecx,8
 cmp ecx,128
 jb .Lrecord_bind_reserved
.Lrecord_bind_common_fields:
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
 cmp qword ptr [rsp+8],2
 je .Lrecord_fresh_bind_fields
 cmp qword ptr [r12+56],0
 jne .Lrecord_bad
 jmp .Lrecord_parent_fields
.Lrecord_fresh_bind_fields:
 mov r10,[r12+56]
 test r10,r10
 jz .Lrecord_bad
 mov rax,r10
 add rax,2048
 jc .Lrecord_bad
 lea rax,[r10+512]
 cmp rax,[r12+16]
 jne .Lrecord_bad
 movabs rax,0x31574f4c47414948
 cmp [r10],rax
 jne .Lrecord_bad
 cmp [r10+16],r10
 jne .Lrecord_bad
 mov rax,[r10+24]
 cmp rax,[r12+80]
 jne .Lrecord_bad
 mov rax,[r10+40]
 cmp rax,[r12+8]
 jne .Lrecord_bad
 mov rax,[r10+48]
 cmp rax,[r12+16]
 jne .Lrecord_bad
 mov rax,[r10+664]
 cmp rax,[r12+32]
 jne .Lrecord_bad
 cmp qword ptr [r10+56],256
 jne .Lrecord_bad
 cmp qword ptr [r10+80],1
 jne .Lrecord_bad
 cmp qword ptr [r12+64],0
 je .Lrecord_bad
 cmp qword ptr [r12+72],0
 je .Lrecord_bad
 cmp qword ptr [r12+88],2
 ja .Lrecord_bad
 mov ecx,96
.Lrecord_fresh_bind_caps:
 cmp qword ptr [r12+rcx],0
 je .Lrecord_bad
 add ecx,8
 cmp ecx,168
 jb .Lrecord_fresh_bind_caps
 mov ecx,168
 cmp qword ptr [r12+88],1
 je .Lrecord_fresh_ir
.Lrecord_fresh_no_ir:
 cmp qword ptr [r12+rcx],0
 jne .Lrecord_bad
 add ecx,8
 cmp ecx,192
 jb .Lrecord_fresh_no_ir
 jmp .Lrecord_parent_fields
.Lrecord_fresh_ir:
 cmp qword ptr [r12+rcx],0
 je .Lrecord_bad
 add ecx,8
 cmp ecx,192
 jb .Lrecord_fresh_ir
.Lrecord_parent_fields:
 mov rax,[r12+40]
 add rax,306184192
 jc .Lrecord_bad
 cmp rax,rbx
 jne .Lrecord_bad
 cmp qword ptr [rsp+8],2
 je .Lrecord_bind_caps_done
 mov ecx,64
.Lrecord_bind_caps:
 cmp qword ptr [r12+rcx],0
 je .Lrecord_bad
 add ecx,8
 cmp ecx,112
 jb .Lrecord_bind_caps
.Lrecord_bind_caps_done:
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
 cmp qword ptr [rsp+8],2
 jne .Lrecord_start
 mov qword ptr [rbx+34816],2
 mov rax,[r12+56]
 mov [rbx+34824],rax
 mov rax,[r12+64]
 mov [rbx+34832],rax
 mov rax,[r12+72]
 mov [rbx+34840],rax
 mov rax,[r12+80]
 mov [rbx+34848],rax
 mov rax,[r12+88]
 mov [rbx+34856],rax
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
 call hia_program_llvm_public_record_fresh_policy_hole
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
 cmp rax,2
 je .Lrecord_front
 cmp rax,3
 je .Lrecord_verify
 cmp rax,4
 je .Lrecord_payload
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
.Lrecord_front:
 cmp qword ptr [rbx+34816],2
 jne .Lrecord_bad
 cmp qword ptr [rbx+192],1048576
 jne .Lrecord_bad
 lea rax,[rbx+65536]
 cmp [rbx+184],rax
 jne .Lrecord_bad
 call .Lrecord_private_request
 jc .Lrecord_bad
 mov rdi,[rbx+168]
 mov rsi,[rbx+176]
 lea rdx,[rbx+65536]
 mov ecx,1048576
 mov r8,[rbx+34824]
 mov r9d,2048
 call qword ptr [rbx+34832]
 jmp .Lrecord_child_done
.Lrecord_verify:
 cmp qword ptr [rbx+34816],2
 jne .Lrecord_bad
 cmp qword ptr [rbx+192],524288
 jne .Lrecord_bad
 lea rax,[rbx+1114112]
 cmp [rbx+184],rax
 jne .Lrecord_bad
 call .Lrecord_private_request
 jc .Lrecord_bad
 mov rdi,[rbx+168]
 mov rsi,[rbx+176]
 lea rdx,[rbx+1114112]
 mov ecx,524288
 lea r8,[rbx+81920]
 mov r9d,8192
 call qword ptr [rbx+34840]
 jmp .Lrecord_child_done
.Lrecord_payload:
 cmp qword ptr [rbx+34816],2
 jne .Lrecord_bad
 cmp qword ptr [rbx+35056],0
 je .Lrecord_bad
 cmp qword ptr [rbx+35064],0
 je .Lrecord_bad
 cmp qword ptr [rbx+192],512
 jne .Lrecord_bad
 lea rax,[rbx+4096]
 cmp [rbx+184],rax
 jne .Lrecord_bad
 call .Lrecord_private_request
 jc .Lrecord_bad
 mov rdi,[rbx+168]
 mov rsi,[rbx+176]
 lea rdx,[rbx+4096]
 mov ecx,512
 mov r8,[rbx+35064]
 mov r9d,256
 call qword ptr [rbx+35056]
.Lrecord_child_done:
 mov eax,eax
 mov [rbx+264],rax
 jmp .Lrecord_loop
.Lrecord_private_request:
 cmp qword ptr [rbx+176],128
 jne .Lrecord_range_bad
 cmp qword ptr [rbx+200],0
 jne .Lrecord_range_bad
 cmp qword ptr [rbx+208],0
 jne .Lrecord_range_bad
 mov rax,[rbx+168]
 mov edx,128
 jmp .Lrecord_read_range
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
 jz .Lrecord_payload_range
 cmp rax,r11
 jb .Lrecord_payload_range
 add r11,[rbx+360]
 jc .Lrecord_range_bad
 cmp r10,r11
 jbe .Lrecord_range_ok
 jmp .Lrecord_payload_range
.Lrecord_payload_range:
 cmp qword ptr [rbx+34904],0
 je .Lrecord_range_bad
 mov r11,[rbx+34936]
 test r11,r11
 jz .Lrecord_range_bad
 cmp rax,r11
 jb .Lrecord_range_bad
 add r11,[rbx+34928]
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
 cmp rax,rbx
 jb .Lrecord_write_parent
 mov r11,rbx
 add r11,rbp
 cmp r10,r11
 jbe .Lrecord_range_ok
.Lrecord_write_parent:
 cmp qword ptr [rbx+34816],2
 jne .Lrecord_write_map
 cmp qword ptr [rbx+35032],1
 jne .Lrecord_write_map
 cmp qword ptr [rbx+34904],0
 je .Lrecord_write_map
 cmp qword ptr [rbx+34888],1
 jne .Lrecord_write_map
 cmp qword ptr [rbx+256],814
 jne .Lrecord_write_original
 mov r11,[rbx+128]
 add r11,4194304
 jc .Lrecord_range_bad
 cmp rax,r11
 jne .Lrecord_range_bad
 cmp rdx,[rbx+34952]
 jne .Lrecord_range_bad
 cmp rdx,8388608
 ja .Lrecord_range_bad
 jmp .Lrecord_range_ok
.Lrecord_write_original:
 cmp qword ptr [rbx+256],815
 jne .Lrecord_write_map
 mov r11,[rbx+128]
 add r11,20971520
 jc .Lrecord_range_bad
 cmp rax,r11
 jne .Lrecord_range_bad
 cmp rdx,[rbx+34968]
 jne .Lrecord_range_bad
 cmp rdx,8388608
 ja .Lrecord_range_bad
 jmp .Lrecord_range_ok
.Lrecord_write_map:
 mov r11,[rbx+352]
 test r11,r11
 jz .Lrecord_range_bad
 cmp rax,r11
 jb .Lrecord_range_bad
 add r11,[rbx+360]
 jc .Lrecord_range_bad
 cmp r10,r11
 jbe .Lrecord_range_ok
 jmp .Lrecord_range_bad
.size hia_program_llvm_public_record_fresh,.-hia_program_llvm_public_record_fresh

.section .note.GNU-stack,"",@progbits
