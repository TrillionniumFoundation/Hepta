.intel_syntax noprefix
.equ B_REQUEST, 3549487787747133768
.equ B_REPLY, 3553996799251401032
.equ B_MAGIC, 3555384382925654344
.equ B_ROOT_MAGIC, 3555397619863865672
.equ B_PU_MAGIC, 3555383365018405192
.equ B_PUB_REQUEST, 3554835812304636232
.equ B_PUB_REPLY, 3553996842201073992
.equ B_PUB_BIND, 3688521033079408968
.equ B_PUB_RETIRE, 3549769262723844424
.equ B_REC_BIND, 3621547538076748104
.equ B_REC_REQUEST, 3553712068689480008
.equ B_REC_REPLY, 3553993543666190664
.equ B_FRESH_REPLY, 3553980349526657352
.equ B_LOAD_REQUEST, 3550599351237691720
.equ B_LOAD_REPLY, 3553977050958219592
.equ B_BUD_REQUEST, 3544427770794821960
.equ B_BUD_REPLY, 3553997920002984264
.equ B_V5, 3832652713812904264
.equ B_V6, 3904710307850832200
.equ B_V7, 3976767901888760136
.equ B_V11, 3544703812637903176
.equ B_R1, 3544423437172820296
.equ B_R2, 3616481031210748232
.equ B_DEFERRED, 3544408044010031432
.equ B_NONE, 18446744073709551615
.equ B_BAD, 4294967293
.equ B_ROOT_N, 2048
.equ B_OUTER_N, 538968064
.equ B_INNER, 2097152
.equ B_INNER_N, 536870912
.equ B_PU_BASE, 310378496
.equ B_PU_GUARD, 310394872
.equ B_RECORD, 308281344
.equ B_RECORD_N, 4194304
.equ B_CORE, 6291456
.equ B_ORIGINAL, 23068672
.equ B_BUD_OUT, 341835776
.equ B_BUD_OUT_N, 167772160
.equ B_LOAD_WORK_N, 26214400
.equ B_LOAD_OUT_N, 131072
.equ B_LOAD_MAP_N, 26345472
.equ B_CHILD_MAP_N, 2097152
.equ B_CHILD_OUT_N, 1049088
.equ B_BASE, 522190848
.equ B_STATE_MAGIC, 522190848
.equ B_SELF, 522190856
.equ B_ROOT_PTR, 522190864
.equ B_PID, 522190872
.equ B_STATE, 522190880
.equ B_PHASE, 522190888
.equ B_FEEDBACK, 522190896
.equ B_ERROR, 522190904
.equ B_DETAIL, 522190912
.equ B_UNKNOWN, 522190920
.equ B_QUEUE_PENDING, 522190928
.equ B_GUARD, 522190936
.equ B_OPERATION, 522190944
.equ B_SOURCE, 522190952
.equ B_SOURCE_N, 522190960
.equ B_SOURCE_FD, 522190968
.equ B_SOURCE_HELD, 522190976
.equ B_CHILD_MAP, 522190984
.equ B_CHILD_N, 522190992
.equ B_PUBLIC_ACTIVE, 522191000
.equ B_RECORD_ACTIVE, 522191008
.equ B_RECORD_READY, 522191016
.equ B_LOADER_MAP, 522191024
.equ B_LOADER_N, 522191032
.equ B_LOADER_STATE, 522191040
.equ B_LOADER_ENTRY, 522191048
.equ B_LOADER_CAP, 522191056
.equ B_LOADER_CAP_HELD, 522191080
.equ B_BUDGET_ACTIVE, 522191088
.equ B_CORE_N, 522191096
.equ B_ORIGINAL_N, 522191104
.equ B_PROFILE, 522191112
.equ B_COPY_PTR, 522191120
.equ B_COPY_N, 522191128
.equ B_INDEX, 522191136
.equ B_TEMP, 522191144
.equ B_NEXT, 522191152
.equ B_NONCE, 522191160
.equ B_DISPOSITION, 522191168
.equ B_LOCAL_PENDING, 522191176
.equ B_CLEAN_RETURN, 522191184
.equ B_OLD_STATUS, 522191192
.equ B_NEWMAP_KIND, 522191200
.equ B_ORIGIN_CAPTURED, 522191208
.equ B_FRONT_BIND, 522191216
.equ B_FRONT_VERIFY, 522191224
.equ B_LOCK, 522191232
.equ B_ACTIVE, 522191240
.equ B_REPLY_AT, 522191360
.equ B_SYS, 522191616
.equ B_TIMEVAL, 522191688
.equ B_FACT_SELF, 522191744
.equ B_FACT_ROOT, 522191752
.equ B_FACT_SOURCE, 522191760
.equ B_FACT_SOURCE_N, 522191768
.equ B_CALL_S, 522191776
.equ B_CALL_SN, 522191784
.equ B_CALL_O, 522191792
.equ B_CALL_ON, 522191800
.equ B_CALL_W, 522191808
.equ B_CALL_WN, 522191816
.equ B_REFS, 522191872
.equ B_INPUT, 522192896
.equ B_RQ, 522194944
.equ B_FRAME, 522199040
.equ B_VR, 522207232
.intel_syntax noprefix
.text
.global hia_program_llvm_public_build
.type hia_program_llvm_public_build,@function
hia_program_llvm_public_build:
 push rbx
 push rbp
 push r12
 push r13
 push r14
 push r15
 sub rsp,1544
 mov r12,rdi
 mov r13,rsi
 mov r14,rdx
 mov r15,rcx
 mov rbx,r8
 cmp r9,538968064
 jne .Pb_bad_unlocked
 cmp r13,256
 jne .Pb_bad_unlocked
 cmp r15,192
 jb .Pb_bad_unlocked
 test r12,r12
 jz .Pb_bad_unlocked
 test r14,r14
 jz .Pb_bad_unlocked
 test rbx,rbx
 jz .Pb_bad_unlocked
 test rbx,7
 jnz .Pb_bad_unlocked
 mov rax,r12
 add rax,r13
 jc .Pb_bad_unlocked
 mov rdx,r14
 add rdx,r15
 jc .Pb_bad_unlocked
 mov rcx,rbx
 add rcx,538968064
 jc .Pb_bad_unlocked
 cmp r12,rdx
 jae .Pb_so
 cmp r14,rax
 jb .Pb_bad_unlocked
.Pb_so:
 cmp r12,rcx
 jae .Pb_sw
 cmp rbx,rax
 jb .Pb_bad_unlocked
.Pb_sw:
 cmp r14,rcx
 jae .Pb_ow
 cmp rbx,rdx
 jb .Pb_bad_unlocked
.Pb_ow:
 movabs rax,0x3142505643414948
 cmp [r12],rax
 jne .Pb_bad_unlocked
 cmp qword ptr [r12+8],1
 ja .Pb_bad_unlocked
 cmp qword ptr [r12+40],0
 jne .Pb_bad_unlocked
 cmp qword ptr [r12+48],0
 jne .Pb_bad_unlocked
 cmp qword ptr [r12+56],0
 jne .Pb_bad_unlocked
 cmp qword ptr [r12+232],0
 jne .Pb_bad_unlocked
 cmp qword ptr [r12+240],0
 jne .Pb_bad_unlocked
 cmp qword ptr [r12+248],0
 jne .Pb_bad_unlocked
 cmp qword ptr [r12+8],1
 jne .Pb_initial_caps
 mov ecx,16
.Pb_retry_reserved:
 cmp qword ptr [r12+rcx],0
 jne .Pb_bad_unlocked
 add ecx,8
 cmp ecx,256
 jb .Pb_retry_reserved
 jmp .Pb_preflight_ready
.Pb_initial_caps:
 cmp qword ptr [r12+16],0
 je .Pb_bad_unlocked
 cmp qword ptr [r12+24],0
 je .Pb_bad_unlocked
 cmp qword ptr [r12+32],0
 je .Pb_bad_unlocked
 cmp qword ptr [r12+64],0
 je .Pb_bad_unlocked
 cmp qword ptr [r12+72],0
 je .Pb_bad_unlocked
 cmp qword ptr [r12+80],0
 je .Pb_bad_unlocked
.Pb_preflight_ready:
 xor eax,eax
 mov edx,1
 lock cmpxchg dword ptr [rbx+B_LOCK],edx
 jnz .Pb_busy_unlocked
 xor eax,eax
 mov edx,1
 lock cmpxchg dword ptr [rbx+120],edx
 jnz .Pb_busy_locked
 cmp qword ptr [r12+8],0
 jne .Pb_admit_retry
 cmp qword ptr [rbx+B_ACTIVE],0
 jne .Pb_outer_busy
 cmp qword ptr [rbx+136],1
 jne .Pb_outer_bad
 movabs rax,0x3157425550414948
 cmp [rbx+310378496],rax
 jne .Pb_outer_bad
 mov rbp,[rbx+310378504]
 jmp .Pb_root
.Pb_admit_retry:
 movabs rax,0x3157434250414948
 cmp [rbx+B_STATE_MAGIC],rax
 jne .Pb_outer_bad
 cmp [rbx+B_SELF],rbx
 jne .Pb_outer_bad
 cmp qword ptr [rbx+B_STATE],1
 jb .Pb_outer_bad
 cmp qword ptr [rbx+B_STATE],3
 ja .Pb_outer_bad
 mov rbp,[rbx+B_ROOT_PTR]
.Pb_root:
 test rbp,rbp
 jz .Pb_outer_bad
 movabs rax,0x31574f4c47414948
 cmp [rbp],rax
 jne .Pb_outer_bad
 cmp [rbp+16],rbp
 jne .Pb_outer_bad
 mov eax,39
 syscall
 cmp [rbp+8],rax
 jne .Pb_outer_bad
 cmp qword ptr [r12+8],0
 je .Pb_first
 cmp [rbx+B_PID],rax
 jne .Pb_outer_bad
 jmp .Pb_accepted
.Pb_first:
 cmp qword ptr [rbx+B_STATE_MAGIC],0
 jne .Pb_outer_bad
 cmp qword ptr [rbx+310394872],1
 jne .Pb_outer_bad
 cmp qword ptr [rbp+80],1
 jne .Pb_outer_bad
 mov rax,[rbp+40]
 cmp [rbx+40],rax
 jne .Pb_outer_bad
 mov rax,[rbp+48]
 cmp [rbx+48],rax
 jne .Pb_outer_bad
 cmp qword ptr [rbp+56],256
 jne .Pb_outer_bad
 mov rax,[rbp+664]
 cmp [rbx+64],rax
 jne .Pb_outer_bad
 cmp qword ptr [rbx+112],1
 jne .Pb_outer_bad
 cmp qword ptr [rbx+104],2147483647
 ja .Pb_outer_bad
 mov qword ptr [rbx+B_ACTIVE],1
.Pb_accepted:
 mov dword ptr [rbx+120],0
 mov [rbx+B_FACT_SELF],rbx
 mov [rbx+B_FACT_ROOT],rbp
 mov [rbx+B_FACT_SOURCE],r12
 mov [rbx+B_FACT_SOURCE_N],r13
 mov qword ptr [rbx+B_PHASE],0
 mov qword ptr [rbx+B_FEEDBACK],0
.Pb_loop:
 mov rdi,r12
 mov rsi,r13
 mov rdx,rbx
 mov ecx,538968064
 mov r8,rbp
 mov r9d,2048
 .byte 0xe8
.global public_build_policy_hole
public_build_policy_hole:.long 0
 test eax,eax
 jz .Pb_result
 cmp eax,7
 je .Pb_loop
 cmp eax,1
 je .Pb_syscall
 cmp eax,2
 je .Pb_lock_root
 cmp eax,3
 je .Pb_unlock_root
 cmp eax,4
 je .Pb_value
 cmp eax,5
 je .Pb_record_bind
 cmp eax,6
 je .Pb_record
 cmp eax,8
 je .Pb_loader
 cmp eax,9
 je .Pb_budget
 cmp eax,10
 je .Pb_public
 cmp eax,11
 je .Pb_bind
 cmp eax,13
 je .Pb_retire
 jmp .Pb_bad_locked
.Pb_arguments:
 mov rdi,[rbx+B_CALL_S]
 mov rsi,[rbx+B_CALL_SN]
 mov rdx,[rbx+B_CALL_O]
 mov rcx,[rbx+B_CALL_ON]
 mov r8,[rbx+B_CALL_W]
 mov r9,[rbx+B_CALL_WN]
 ret
.Pb_syscall:
 mov rax,[rbx+B_SYS]
 mov rdi,[rbx+B_SYS+8]
 mov rsi,[rbx+B_SYS+16]
 mov rdx,[rbx+B_SYS+24]
 mov r10,[rbx+B_SYS+32]
 mov r8,[rbx+B_SYS+40]
 mov r9,[rbx+B_SYS+48]
 syscall
 jmp .Pb_feedback64
.Pb_lock_root:
 xor eax,eax
 mov edx,1
 lock cmpxchg dword ptr [rbp+64],edx
 jmp .Pb_feedback64
.Pb_unlock_root:
 mov dword ptr [rbp+64],0
 lea rdi,[rbp+64]
 mov esi,129
 mov edx,2147483647
 xor r10d,r10d
 xor r8d,r8d
 xor r9d,r9d
 mov eax,202
 syscall
 jmp .Pb_feedback64
.Pb_value:
 call .Pb_arguments
 lea r8,[rbp+512]
 mov r9d,256
 call qword ptr [rbp+40]
 jmp .Pb_feedback32
.Pb_record_bind:
 call .Pb_arguments
 .byte 0xe8
.global public_build_record_bind_hole
public_build_record_bind_hole:.long 0
 jmp .Pb_feedback32
.Pb_record:
 call .Pb_arguments
 .byte 0xe8
.global public_build_record_hole
public_build_record_hole:.long 0
 mov [rbx+B_FEEDBACK],rax
 mov rsi,[rbx+B_CALL_O]
 lea rdi,[rbx+B_VR]
 mov ecx,128
 cld
 rep movsb
 jmp .Pb_loop
.Pb_loader:
 call .Pb_arguments
 .byte 0xe8
.global public_build_loader_hole
public_build_loader_hole:.long 0
 mov eax,eax
 mov [rbx+B_FEEDBACK],rax
 mov rsi,[rbx+B_CALL_O]
 lea rdi,[rbx+B_VR]
 mov ecx,256
 cld
 rep movsb
 jmp .Pb_loop
.Pb_budget:
 cmp qword ptr [rbx+B_LOADER_CAP_HELD],1
 jne .Pb_bad_locked
 cmp qword ptr [rbx+B_LOADER_ENTRY],0
 je .Pb_bad_locked
 call .Pb_arguments
 mov r8,rbp
 mov r9d,2048
 call qword ptr [rbx+B_LOADER_ENTRY]
 mov eax,eax
 mov [rbx+B_FEEDBACK],rax
 mov rsi,[rbx+B_CALL_O]
 lea rdi,[rbx+B_VR]
 mov ecx,192
 cld
 rep movsb
 jmp .Pb_loop
.Pb_public:
 mov rsi,[rbx+B_CALL_S]
 lea rdi,[rsp+128]
 mov ecx,256
 cld
 rep movsb
 lea rdi,[rsp+128]
 mov esi,256
 mov rdx,[rbx+B_CALL_O]
 mov rcx,[rbx+B_CALL_ON]
 mov r8,rbx
 mov r9d,538968064
 call .Pu_build_private_main
 mov eax,eax
 mov [rbx+B_FEEDBACK],rax
 mov rsi,[rbx+B_CALL_O]
 lea rdi,[rbx+B_VR]
 mov ecx,192
 cld
 rep movsb
 jmp .Pb_loop
.Pb_bind:
 mov rsi,[rbx+B_CALL_S]
 lea rdi,[rsp+128]
 mov ecx,128
 cld
 rep movsb
 lea rdi,[rsp+128]
 mov esi,128
 lea rdx,[rsp+512]
 mov ecx,128
 mov r8,rbx
 mov r9d,538968064
 call .Pu_build_private_bind
 mov eax,eax
 mov [rbx+B_FEEDBACK],rax
 lea rsi,[rsp+512]
 lea rdi,[rbx+B_VR]
 mov ecx,128
 cld
 rep movsb
 jmp .Pb_loop
.Pb_retire:
 mov rsi,[rbx+B_CALL_S]
 lea rdi,[rsp+128]
 mov ecx,256
 cld
 rep movsb
 lea rdi,[rsp+128]
 mov esi,256
 lea rdx,[rsp+512]
 mov ecx,1024
 mov r8,rbx
 mov r9d,538968064
 call .Pu_build_private_main
 mov eax,eax
 mov [rbx+B_FEEDBACK],rax
 lea rsi,[rsp+512]
 lea rdi,[rbx+B_VR]
 mov ecx,192
 cld
 rep movsb
 jmp .Pb_loop
.Pb_feedback32:
 mov eax,eax
.Pb_feedback64:
 mov [rbx+B_FEEDBACK],rax
 jmp .Pb_loop
.Pb_result:
 lea rsi,[rbx+B_REPLY_AT]
 mov rdi,r14
 mov ecx,192
 cld
 rep movsb
 cmp qword ptr [rbx+B_STATE],3
 jne .Pb_success
 mov qword ptr [rbx+B_ACTIVE],0
.Pb_success:
 xor eax,eax
 jmp .Pb_unlock
.Pb_outer_busy:
 mov dword ptr [rbx+120],0
 jmp .Pb_busy_locked
.Pb_outer_bad:
 mov dword ptr [rbx+120],0
 jmp .Pb_bad_locked
.Pb_bad_locked:
 mov eax,0xfffffffd
 jmp .Pb_unlock
.Pb_busy_locked:
 mov eax,0xfffffffc
.Pb_unlock:
 mov dword ptr [rbx+B_LOCK],0
 jmp .Pb_return
.Pb_busy_unlocked:
 mov eax,0xfffffffc
 jmp .Pb_return
.Pb_bad_unlocked:
 mov eax,0xfffffffd
.Pb_return:
 add rsp,1544
 pop r15
 pop r14
 pop r13
 pop r12
 pop rbp
 pop rbx
 ret
.size hia_program_llvm_public_build,.-hia_program_llvm_public_build
