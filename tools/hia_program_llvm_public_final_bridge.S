/* Mechanical native bindings, fixed HIA calls, views, atomics and syscalls.
 * HIAMVCB1 is generated only by the fixed parent native prefix. Ordinary BC1
 * requests carry actual Value capabilities and never native function pointers.
 */
.intel_syntax noprefix
.text
.include "tools/hia_program_llvm_public_root_binding.S"
.global hia_clang_value_compile
.global hia_program_llvm_public
.global hia_clang_value_bind
.global hia_clang_value_exception
.global hia_clang_value_bridge_end
.type hia_clang_value_compile,@function
hia_program_llvm_public:
hia_clang_value_compile:
.Av_compile:
 xor r11d,r11d
 mov r10d,1
 jmp .Av_entry
hia_clang_value_bind:
.Av_bind_entry:
 xor r11d,r11d
 xor r10d,r10d
 jmp .Av_entry
hia_program_llvm_public_bind_private:
 xor r11d,r11d
 mov r10d,7
 jmp .Av_entry
hia_clang_value_exception:
 xor r11d,r11d
 mov r10d,3
 jmp .Av_entry
.Pu_build_private_main:
 mov r11d,1
 mov r10d,1
 jmp .Av_entry
.Pu_build_private_bind:
 mov r11d,1
 mov r10d,7
.Av_entry:
 push rbp
 push rbx
 push r12
 push r13
 push r14
 push r15
 sub rsp,120
 mov [rsp+104],r11
 mov [rsp+88],r10
 mov QWORD PTR [rsp+96],0
 mov r12,rdi
 mov r13,rsi
 mov r14,rdx
 mov r15,rcx
 mov rbx,r8
 mov rbp,r9
 test r12,r12
 jz .Av_bad
 test r14,r14
 jz .Av_bad
 test rbx,rbx
 jz .Av_bad
 test rbx,7
 jnz .Av_bad
 cmp r15,128
 jb .Av_bad
 cmp rbp,538968064
 jne .Av_bad
 mov rax,r12
 add rax,r13
 jc .Av_bad
 mov [rsp+80],rax
 mov rax,r14
 add rax,r15
 jc .Av_bad
 mov [rsp+64],rax
 mov rax,rbx
 add rax,rbp
 jc .Av_bad
 mov [rsp+72],rax
 cmp r12,[rsp+64]
 jae .Av_so
 cmp r14,[rsp+80]
 jb .Av_bad
.Av_so:
 cmp r12,[rsp+72]
 jae .Av_sw
 cmp rbx,[rsp+80]
 jb .Av_bad
.Av_sw:
 cmp r14,[rsp+72]
 jae .Av_ow
 cmp rbx,[rsp+64]
 jb .Av_bad
.Av_ow:
 cmp QWORD PTR [rsp+104],1
 je .Pf_internal
 cmp QWORD PTR [rsp+88],7
 je .Pf_profile_ready
 cmp QWORD PTR [rsp+88],1
 jne .Av_bad
 cmp r13,256
 jne .Av_bad
 mov rax,3554835812304636232
 cmp [r12],rax
 je .Pf_profile_ready
 mov rax,3553991387374504264
 cmp [r12],rax
 jne .Av_bad
 cmp QWORD PTR [r12+8],1
 jne .Av_bad
 mov ecx,16
.Pf_retire_reserved:
 cmp QWORD PTR [r12+rcx],0
 jne .Av_bad
 add ecx,8
 cmp ecx,256
 jb .Pf_retire_reserved
 mov QWORD PTR [rsp+88],2
 jmp .Av_lock
.Pf_internal:
 cmp QWORD PTR [rbx+522191240],1
 jne .Av_bad
 cmp DWORD PTR [rbx+522191232],1
 jne .Av_bad
.Pf_profile_ready:
 cmp QWORD PTR [rsp+88],0
 je .Av_bind_validate
 cmp QWORD PTR [rsp+88],7
 je .Pu_bind_validate
 cmp QWORD PTR [rsp+88],3
 je .Av_exception_validate
 cmp r13,256
 jb .Av_bad
 mov rax,0x3155505643414948
 cmp [r12],rax
 je .Pu_validate
 mov rax,0x314342564d414948
 cmp [r12],rax
 je .Av_compile_profile
 mov rax,0x3143505643414948
 cmp [r12],rax
 je .Av_compile_profile
 mov rax,0x314c505643414948
 cmp [r12],rax
 jne .Av_bad
.Av_compile_profile:
 cmp QWORD PTR [r12+8],1
 ja .Av_bad
 cmp r15,512
 jb .Av_bad
 cmp QWORD PTR [r12+8],0
 jne .Av_retire_validate
 cmp r15,1049088
 jb .Av_bad
 mov rax,0x3143505643414948
 cmp [r12],rax
 je .Av_public_profile
 mov rax,0x314c505643414948
 cmp [r12],rax
 jne .Av_runtime_profile
.Av_public_profile:
 cmp QWORD PTR [r12+16],2
 ja .Av_bad
 cmp QWORD PTR [r12+24],1
 ja .Av_bad
 cmp QWORD PTR [r12+32],1
 ja .Av_bad
 jmp .Av_profile_valid
.Av_runtime_profile:
 cmp QWORD PTR [r12+16],0
 jne .Av_bad
.Av_profile_valid:
 cmp QWORD PTR [r12+64],0
 je .Av_bad
 cmp QWORD PTR [r12+88],0
 jne .Av_bad
 mov rax,[r12+40]
 test rax,rax
 jz .Av_bad
 cmp rax,8388608
 ja .Av_bad
 mov rcx,r13
 sub rcx,256
 cmp rax,rcx
 ja .Av_bad
 sub rcx,rax
 mov rax,[r12+48]
 cmp rax,5136
 ja .Av_bad
 cmp rax,rcx
 ja .Av_bad
 sub rcx,rax
 cmp rcx,0
 je .Av_bad
 cmp [r12+56],rcx
 jne .Av_bad
 mov ecx,96
 mov rax,0x314c505643414948
 cmp [r12],rax
 jne .Av_compile_reserved
 cmp QWORD PTR [r12+96],0
 je .Av_bad
 cmp QWORD PTR [r12+104],0
 je .Av_bad
 cmp QWORD PTR [r12+112],0
 je .Av_bad
 mov ecx,120
.Av_compile_reserved:
 cmp QWORD PTR [r12+rcx],0
 jne .Av_bad
 add ecx,8
 cmp ecx,256
 jb .Av_compile_reserved
 jmp .Av_lock
.Av_retire_validate:
 cmp r13,256
 jne .Av_bad
 mov QWORD PTR [rsp+88],2
 mov ecx,16
.Av_retire_words:
 cmp QWORD PTR [r12+rcx],0
 jne .Av_bad
 add ecx,8
 cmp ecx,256
 jb .Av_retire_words
 jmp .Av_lock
.Av_exception_validate:
 cmp r13,128
 jne .Av_bad
 mov rax,0x314543564d414948
 cmp [r12],rax
 jne .Av_bad
 cmp QWORD PTR [r12+8],1
 ja .Av_bad
 mov rax,[r12+8]
 add [rsp+88],rax
 mov ecx,16
.Av_exception_reserved:
 cmp QWORD PTR [r12+rcx],0
 jne .Av_bad
 add ecx,8
 cmp ecx,128
 jb .Av_exception_reserved
 jmp .Av_lock
.Pu_validate:
 cmp r13,256
 jne .Av_bad
 cmp QWORD PTR [r12+8],1
 ja .Av_bad
 cmp r15,1049088
 jb .Av_bad
 jmp .Av_lock
.Pu_bind_validate:
 cmp r13,128
 jne .Av_bad
 mov rax,0x334243564d414948
 cmp [r12],rax
 jne .Av_bad
 cmp QWORD PTR [r12+40],2147483647
 ja .Av_bad
 cmp QWORD PTR [r12+48],0
 je .Av_bad
 cmp QWORD PTR [r12+56],0
 je .Av_bad
 cmp QWORD PTR [r12+64],0
 je .Av_bad
 cmp QWORD PTR [r12+72],0
 je .Av_bad
 mov ecx,80
.Pu_bind_reserved:
 cmp QWORD PTR [r12+rcx],0
 jne .Av_bad
 add ecx,8
 cmp ecx,128
 jb .Pu_bind_reserved
 mov QWORD PTR [rsp+88],0
 jmp .Av_bind_fields
.Av_bind_validate:
 cmp r13,128
 jne .Av_bad
 mov rax,0x314243564d414948
 cmp [r12],rax
 je .Av_bind_fields
 mov rax,0x324243564d414948
 cmp [r12],rax
 jne .Av_bad
 cmp QWORD PTR [r12+40],2147483647
 ja .Av_bad
.Av_bind_fields:
 cmp QWORD PTR [r12+8],0
 je .Av_bad
 cmp QWORD PTR [r12+16],0
 je .Av_bad
 cmp QWORD PTR [r12+24],256
 jne .Av_bad
 cmp QWORD PTR [r12+32],0
 je .Av_bad
 mov rax,[r12+16]
 add rax,256
 jc .Av_bad
 mov ecx,80
 mov rax,0x334243564d414948
 cmp [r12],rax
 je .Av_bind_reserved
 mov ecx,40
 mov rax,0x324243564d414948
 cmp [r12],rax
 jne .Av_bind_reserved
 mov ecx,48
.Av_bind_reserved:
 cmp QWORD PTR [r12+rcx],0
 jne .Av_bad
 add ecx,8
 cmp ecx,128
 jb .Av_bind_reserved
.Av_lock:
 xor eax,eax
 mov edx,1
 lock cmpxchg [rbx+120],rdx
 jne .Av_busy
 mov QWORD PTR [rsp+96],1
 cmp QWORD PTR [rbx+522191240],0
 je .Pf_after_guard
 cmp QWORD PTR [rsp+104],1
 jne .Av_busy
.Pf_after_guard:
 cmp QWORD PTR [rsp+88],0
 jne .Av_existing
 cmp QWORD PTR [rbx],0
 jne .Av_bad
 mov ecx,8
.Av_blank:
 cmp ecx,120
 je .Av_blank_next
 cmp QWORD PTR [rbx+rcx],0
 jne .Av_bad
.Av_blank_next:
 add ecx,8
 cmp ecx,4096
 jb .Av_blank
 mov eax,39
 syscall
 test rax,rax
 jle .Av_bad
 mov [rbx+16],rax
 mov rax,0x3157425643414948
 mov [rbx],rax
 mov [rbx+8],rbx
 mov [rbx+24],rbp
 lea rax,[rip+.Av_compile]
 mov [rbx+32],rax
 mov rax,[r12+8]
 mov [rbx+40],rax
 mov rax,[r12+16]
 mov [rbx+48],rax
 mov rax,[r12+24]
 mov [rbx+56],rax
 mov rax,[r12+32]
 mov [rbx+64],rax
 jmp .Av_views
.Av_existing:
 mov rax,0x3157425643414948
 cmp [rbx],rax
 jne .Av_bad
 cmp [rbx+8],rbx
 jne .Av_bad
 cmp [rbx+24],rbp
 jne .Av_bad
 lea rax,[rip+.Av_compile]
 cmp [rbx+32],rax
 jne .Av_bad
 mov eax,39
 syscall
 cmp rax,[rbx+16]
 jne .Av_bad
.Av_views:
 mov rax,[rsp+88]
 mov [rbx+128],rax
 mov [rbx+144],rbx
 mov [rbx+152],r12
 mov [rbx+160],r13
 mov [rbx+168],r14
 mov [rbx+176],r15
 mov QWORD PTR [rbx+256],0
.Av_owner:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 .byte 0xe8
.global clang_value_owner_hole
clang_value_owner_hole:.long 0
.Av_dispatch:
 test eax,eax
 jz .Av_return
 cmp eax,10
 je .Av_owner
 cmp eax,1
 je .Av_syscall
 cmp eax,2
 je .Av_child
 cmp eax,100
 je .Av_coercion
 cmp eax,101
 je .Av_transport
 cmp eax,102
 je .Av_cleanup
 cmp eax,103
 je .Av_exceptions
 cmp eax,104
 je .Av_path_policy
 cmp eax,105
 je .Av_error_surface
 cmp eax,106
 je .Av_error_builder
 cmp eax,107
 je .Av_error_capture
 cmp eax,108
 je .Av_error_secondary
 cmp eax,109
 je .Av_early_policy
 cmp eax,110
 je .Av_error_inventory
 cmp eax,111
 je .Av_error_fileflow
 cmp eax,112
 je .Av_error_cleanup
 cmp eax,113
 je .Av_log_binding
 cmp eax,114
 je .Pu_output_policy
 jmp .Av_return
.Pu_output_policy:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 .byte 0xe8
.global program_llvm_public_output_hole
program_llvm_public_output_hole:.long 0
 jmp .Av_dispatch
.Av_coercion:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 .byte 0xe8
.global clang_value_coercion_hole
clang_value_coercion_hole:.long 0
 jmp .Av_dispatch
.Av_transport:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 .byte 0xe8
.global clang_value_transport_hole
clang_value_transport_hole:.long 0
 jmp .Av_dispatch
.Av_cleanup:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 .byte 0xe8
.global clang_value_cleanup_hole
clang_value_cleanup_hole:.long 0
 jmp .Av_dispatch
.Av_exceptions:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 .byte 0xe8
.global clang_value_exceptions_hole
clang_value_exceptions_hole:.long 0
 jmp .Av_dispatch
.Av_path_policy:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 .byte 0xe8
.global clang_value_path_hole
clang_value_path_hole:.long 0
 jmp .Av_dispatch
.Av_error_surface:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 .byte 0xe8
.global clang_value_error_surface_hole
clang_value_error_surface_hole:.long 0
 jmp .Av_dispatch
.Av_error_builder:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 .byte 0xe8
.global clang_value_error_builder_hole
clang_value_error_builder_hole:.long 0
 jmp .Av_dispatch
.Av_error_capture:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 .byte 0xe8
.global clang_value_error_capture_hole
clang_value_error_capture_hole:.long 0
 jmp .Av_dispatch
.Av_error_secondary:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 .byte 0xe8
.global clang_value_error_secondary_hole
clang_value_error_secondary_hole:.long 0
 jmp .Av_dispatch
.Av_log_binding:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 .byte 0xe8
.global clang_value_log_binding_hole
clang_value_log_binding_hole:.long 0
 jmp .Av_dispatch
.Av_error_cleanup:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 .byte 0xe8
.global clang_value_error_cleanup_hole
clang_value_error_cleanup_hole:.long 0
 jmp .Av_dispatch
.Av_error_fileflow:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 .byte 0xe8
.global clang_value_error_fileflow_hole
clang_value_error_fileflow_hole:.long 0
 jmp .Av_dispatch
.Av_error_inventory:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 .byte 0xe8
.global clang_value_error_inventory_hole
clang_value_error_inventory_hole:.long 0
 jmp .Av_dispatch
.Av_child:
 mov eax,[rbx+320]
 test eax,eax
 jz .Av_copy
 mov rdi,[rbx+328]
 mov rsi,[rbx+336]
 mov rdx,[rbx+344]
 mov rcx,[rbx+352]
 mov r8,[rbx+360]
 mov r9,[rbx+368]
 cmp eax,1
 je .Av_value
 cmp eax,2
 je .Av_clang
 cmp eax,3
 je .Av_codec
 cmp eax,4
 je .Av_buffers
 cmp eax,5
 je .Av_which
 cmp eax,6
 je .Av_origin
 cmp eax,7
 je .Av_windows
 cmp eax,8
 je .Av_strerror
 cmp eax,9
 je .Av_string_repr
 cmp eax,10
 je .Av_utf8_error
 cmp eax,11
 je .Av_inventory_text
 cmp eax,23
 je .Av_log_bind
 cmp eax,24
 je .Av_log_call
 cmp eax,25
 je .Av_reap_text
 cmp eax,26
 je .Pu_record_bind
 cmp eax,27
 je .Pu_record_call
 cmp eax,28
 je .Pu_absolute
 cmp eax,29
 je .Pu_guard
 cmp eax,30
 je .Pu_engine_loader
 jmp .Av_bad
.Pu_engine_loader:
 .byte 0xe8
.global public_engine_binding_hole
public_engine_binding_hole:.long 0
 mov [rsp+112],eax
 lea rsi,[rbx+338690048]
 lea rdi,[rbx+8192]
 mov ecx,256
 cld
 rep movsb
 mov eax,[rsp+112]
 jmp .Av_child_return
.Pu_record_bind:
 lea r8,[rbx+308281344]
 mov r9,4194304
 .byte 0xe8
.global program_llvm_public_record_bind_hole
program_llvm_public_record_bind_hole:.long 0
 jmp .Av_child_return
.Pu_record_call:
 lea r8,[rbx+308281344]
 mov r9,4194304
 .byte 0xe8
.global program_llvm_public_record_hole
program_llvm_public_record_hole:.long 0
 jmp .Av_child_return
.Pu_absolute:
 lea r8,[rbx+311427072]
 mov r9,200704
 .byte 0xe8
.global program_llvm_public_absolute_hole
program_llvm_public_absolute_hole:.long 0
 jmp .Av_child_return
.Pu_guard:
 cmp rsi,32
 jne .Av_bad
 cmp rcx,128
 jne .Av_bad
 mov rax,0x3151475550414948
 cmp [rdi],rax
 jne .Av_bad
 cmp QWORD PTR [rdi+8],1
 ja .Av_bad
 cmp QWORD PTR [rdi+16],0
 jne .Av_bad
 cmp QWORD PTR [rdi+24],0
 jne .Av_bad
 mov [rsp+48],rdx
 mov rax,[rdi+8]
 mov [rsp+56],rax
 mov rdi,rdx
 mov ecx,128
 xor eax,eax
 cld
 rep stosb
 mov r10,[rbx+310378504]
 test r10,r10
 jz .Av_bad
 mov rax,0x31574f4c47414948
 cmp [r10],rax
 jne .Av_bad
 cmp [r10+16],r10
 jne .Av_bad
 mov rax,[rbx+310378528]
 cmp [r10+24],rax
 jne .Av_bad
 mov eax,39
 syscall
 mov r10,[rbx+310378504]
 cmp rax,[r10+8]
 jne .Av_bad
 xor eax,eax
 mov edx,1
 lock cmpxchg DWORD PTR [r10+64],edx
 jne .Pu_guard_busy
 cmp QWORD PTR [rsp+56],0
 jne .Pu_guard_release
 cmp QWORD PTR [r10+80],1
 jne .Pu_guard_refused
 cmp QWORD PTR [r10+1088],0
 je .Pu_guard_refused
 cmp QWORD PTR [r10+1296],1
 jne .Pu_guard_refused
 cmp QWORD PTR [r10+1096],8388608
 jne .Pu_guard_refused
 cmp QWORD PTR [r10+112],1
 jne .Pu_guard_refused
 mov rax,0x3158435047414948
 cmp [r10+1280],rax
 jne .Pu_guard_refused
 mov rax,[r10+8]
 cmp [r10+1288],rax
 jne .Pu_guard_refused
 cmp [r10+1320],r10
 jne .Pu_guard_refused
 lea rax,[r10+1280]
 cmp [r10+1328],rax
 jne .Pu_guard_refused
 mov rax,[rbx+40]
 cmp [r10+40],rax
 jne .Pu_guard_refused
 cmp [r10+1360],rax
 jne .Pu_guard_refused
 lea rax,[r10+512]
 cmp [r10+48],rax
 jne .Pu_guard_refused
 cmp [r10+1368],rax
 jne .Pu_guard_refused
 cmp QWORD PTR [r10+1376],256
 jne .Pu_guard_refused
 mov rax,[rbx+64]
 cmp [r10+664],rax
 jne .Pu_guard_refused
 cmp [r10+1408],rax
 jne .Pu_guard_refused
 cmp QWORD PTR [rbx+310394872],0
 jne .Pu_guard_refused
 mov rax,[r10+72]
 test rax,rax
 jz .Pu_guard_refused
 cmp rax,-1
 je .Pu_guard_refused
 inc rax
 mov [r10+72],rax
 mov QWORD PTR [rbx+310394872],1
 jmp .Pu_guard_committed
.Pu_guard_release:
 cmp QWORD PTR [rbx+310394872],1
 jne .Pu_guard_refused
 cmp QWORD PTR [rbx+136],5
 jne .Pu_guard_refused
 cmp QWORD PTR [rbx+310378560],4
 jne .Pu_guard_refused
 cmp QWORD PTR [r10+72],0
 je .Pu_guard_refused
 dec QWORD PTR [r10+72]
 mov QWORD PTR [rbx+310394872],0
.Pu_guard_committed:
 mov rdx,[rsp+48]
 mov QWORD PTR [rdx+96],1
 jmp .Pu_guard_unlock
.Pu_guard_refused:
 mov rdx,[rsp+48]
 mov QWORD PTR [rdx+8],6
 mov QWORD PTR [rdx+80],1
.Pu_guard_unlock:
 mov QWORD PTR [r10+64],0
 lea rdi,[r10+64]
 mov esi,129
 mov edx,2147483647
 xor r10d,r10d
 xor r8d,r8d
 xor r9d,r9d
 mov eax,202
 syscall
 test rax,rax
 jns .Pu_guard_receipt
 neg rax
 mov rdx,[rsp+48]
 mov QWORD PTR [rdx+8],12
 mov QWORD PTR [rdx+104],12
 mov [rdx+112],rax
 jmp .Pu_guard_receipt
.Pu_guard_busy:
 mov rdx,[rsp+48]
 mov QWORD PTR [rdx+8],6
 mov QWORD PTR [rdx+80],1
.Pu_guard_receipt:
 mov rdx,[rsp+48]
 mov rax,0x3152475550414948
 mov [rdx],rax
 mov QWORD PTR [rdx+88],1
 xor eax,eax
 jmp .Av_child_return
.Av_reap_text:
 .byte 0xe8
.global clang_value_reap_text_hole
clang_value_reap_text_hole:.long 0
 jmp .Av_child_return
.Av_log_bind:
 lea r8,[rbx+306184192]
 mov r9,65536
 .byte 0xe8
.global clang_value_log_bind_hole
clang_value_log_bind_hole:.long 0
 jmp .Av_child_return
.Av_log_call:
 lea r8,[rbx+306184192]
 mov r9,65536
 .byte 0xe8
.global clang_value_log_call_hole
clang_value_log_call_hole:.long 0
 jmp .Av_child_return
.Av_value:
 mov r8,[rbx+48]
 mov r9,[rbx+56]
 call QWORD PTR [rbx+40]
 jmp .Av_child_return
.Av_clang:
 jmp .Av_bad
.Av_origin:
 call .Av_origin_producer
 jmp .Av_child_return
.Av_codec:
 .byte 0xe8
.global clang_value_codec_hole
clang_value_codec_hole:.long 0
 jmp .Av_child_return
.Av_buffers:
 .byte 0xe8
.global clang_value_buffers_hole
clang_value_buffers_hole:.long 0
 jmp .Av_child_return
.Av_windows:
 .byte 0xe8
.global clang_value_windows_hole
clang_value_windows_hole:.long 0
 jmp .Av_child_return
.Av_utf8_error:
 .byte 0xe8
.global clang_value_utf8_error_hole
clang_value_utf8_error_hole:.long 0
 jmp .Av_child_return
.Av_inventory_text:
 .byte 0xe8
.global clang_value_inventory_text_hole
clang_value_inventory_text_hole:.long 0
 jmp .Av_child_return
.Av_string_repr:
 .byte 0xe8
.global clang_value_string_repr_hole
clang_value_string_repr_hole:.long 0
 jmp .Av_child_return
.Av_strerror:
 cmp rsi,8
 jne .Av_bad
 test rdi,rdi
 jz .Av_bad
 test rdx,rdx
 jz .Av_bad
 test rcx,rcx
 jz .Av_bad
 sub rsp,32
 mov [rsp],rdx
 mov [rsp+8],rcx
 mov eax,DWORD PTR [rdi]
 mov [rsp+24],eax
 xor edi,edi
 lea rsi,[rip+.Av_strerror_name]
 .byte 0xe8
.global clang_value_strerror_hole
clang_value_strerror_hole:.long 0
 test rax,rax
 jz .Av_strerror_unknown
 mov edi,DWORD PTR [rsp+24]
 mov rsi,[rsp]
 mov rdx,[rsp+8]
 call rax
 test rax,rax
 jz .Av_strerror_unknown
 xor ecx,ecx
.Av_strerror_length:
 cmp rcx,[rsp+8]
 jae .Av_strerror_capacity
 cmp BYTE PTR [rax+rcx],0
 je .Av_strerror_copy
 inc rcx
 jmp .Av_strerror_length
.Av_strerror_copy:
 mov [rsp+16],rcx
 mov rsi,rax
 mov rdi,[rsp]
 cld
 rep movsb
 mov eax,DWORD PTR [rsp+16]
 add rsp,32
 jmp .Av_child_return
.Av_strerror_capacity:
 mov eax,0xfffffffe
 add rsp,32
 jmp .Av_child_return
.Av_strerror_unknown:
 mov eax,0xfffffffd
 add rsp,32
 jmp .Av_child_return
.Av_strerror_name:
 .asciz "strerror_r"
.Av_which:
 .byte 0xe8
.global clang_value_which_hole
clang_value_which_hole:.long 0
.Av_child_return:
 mov eax,eax
 mov [rbx+264],rax
 jmp .Av_owner
.Av_copy:
 mov rcx,[rbx+336]
 cmp rcx,[rbx+352]
 ja .Av_bad
 test rcx,rcx
 jz .Av_copied
 mov rsi,[rbx+328]
 mov rdi,[rbx+344]
 test rsi,rsi
 jz .Av_bad
 test rdi,rdi
 jz .Av_bad
 mov rax,rsi
 add rax,rcx
 jc .Av_bad
 mov rax,rdi
 add rax,rcx
 jc .Av_bad
 cld
 rep movsb
.Av_copied:
 mov QWORD PTR [rbx+264],0
 jmp .Av_owner
.Av_syscall:
 xor ecx,ecx
 mov r10,[r14+56]
.Av_argument:
 mov rax,[r14+8+rcx*8]
 mov rdx,r10
 and edx,3
 shr r10,2
 test edx,edx
 jz .Av_ready
 cmp edx,1
 jne .Av_output
 cmp rax,r13
 jae .Av_bad
 add rax,r12
 jmp .Av_ready
.Av_output:
 cmp edx,2
 jne .Av_work
 cmp rax,r15
 jae .Av_bad
 add rax,r14
 jmp .Av_ready
.Av_work:
 cmp rax,rbp
 jae .Av_bad
 add rax,rbx
.Av_ready:
 mov [rsp+rcx*8],rax
 inc ecx
 cmp ecx,6
 jb .Av_argument
 test r10,r10
 jnz .Av_bad
 mov rax,[r14]
 mov rdi,[rsp]
 mov rsi,[rsp+8]
 mov rdx,[rsp+16]
 mov r10,[rsp+24]
 mov r8,[rsp+32]
 mov r9,[rsp+40]
 syscall
 mov [rbx+264],rax
 jmp .Av_owner
.Av_busy:
 mov eax,0xfffffffc
 jmp .Av_return
.Av_bad:
 mov eax,0xfffffffd
.Av_return:
 cmp QWORD PTR [rsp+96],4
 jne .Pu_not_hook_return
 cmp QWORD PTR [rbx+310378744],1
 jne .Av_unlocked
 mov QWORD PTR [rbx+288],1
 mov QWORD PTR [rbx+272],19
 mov QWORD PTR [rbx+256],2860
 jmp .Av_owner
.Pu_not_hook_return:
 cmp QWORD PTR [rsp+96],3
 jne .Av_early_return
 cmp QWORD PTR [rbx+3680],2
 jne .Av_unlocked
 mov QWORD PTR [rbx+3928],19
 mov QWORD PTR [rbx+256],1840
 jmp .Av_early_policy
.Av_early_return:
 cmp QWORD PTR [rsp+96],2
 jne .Av_normal_return
 cmp QWORD PTR [rbx+3680],1
 jne .Av_unlocked
 mov [rbx+3736],rax
 mov QWORD PTR [rbx+256],1803
 jmp .Av_early_policy
.Av_normal_return:
 cmp QWORD PTR [rsp+96],1
 jne .Av_unlocked
 mov QWORD PTR [rbx+120],0
.Av_unlocked:
 add rsp,120
 pop r15
 pop r14
 pop r13
 pop r12
 pop rbx
 pop rbp
 ret
/* Private fixed origin call. The enclosing native invocation already owns
 * the sole outer mutex. This helper neither acquires nor releases that lock.
 * No public export or request field can choose this entry. */
/* Private per-call public policy hook. The real Clang outer mutex is held. */
hia_program_llvm_public_hook:
 push rbp
 push rbx
 push r12
 push r13
 push r14
 push r15
 sub rsp,120
 mov QWORD PTR [rsp+88],8
 mov QWORD PTR [rsp+96],0
 mov r12,rdi
 mov r13,rsi
 mov r14,rdx
 mov r15,rcx
 mov rbx,r8
 mov rbp,r9
 cmp r13,64
 jne .Av_bad
 cmp r15,128
 jne .Av_bad
 cmp rbp,538968064
 jne .Av_bad
 test rbx,rbx
 jz .Av_bad
 test rbx,7
 jnz .Av_bad
 mov rax,rbx
 add rax,rbp
 jc .Av_bad
 mov [rsp+72],rax
 lea rdx,[rbx+2099712]
 cmp r12,rdx
 jb .Av_bad
 cmp r14,rdx
 jb .Av_bad
 mov rax,r12
 add rax,r13
 jc .Av_bad
 cmp rax,[rsp+72]
 ja .Av_bad
 mov [rsp+80],rax
 mov rax,r14
 add rax,r15
 jc .Av_bad
 cmp rax,[rsp+72]
 ja .Av_bad
 mov [rsp+64],rax
 cmp r12,rax
 jae .Pu_hook_views
 cmp r14,[rsp+80]
 jb .Av_bad
.Pu_hook_views:
 mov rax,0x3157425643414948
 cmp [rbx],rax
 jne .Av_bad
 cmp [rbx+8],rbx
 jne .Av_bad
 cmp [rbx+24],rbp
 jne .Av_bad
 cmp [rbx+144],rbx
 jne .Av_bad
 lea rax,[rip+.Av_compile]
 cmp [rbx+32],rax
 jne .Av_bad
 cmp QWORD PTR [rbx+120],1
 jne .Av_bad
 mov eax,39
 syscall
 cmp rax,[rbx+16]
 jne .Av_bad
 mov QWORD PTR [rsp+96],4
 jmp .Av_owner
hia_clang_value_log_exception:
 push rbp
 push rbx
 push r12
 push r13
 push r14
 push r15
 sub rsp,120
 mov QWORD PTR [rsp+88],6
 mov QWORD PTR [rsp+96],0
 mov r12,rdi
 mov r13,rsi
 mov r14,rdx
 mov r15,rcx
 mov rbx,r8
 mov rbp,r9
 cmp r13,64
 jne .Av_bad
 cmp r15,128
 jne .Av_bad
 cmp rbp,538968064
 jne .Av_bad
 test rbx,rbx
 jz .Av_bad
 test rbx,7
 jnz .Av_bad
 mov rax,rbx
 add rax,rbp
 jc .Av_bad
 mov [rsp+72],rax
 lea rdx,[rbx+2099712]
 cmp r12,rdx
 jb .Av_bad
 cmp r14,rdx
 jb .Av_bad
 mov rax,r12
 add rax,r13
 jc .Av_bad
 cmp rax,[rsp+72]
 ja .Av_bad
 mov [rsp+80],rax
 mov rax,r14
 add rax,r15
 jc .Av_bad
 cmp rax,[rsp+72]
 ja .Av_bad
 mov [rsp+64],rax
 cmp r12,rax
 jae .Av_log_views
 cmp r14,[rsp+80]
 jb .Av_bad
.Av_log_views:
 mov rax,0x3157425643414948
 cmp [rbx],rax
 jne .Av_bad
 cmp [rbx+8],rbx
 jne .Av_bad
 cmp [rbx+24],rbp
 jne .Av_bad
 cmp [rbx+144],rbx
 jne .Av_bad
 lea rax,[rip+.Av_compile]
 cmp [rbx+32],rax
 jne .Av_bad
 cmp QWORD PTR [rbx+120],1
 jne .Av_bad
 mov eax,39
 syscall
 cmp rax,[rbx+16]
 jne .Av_bad
 mov QWORD PTR [rsp+96],3
 jmp .Av_early_policy
hia_clang_value_early_error:
 push rbp
 push rbx
 push r12
 push r13
 push r14
 push r15
 sub rsp,120
 mov QWORD PTR [rsp+88],5
 mov QWORD PTR [rsp+96],0
 mov r12,rdi
 mov r13,rsi
 mov r14,rdx
 mov r15,rcx
 mov rbx,r8
 mov rbp,r9
 cmp r13,64
 jne .Av_bad
 cmp r15,128
 jne .Av_bad
 cmp rbp,538968064
 jne .Av_bad
 test rbx,rbx
 jz .Av_bad
 test rbx,7
 jnz .Av_bad
 mov rax,rbx
 add rax,rbp
 jc .Av_bad
 mov [rsp+72],rax
 lea rdx,[rbx+2099712]
 cmp r12,rdx
 jb .Av_bad
 cmp r14,rdx
 jb .Av_bad
 mov rax,r12
 add rax,r13
 jc .Av_bad
 cmp rax,[rsp+72]
 ja .Av_bad
 mov [rsp+80],rax
 mov rax,r14
 add rax,r15
 jc .Av_bad
 cmp rax,[rsp+72]
 ja .Av_bad
 mov [rsp+64],rax
 cmp r12,rax
 jae .Av_early_views
 cmp r14,[rsp+80]
 jb .Av_bad
.Av_early_views:
 mov rax,0x3157425643414948
 cmp [rbx],rax
 jne .Av_bad
 cmp [rbx+8],rbx
 jne .Av_bad
 cmp [rbx+24],rbp
 jne .Av_bad
 cmp [rbx+144],rbx
 jne .Av_bad
 lea rax,[rip+.Av_compile]
 cmp [rbx+32],rax
 jne .Av_bad
 cmp QWORD PTR [rbx+120],1
 jne .Av_bad
 mov eax,39
 syscall
 cmp rax,[rbx+16]
 jne .Av_bad
 mov QWORD PTR [rsp+96],2
.Av_early_policy:
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov rcx,r15
 mov r8,rbx
 mov r9,rbp
 .byte 0xe8
.global clang_value_early_policy_hole
clang_value_early_policy_hole:.long 0
 jmp .Av_dispatch
/* Private capture from the sole native owner; its caller holds an active
 * owner borrow for this entire call. No request carries an entry address. */
.global hia_clang_value_bind_owner
hia_clang_value_bind_owner:
 push rbx
 push r12
 push r13
 push r14
 sub rsp,264
 mov r12,rdx
 mov r13,rcx
 mov r14,r8
 test rdi,rdi
 jz .Av_owner_bind_bad
 cmp rsi,32
 jne .Av_owner_bind_bad
 mov rbx,[rdi]
 mov rax,0x31424f5643414948
 cmp rbx,rax
 je .Av_owner_bind_old
 mov rax,0x32424f5643414948
 cmp rbx,rax
 jne .Av_owner_bind_bad
 cmp QWORD PTR [rdi+8],2147483647
 ja .Av_owner_bind_bad
 mov rax,[rdi+8]
 mov [rsp+256],rax
 jmp .Av_owner_bind_common
.Av_owner_bind_old:
 cmp QWORD PTR [rdi+8],0
 jne .Av_owner_bind_bad
 mov QWORD PTR [rsp+256],0
.Av_owner_bind_common:
 cmp QWORD PTR [rdi+16],0
 jne .Av_owner_bind_bad
 cmp QWORD PTR [rdi+24],0
 jne .Av_owner_bind_bad
 test r12,r12
 jz .Av_owner_bind_bad
 test r12,7
 jnz .Av_owner_bind_bad
 cmp r13,538968064
 jne .Av_owner_bind_bad
 test r14,r14
 jz .Av_owner_bind_bad
 cmp r9,2048
 jne .Av_owner_bind_bad
 mov rax,0x31574f4c47414948
 cmp [r14],rax
 jne .Av_owner_bind_bad
 cmp [r14+16],r14
 jne .Av_owner_bind_bad
 /* owner+24 is its fixed entry, not an extent; r9 is the 2048-byte extent. */
 cmp QWORD PTR [r14+24],0
 je .Av_owner_bind_bad
 cmp QWORD PTR [r14+80],1
 jne .Av_owner_bind_bad
 mov eax,39
 syscall
 cmp rax,[r14+8]
 jne .Av_owner_bind_bad
 lea rax,[r14+512]
 cmp [r14+48],rax
 jne .Av_owner_bind_bad
 cmp QWORD PTR [r14+56],256
 jne .Av_owner_bind_bad
 mov rdi,rsp
 mov ecx,256
 xor eax,eax
 cld
 rep stosb
 mov rax,0x314243564d414948
 mov [rsp],rax
 mov rax,0x32424f5643414948
 cmp rbx,rax
 jne .Av_owner_bind_frame
 mov rax,0x324243564d414948
 mov [rsp],rax
 mov rax,[rsp+256]
 mov [rsp+40],rax
.Av_owner_bind_frame:
 mov rax,[r14+40]
 mov [rsp+8],rax
 mov rax,[r14+48]
 mov [rsp+16],rax
 mov rax,[r14+56]
 mov [rsp+24],rax
 mov rax,[r14+664]
 mov [rsp+32],rax
 mov rdi,rsp
 mov esi,128
 lea rdx,[rsp+128]
 mov ecx,128
 mov r8,r12
 mov r9,r13
 call .Av_bind_entry
 test eax,eax
 jne .Av_owner_bind_return
 cmp QWORD PTR [rsp+136],0
 jne .Av_owner_bind_error
 cmp QWORD PTR [rsp+216],1
 jne .Av_owner_bind_error
 cmp QWORD PTR [rsp+224],1
 jne .Av_owner_bind_error
 xor eax,eax
 jmp .Av_owner_bind_return
.Av_owner_bind_error:
 mov eax,0xfffffffb
 jmp .Av_owner_bind_return
.Av_owner_bind_bad:
 mov eax,0xfffffffd
.Av_owner_bind_return:
 add rsp,264
 pop r14
 pop r13
 pop r12
 pop rbx
 ret

/* Actual root capture; the caller holds an existing native root borrow. */
.global hia_program_llvm_public_bind_owner
hia_program_llvm_public_bind_owner:
 push rbx
 push r12
 push r13
 push r14
 sub rsp,264
 mov r12,rdx
 mov r13,rcx
 mov r14,r8
 test rdi,rdi
 jz .Pu_owner_bind_bad
 cmp rsi,32
 jne .Pu_owner_bind_bad
 mov rax,0x3330425643414948
 cmp [rdi],rax
 jne .Pu_owner_bind_bad
 cmp QWORD PTR [rdi+8],2147483647
 ja .Pu_owner_bind_bad
 mov rax,[rdi+8]
 mov [rsp+256],rax
 cmp QWORD PTR [rdi+16],0
 jne .Pu_owner_bind_bad
 cmp QWORD PTR [rdi+24],0
 jne .Pu_owner_bind_bad
 test r12,r12
 jz .Pu_owner_bind_bad
 test r12,7
 jnz .Pu_owner_bind_bad
 cmp r13,538968064
 jne .Pu_owner_bind_bad
 test r14,r14
 jz .Pu_owner_bind_bad
 cmp r9,2048
 jne .Pu_owner_bind_bad
 mov rax,0x31574f4c47414948
 cmp [r14],rax
 jne .Pu_owner_bind_bad
 cmp [r14+16],r14
 jne .Pu_owner_bind_bad
 cmp QWORD PTR [r14+80],1
 jne .Pu_owner_bind_bad
 cmp QWORD PTR [r14+72],0
 je .Pu_owner_bind_bad
 mov eax,39
 syscall
 cmp rax,[r14+8]
 jne .Pu_owner_bind_bad
 lea rax,[r14+512]
 cmp [r14+48],rax
 jne .Pu_owner_bind_bad
 cmp QWORD PTR [r14+56],256
 jne .Pu_owner_bind_bad
 mov rax,[r14+24]
 test rax,rax
 jz .Pu_owner_bind_bad
 add rax,PUBLIC_ROOT_VALUE_DELTA
 cmp [r14+40],rax
 jne .Pu_owner_bind_bad
 cmp QWORD PTR [r14+664],0
 je .Pu_owner_bind_bad
 mov rdi,rsp
 mov ecx,256
 xor eax,eax
 cld
 rep stosb
 mov rax,0x334243564d414948
 mov [rsp],rax
 mov rax,[rsp+256]
 mov [rsp+40],rax
 mov rax,[r14+40]
 mov [rsp+8],rax
 mov rax,[r14+48]
 mov [rsp+16],rax
 mov rax,[r14+56]
 mov [rsp+24],rax
 mov rax,[r14+664]
 mov [rsp+32],rax
 mov [rsp+48],r14
 mov rax,[r14+24]
 mov [rsp+72],rax
 add rax,PUBLIC_ROOT_FRONTEND_BIND_DELTA
 mov [rsp+56],rax
 mov rax,[r14+24]
 add rax,PUBLIC_ROOT_FRONTEND_VERIFY_DELTA
 mov [rsp+64],rax
 mov rdi,rsp
 mov esi,128
 lea rdx,[rsp+128]
 mov ecx,128
 mov r8,r12
 mov r9,r13
 call hia_program_llvm_public_bind_private
 test eax,eax
 jne .Pu_owner_bind_return
 cmp QWORD PTR [rsp+136],0
 jne .Pu_owner_bind_error
 cmp QWORD PTR [rsp+216],1
 jne .Pu_owner_bind_error
 xor eax,eax
 jmp .Pu_owner_bind_return
.Pu_owner_bind_error:
 mov eax,0xfffffffb
 jmp .Pu_owner_bind_return
.Pu_owner_bind_bad:
 mov eax,0xfffffffd
.Pu_owner_bind_return:
 add rsp,264
 pop r14
 pop r13
 pop r12
 pop rbx
 ret

.balign 16
.Av_origin_producer:
.include "tools/hia_program_llvm_public_final_inner_bridge.S"
.text
hia_clang_value_bridge_end:
.size hia_clang_value_compile,.-hia_clang_value_compile

.text
.balign 16
.include "tools/hia_program_llvm_public_build_bridge.S"
.section .note.GNU-stack,"",@progbits
