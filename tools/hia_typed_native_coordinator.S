/* Fixed Linux x86-64 byte transport for the seven mandatory v6 HIA stages.
 * This adapter contains no JSON/name/type/ownership policy. Every semantic
 * decision is made by the six bounded images and the complete nominal ELF.
 * All role addresses/nominal length are supplied by the source-bound HIA
 * packer, never by stdin. No path, shell, libc or Python dispatch exists. */
.intel_syntax noprefix
.text
.global _start
.global facts_call_hole, types_call_hole, functions_call_hole
.global materializer_call_hole, exports_call_hole, primitive_call_hole
.global nominal_address_hole, nominal_length_hole
.equ MIB, 1048576
.equ WIRE_LIMIT, 8*MIB
.equ FRAME_LIMIT, 16*MIB+4096
.equ SELECTOR_LIMIT, 32+128*16+128*96
.equ RAW, 0
.equ FACTS, 8*MIB+4096
.equ TYPE_RESULT, FACTS+FRAME_LIMIT
.equ GRAPH_RESULT, TYPE_RESULT+MIB
.equ MATERIAL, GRAPH_RESULT+MIB
.equ SELECTOR, MATERIAL+FRAME_LIMIT
.equ NOMINAL, SELECTOR+16384
.equ PROJECT, NOMINAL+16*MIB+4096
.equ STATE, PROJECT+FRAME_LIMIT
.equ META, STATE+128*MIB
.equ MAP_BYTES, META+4096
/* r12 is the mapping base; r13 is its 4096-byte private metadata page. */
.equ STAGE, 0
.equ STATUS, 8
.equ RAW_LEN, 16
.equ TF_PTR, 24
.equ TF_LEN, 32
.equ GF_PTR, 40
.equ GF_LEN, 48
.equ TR_LEN, 56
.equ GR_LEN, 64
.equ COM_PTR, 72
.equ COM_LEN, 80
.equ SELECT_LEN, 96
.equ CORE_PTR, 104
.equ CORE_LEN, 112
.equ PROJECT_LEN, 120
.equ EXE_FD, 128
.equ INPUT_FD, 136
.equ OUTPUT_FD, 144
.equ ERROR_FD, 152
.equ PID_FD, 160
.equ TIMER_FD, 168
.equ CHILD_PID, 176
.equ OWN_PID, 184
.equ DEADLINE, 192
.equ NOW, 208
.equ POLL_ROWS, 224
.equ WAIT_STATUS, 240
.equ STAT_BUF, 256
.equ ARGV, 512
.equ ENVP, 528
.equ DIAGNOSTIC, 544
.equ NOMINAL_STATUS, 552
.equ EXIT_STATUS, 560
.equ DIAG_LEN, 568
.equ SCRATCH_LEN, 576
.equ ERROR_FRAME, 640
.equ TIMER_VALUE, 704
.equ SIGNAL_ZERO, 768
.equ SIGNAL_ACTION, 800
.equ LIMIT_VALUES, 832

_start:
    cmp QWORD PTR [rsp],1
    jne usage_early
    /* Fresh, disjoint RW state. Program/role bytes are in the fixed RX file. */
    mov eax,9
    xor edi,edi
    mov esi,MAP_BYTES
    mov edx,3
    mov r10d,0x22
    mov r8,-1
    xor r9d,r9d
    syscall
    cmp rax,-4095
    jae io_early
    mov r12,rax
    lea r13,[r12+META]
    mov QWORD PTR [r13+STAGE],1
    mov QWORD PTR [r13+EXIT_STATUS],4
    mov QWORD PTR [r13+EXE_FD],-1
    mov QWORD PTR [r13+INPUT_FD],-1
    mov QWORD PTR [r13+OUTPUT_FD],-1
    mov QWORD PTR [r13+ERROR_FD],-1
    mov QWORD PTR [r13+PID_FD],-1
    mov QWORD PTR [r13+TIMER_FD],-1
    /* Ignore SIGPIPE so write failures pass through the common cleanup path. */
    mov QWORD PTR [r13+SIGNAL_ACTION],1
    mov eax,13
    mov edi,13
    lea rsi,[r13+SIGNAL_ACTION]
    xor edx,edx
    mov r10d,8
    syscall
    test rax,rax
    jne io
    /* An inherited SIGCHLD=SIG_IGN must not silently auto-reap our child. */
    mov QWORD PTR [r13+SIGNAL_ACTION],0
    mov eax,13
    mov edi,17
    lea rsi,[r13+SIGNAL_ACTION]
    xor edx,edx
    mov r10d,8
    syscall
    test rax,rax
    jne io
read_raw:
    mov rbx,[r13+RAW_LEN]
    xor eax,eax
    xor edi,edi
    lea rsi,[r12+rbx]
    mov edx,WIRE_LIMIT+1
    sub rdx,rbx
    syscall
    cmp rax,-4
    je read_raw
    test rax,rax
    js io
    jz raw_complete
    add rbx,rax
    cmp rbx,WIRE_LIMIT
    ja input_space
    mov [r13+RAW_LEN],rbx
    jmp read_raw
raw_complete:
    cmp QWORD PTR [r13+RAW_LEN],0
    je input_invalid
    mov rdi,r12
    mov rsi,[r13+RAW_LEN]
    lea rdx,[r12+FACTS]
    mov ecx,FRAME_LIMIT
    lea r8,[r12+STATE]
    mov r9d,128*MIB
    .byte 0xe8
facts_call_hole: .long 0
    mov eax,eax /* exact u32 return ABI */
    cmp eax,64
    jb stage_refusal
    cmp eax,FRAME_LIMIT
    ja stage_refusal
    lea rbx,[r12+FACTS]
    movabs rdx,0x313046544a414948 /* HIAJTF01 */
    cmp [rbx],rdx
    jne bad_frame
    mov rdx,[rbx+8]
    mov rcx,[rbx+16]
    cmp rdx,128
    jb bad_frame
    cmp rdx,WIRE_LIMIT
    ja bad_frame
    cmp rcx,80
    jb bad_frame
    cmp rcx,WIRE_LIMIT
    ja bad_frame
    lea rsi,[rdx+rcx+64]
    cmp rax,rsi
    jne bad_frame
    call reserved_frame_zero
    lea rsi,[rbx+64]
    mov [r13+TF_PTR],rsi
    mov [r13+TF_LEN],rdx
    add rsi,rdx
    mov [r13+GF_PTR],rsi
    mov [r13+GF_LEN],rcx

    /* The allocation counts are mechanical copies of NativeTypedWorkspace.run. */
    mov QWORD PTR [r13+STAGE],2
    mov rbx,[r13+TF_PTR]
    cmp QWORD PTR [rbx+8],1
    jb bad_frame
    cmp QWORD PTR [rbx+8],1024
    ja bad_frame
    cmp QWORD PTR [rbx+16],128
    ja bad_frame
    cmp QWORD PTR [rbx+24],4096
    ja bad_frame
    cmp QWORD PTR [rbx+32],128
    ja bad_frame
    cmp QWORD PTR [rbx+40],65536
    ja bad_frame
    cmp QWORD PTR [rbx+48],1
    jb bad_frame
    cmp QWORD PTR [rbx+48],128
    ja bad_frame
    cmp QWORD PTR [rbx+56],128
    ja bad_frame
    cmp QWORD PTR [rbx+64],4096
    ja bad_frame
    cmp QWORD PTR [rbx+72],2048
    ja bad_frame
    mov rax,[rbx+8]
    add rax,[rbx+16]
    add rax,[rbx+24]
    add rax,[rbx+40]
    add rax,[rbx+56]
    lea rax,[rax*8+80]
    mov [r13+TR_LEN],rax
    mov rdx,[rbx+16]
    add rdx,[rbx+48]
    add rdx,[rbx+8]
    add rdx,[rbx+64]
    lea rdx,[rax+rdx*8]
    cmp rax,MIB
    ja bad_frame
    cmp rdx,MIB
    ja bad_frame
    mov [r13+SCRATCH_LEN],rdx
    mov ecx,MIB
    call clear_state
    mov rdi,[r13+TF_PTR]
    mov rsi,[r13+TF_LEN]
    lea rdx,[r12+TYPE_RESULT]
    mov rcx,[r13+TR_LEN]
    lea r8,[r12+STATE]
    mov r9,[r13+SCRATCH_LEN]
    .byte 0xe8
 types_call_hole: .long 0
    mov eax,eax /* exact u32 return ABI */
    cmp rax,[r13+TR_LEN]
    jne stage_refusal

    mov QWORD PTR [r13+STAGE],3
    mov rbx,[r13+GF_PTR]
    cmp QWORD PTR [rbx+8],1024
    ja bad_frame
    cmp QWORD PTR [rbx+16],1024
    ja bad_frame
    cmp QWORD PTR [rbx+24],4096
    ja bad_frame
    cmp QWORD PTR [rbx+32],16384
    ja bad_frame
    cmp QWORD PTR [rbx+40],1024
    ja bad_frame
    mov rax,[rbx+8]
    add rax,[rbx+24]
    add rax,[rbx+32]
    add rax,[rbx+40]
    lea rax,[rax*8+64]
    mov [r13+GR_LEN],rax
    mov rdx,[rbx+8]
    add rdx,[rbx+16]
    lea rdx,[rax+rdx*8]
    cmp rax,MIB-16
    ja bad_frame
    cmp rdx,MIB
    ja bad_frame
    mov [r13+SCRATCH_LEN],rdx
    mov ecx,MIB
    call clear_state
    mov rdi,[r13+GF_PTR]
    mov rsi,[r13+GF_LEN]
    lea rdx,[r12+GRAPH_RESULT]
    mov rcx,[r13+GR_LEN]
    lea r8,[r12+STATE]
    mov r9,[r13+SCRATCH_LEN]
    .byte 0xe8
functions_call_hole: .long 0
    mov eax,eax /* exact u32 return ABI */
    cmp rax,[r13+GR_LEN]
    jne stage_refusal

    mov QWORD PTR [r13+STAGE],4
    mov ecx,128*MIB
    call clear_state
    lea rsi,[r12+TYPE_RESULT]
    lea rdi,[r12+STATE+126*MIB]
    mov rcx,[r13+TR_LEN]
    rep movsb
    lea rsi,[r12+GRAPH_RESULT]
    lea rdi,[r12+STATE+127*MIB]
    mov rcx,[r13+GR_LEN]
    rep movsb
    mov rax,[r13+TR_LEN]
    mov [r12+STATE+128*MIB-16],rax
    mov rax,[r13+GR_LEN]
    mov [r12+STATE+128*MIB-8],rax
    mov rdi,r12
    mov rsi,[r13+RAW_LEN]
    lea rdx,[r12+MATERIAL]
    mov ecx,FRAME_LIMIT
    lea r8,[r12+STATE]
    mov r9d,128*MIB
    .byte 0xe8
materializer_call_hole: .long 0
    mov eax,eax /* exact u32 return ABI */
    cmp eax,64
    jb stage_refusal
    cmp eax,FRAME_LIMIT
    ja stage_refusal
    lea rbx,[r12+MATERIAL]
    movabs rdx,0x31304d544a414948 /* HIAJTM01 */
    cmp [rbx],rdx
    jne bad_frame
    mov rdx,[rbx+8]
    mov rcx,[rbx+16]
    test rdx,rdx
    jz bad_frame
    cmp rdx,WIRE_LIMIT
    ja bad_frame
    cmp rcx,32
    jb bad_frame
    cmp rcx,SELECTOR_LIMIT
    ja bad_frame
    lea rsi,[rdx+rcx+64]
    cmp rax,rsi
    jne bad_frame
    call reserved_frame_zero
    lea rsi,[rbx+64]
    mov [r13+COM_PTR],rsi
    mov [r13+COM_LEN],rdx
    mov [r13+SELECT_LEN],rcx
    add rsi,rdx
    lea rdi,[r12+SELECTOR]
    rep movsb

    /* Fixed complete nominal program. No selected path or environment lookup. */
    mov QWORD PTR [r13+STAGE],5
    mov eax,39
    syscall
    cmp rax,2
    jb io
    mov [r13+OWN_PID],rax
    lea rdi,[rip+memfd_name]
    call make_memfd
    mov [r13+EXE_FD],rax
    mov edi,eax
    .byte 0x48,0x8d,0x35
nominal_address_hole: .long 0
    .byte 0xba
nominal_length_hole: .long 0
    call write_exact
    mov rdi,[r13+EXE_FD]
    mov esi,0x140 /* 0500 */
    call seal_fd
    lea rdi,[rip+memfd_name]
    call make_memfd
    mov [r13+INPUT_FD],rax
    mov edi,eax
    mov rsi,[r13+COM_PTR]
    mov rdx,[r13+COM_LEN]
    call write_exact
    mov rdi,[r13+INPUT_FD]
    mov esi,0x100 /* 0400 */
    call seal_fd
    call monotonic_now
    mov rax,[r13+NOW]
    add rax,30
    jc io
    mov [r13+DEADLINE],rax
    mov rax,[r13+NOW+8]
    mov [r13+DEADLINE+8],rax
    mov eax,283 /* timerfd_create */
    mov edi,1
    mov esi,0x80800
    syscall
    test rax,rax
    js io
    mov [r13+TIMER_FD],rax
    mov rax,[r13+DEADLINE]
    mov [r13+TIMER_VALUE+16],rax
    mov rax,[r13+DEADLINE+8]
    mov [r13+TIMER_VALUE+24],rax
    mov eax,286
    mov rdi,[r13+TIMER_FD]
    mov esi,1
    lea rdx,[r13+TIMER_VALUE]
    xor r10d,r10d
    syscall
    test rax,rax
    jne io
    call run_nominal
    mov [r13+NOMINAL_STATUS],rax
    test eax,eax
    jz nominal_accepted
    cmp eax,2
    je nominal_diagnostic
    cmp eax,3
    jne io
nominal_diagnostic:
    mov QWORD PTR [r13+DIAGNOSTIC],1
    call run_nominal
    cmp eax,2
    jne io
    mov rdi,[r13+OUTPUT_FD]
    lea rsi,[r12+NOMINAL]
    mov edx,65536
    call read_sealed_fd
    push rax
    call check_deadline
    pop rax
    test rax,rax
    jz io
    mov [r13+DIAG_LEN],rax
    mov rax,[r13+NOMINAL_STATUS]
    mov [r13+STATUS],rax
    mov QWORD PTR [r13+EXIT_STATUS],2
    jmp fail
nominal_accepted:
    mov rdi,[r13+OUTPUT_FD]
    lea rsi,[r12+NOMINAL]
    mov edx,64+16*MIB
    call read_sealed_fd
    push rax
    call check_deadline
    pop rax
    cmp rax,64
    jb bad_frame
    lea rbx,[r12+NOMINAL]
    movabs rdx,0x3130464356414948 /* HIAVCF01 */
    cmp [rbx],rdx
    jne bad_frame
    cmp QWORD PTR [rbx+8],0
    jne bad_frame
    cmp QWORD PTR [rbx+16],0
    jne bad_frame
    cmp QWORD PTR [rbx+24],4
    jne bad_frame
    cmp QWORD PTR [rbx+48],0
    jne bad_frame
    cmp QWORD PTR [rbx+56],0
    jne bad_frame
    mov rdx,[rbx+32]
    cmp rdx,[r13+COM_LEN]
    jne bad_frame
    mov rcx,[rbx+40]
    test rcx,rcx
    jz bad_frame
    cmp rcx,WIRE_LIMIT
    ja bad_frame
    lea rsi,[rdx+rcx+64]
    cmp rax,rsi
    jne bad_frame
    mov [r13+CORE_LEN],rcx
    lea rsi,[rbx+64]
    lea rax,[rsi+rdx]
    mov [r13+CORE_PTR],rax
    mov rdi,[r13+COM_PTR]
    mov rcx,rdx
    repe cmpsb
    jne bad_frame
    call check_deadline
    /* No process exists after run_nominal returns. Close all private handles. */
    call close_nominal_fds

    mov QWORD PTR [r13+STAGE],6
    mov ecx,128*MIB
    call clear_state
    lea rsi,[r12+SELECTOR]
    lea rdi,[r12+STATE+126*MIB]
    mov rcx,[r13+SELECT_LEN]
    rep movsb
    mov rax,[r13+SELECT_LEN]
    mov [r12+STATE+128*MIB-8],rax
    mov rdi,[r13+CORE_PTR]
    mov rsi,[r13+CORE_LEN]
    lea rdx,[r12+PROJECT]
    mov ecx,FRAME_LIMIT
    lea r8,[r12+STATE]
    mov r9d,128*MIB
    .byte 0xe8
exports_call_hole: .long 0
    mov eax,eax /* exact u32 return ABI */
    cmp eax,64
    jb stage_refusal
    cmp eax,WIRE_LIMIT
    ja stage_refusal
    mov [r13+PROJECT_LEN],rax

    mov QWORD PTR [r13+STAGE],7
    mov ecx,96*MIB
    call clear_state
    lea rdi,[r12+PROJECT]
    mov rsi,[r13+PROJECT_LEN]
    lea rdx,[r12+STATE]
    mov ecx,64*MIB
    lea r8,[r12+STATE+64*MIB]
    mov r9d,32*MIB
    .byte 0xe8
primitive_call_hole: .long 0
    mov eax,eax /* exact u32 return ABI */
    test eax,eax
    jne stage_refusal
    mov edi,1
    lea rsi,[r12+PROJECT]
    mov rdx,[r13+PROJECT_LEN]
    call write_exact
    xor edi,edi
    jmp exit

/* Validate the five reserved words of the common 64-byte byte envelope.
 * rbx frame; preserve rax total and rdx/rcx two extents. */
reserved_frame_zero:
    cmp QWORD PTR [rbx+24],0
    jne bad_frame
    cmp QWORD PTR [rbx+32],0
    jne bad_frame
    cmp QWORD PTR [rbx+40],0
    jne bad_frame
    cmp QWORD PTR [rbx+48],0
    jne bad_frame
    cmp QWORD PTR [rbx+56],0
    jne bad_frame
    ret
clear_state:
    lea rdi,[r12+STATE]
    xor eax,eax
    cld
    rep stosb
    ret

/* Sealed input and executable creation; every result is checked. */
make_memfd:
    push rbx
    mov eax,319
    mov esi,3
    syscall
    cmp rax,3
    jb io
    cmp rax,2147483647
    ja io
    mov rbx,rax
    mov rdi,rax
    mov eax,91
    mov esi,0x180 /* 0600 */
    syscall
    test rax,rax
    jne io
    mov rax,rbx
    pop rbx
    ret
seal_fd:
    push rbx
    mov rbx,rdi
    mov eax,91
    syscall
    test rax,rax
    jne io
    mov rdi,rbx
    mov eax,72
    mov esi,1033
    mov edx,15
    syscall
    test rax,rax
    jne io
    mov rdi,rbx
    mov eax,72
    mov esi,1034
    syscall
    test rax,rax
    js io
    and eax,15
    cmp eax,15
    jne io
    pop rbx
    ret
write_exact:
    test rdx,rdx
    jz write_done
write_loop:
    mov eax,1
    syscall
    cmp rax,-4
    je write_loop
    test rax,rax
    jle io
    cmp rax,rdx
    ja io
    add rsi,rax
    sub rdx,rax
    jne write_loop
write_done:
    ret

/* Reap before sealing/copying. The memfd snapshot cannot change afterwards. */
read_sealed_fd:
    push rbx
    push rbp
    push r14
    push r15
    mov rbx,rdi
    mov r14,rsi
    mov r15,rdx
    mov eax,72
    mov esi,1033
    mov edx,15
    syscall
    test rax,rax
    jne io
    mov eax,72
    mov rdi,rbx
    mov esi,1034
    syscall
    test rax,rax
    js io
    and eax,15
    cmp eax,15
    jne io
    mov eax,5
    mov rdi,rbx
    lea rsi,[r13+STAT_BUF]
    syscall
    test rax,rax
    jne io
    mov eax,DWORD PTR [r13+STAT_BUF+24]
    and eax,0xf000
    cmp eax,0x8000
    jne io
    mov rbp,[r13+STAT_BUF+48]
    cmp rbp,r15
    ja io
    xor r10d,r10d
read_fd_loop:
    cmp r10,rbp
    je read_fd_done
    mov eax,17
    mov rdi,rbx
    lea rsi,[r14+r10]
    mov rdx,rbp
    sub rdx,r10
    syscall
    cmp rax,-4
    je read_fd_loop
    test rax,rax
    jle io
    cmp rax,rdx
    ja io
    add r10,rax
    jmp read_fd_loop
read_fd_done:
    mov rax,rbp
    pop r15
    pop r14
    pop rbp
    pop rbx
    ret
monotonic_now:
    mov eax,228
    mov edi,1
    lea rsi,[r13+NOW]
    syscall
    test rax,rax
    jne io
    ret
check_deadline:
    call monotonic_now
    mov rax,[r13+NOW]
    cmp rax,[r13+DEADLINE]
    ja timeout
    jb deadline_ok
    mov rax,[r13+NOW+8]
    cmp rax,[r13+DEADLINE+8]
    jae timeout
deadline_ok:
    ret

/* One trusted nominal child, fixed argv0 and empty env. The same absolute
 * deadline/timer is retained across admission and its diagnostic invocation. */
run_nominal:
    call check_deadline
    mov rdi,[r13+OUTPUT_FD]
    call close_one
    mov QWORD PTR [r13+OUTPUT_FD],-1
    mov rdi,[r13+ERROR_FD]
    call close_one
    mov QWORD PTR [r13+ERROR_FD],-1
    lea rdi,[rip+memfd_name]
    call make_memfd
    mov [r13+OUTPUT_FD],rax
    lea rdi,[rip+memfd_name]
    call make_memfd
    mov [r13+ERROR_FD],rax
    lea rax,[rip+admit_name]
    cmp QWORD PTR [r13+DIAGNOSTIC],0
    je nominal_name_ready
    lea rax,[rip+verify_name]
nominal_name_ready:
    mov [r13+ARGV],rax
    mov eax,57
    syscall
    test rax,rax
    js io
    jz nominal_child
    mov [r13+CHILD_PID],rax
    mov rdi,rax
    xor esi,esi
    mov eax,434
    syscall
    test rax,rax
    js io
    mov [r13+PID_FD],rax
    mov DWORD PTR [r13+POLL_ROWS],eax
    mov DWORD PTR [r13+POLL_ROWS+4],1
    mov rax,[r13+TIMER_FD]
    mov DWORD PTR [r13+POLL_ROWS+8],eax
    mov DWORD PTR [r13+POLL_ROWS+12],1
nominal_poll:
    mov eax,7
    lea rdi,[r13+POLL_ROWS]
    mov esi,2
    mov edx,-1
    syscall
    cmp rax,-4
    je nominal_poll
    test rax,rax
    jle io
    /* POLLNVAL/POLLERR on either fd never grants a successful result. */
    test WORD PTR [r13+POLL_ROWS+6],0x28
    jnz io
    test WORD PTR [r13+POLL_ROWS+14],0x28
    jnz io
    test WORD PTR [r13+POLL_ROWS+14],1
    jnz timeout
    test WORD PTR [r13+POLL_ROWS+6],1
    jz io
    call check_deadline
    /* Preserve the original child until its process group has been closed. */
    mov rdi,[r13+CHILD_PID]
    neg rdi
    mov esi,9
    mov eax,62
    syscall
    mov eax,424
    mov rdi,[r13+PID_FD]
    mov esi,9
    xor edx,edx
    xor r10d,r10d
    syscall
    call reap_nominal
    mov rdi,[r13+PID_FD]
    call close_one
    mov QWORD PTR [r13+PID_FD],-1
    mov rdi,[r13+ERROR_FD]
    lea rsi,[r12+PROJECT]
    mov edx,65536
    call read_sealed_fd
    test rax,rax
    jne io
    call check_deadline
    mov eax,DWORD PTR [r13+WAIT_STATUS]
    test eax,0x7f
    jnz io
    shr eax,8
    and eax,255
    ret
nominal_child:
    mov eax,157
    mov edi,1
    mov esi,9
    syscall
    test rax,rax
    jne child_failed
    mov eax,110
    syscall
    cmp rax,[r13+OWN_PID]
    jne child_failed
    mov eax,112
    syscall
    test rax,rax
    js child_failed
    mov eax,14
    mov edi,2
    lea rsi,[r13+SIGNAL_ZERO]
    xor edx,edx
    mov r10d,8
    syscall
    test rax,rax
    jne child_failed
    /* Empty signal action restores SIGPIPE/SIGXFSZ default in the child. */
    mov QWORD PTR [r13+SIGNAL_ACTION],0
    mov eax,13
    mov edi,13
    lea rsi,[r13+SIGNAL_ACTION]
    xor edx,edx
    mov r10d,8
    syscall
    test rax,rax
    jne child_failed
    mov eax,13
    mov edi,25
    lea rsi,[r13+SIGNAL_ACTION]
    xor edx,edx
    mov r10d,8
    syscall
    test rax,rax
    jne child_failed
    mov eax,33
    mov rdi,[r13+INPUT_FD]
    xor esi,esi
    syscall
    test rax,rax
    jne child_failed
    mov eax,8
    xor edi,edi
    xor esi,esi
    xor edx,edx
    syscall
    test rax,rax
    jne child_failed
    mov eax,33
    mov rdi,[r13+OUTPUT_FD]
    mov esi,1
    syscall
    cmp rax,1
    jne child_failed
    mov eax,33
    mov rdi,[r13+ERROR_FD]
    mov esi,2
    syscall
    cmp rax,2
    jne child_failed
    mov eax,160
    mov edi,4 /* RLIMIT_CORE=0 */
    lea rsi,[r13+LIMIT_VALUES]
    syscall
    test rax,rax
    jne child_failed
    mov QWORD PTR [r13+LIMIT_VALUES],64+16*MIB
    mov QWORD PTR [r13+LIMIT_VALUES+8],64+16*MIB
    mov eax,160
    mov edi,1 /* RLIMIT_FSIZE, not a new semantic limit */
    lea rsi,[r13+LIMIT_VALUES]
    syscall
    test rax,rax
    jne child_failed
    mov eax,436
    mov edi,3
    mov esi,-1
    mov edx,4
    syscall
    test rax,rax
    jne child_failed
    mov eax,322
    mov rdi,[r13+EXE_FD]
    lea rsi,[rip+empty]
    lea rdx,[r13+ARGV]
    lea r10,[r13+ENVP]
    mov r8d,4096
    syscall
child_failed:
    mov edi,127
    jmp exit
reap_nominal:
    mov eax,61
    mov rdi,[r13+CHILD_PID]
    lea rsi,[r13+WAIT_STATUS]
    xor edx,edx
    xor r10d,r10d
    syscall
    cmp rax,-4
    je reap_nominal
    cmp rax,[r13+CHILD_PID]
    jne unreaped
    mov QWORD PTR [r13+CHILD_PID],0
    ret
/* Only this fixed child can exist in the coordinator. Source-bound nominal
 * performs no fork. Outer component ownership still independently checks
 * the complete descendant tree and ECHILD on success and failure. */
cleanup_child:
    cmp QWORD PTR [r13+CHILD_PID],0
    je cleanup_done
    mov rdi,[r13+CHILD_PID]
    neg rdi
    mov esi,9
    mov eax,62
    syscall
    mov rdi,[r13+CHILD_PID]
    mov esi,9
    mov eax,62
    syscall
cleanup_wait:
    mov eax,61
    mov rdi,[r13+CHILD_PID]
    lea rsi,[r13+WAIT_STATUS]
    xor edx,edx
    xor r10d,r10d
    syscall
    cmp rax,-4
    je cleanup_wait
    cmp rax,[r13+CHILD_PID]
    je cleanup_reaped
    cmp rax,-10
    jne unreaped
    /* Unexpected ECHILD is failure evidence, never a successful run. */
    mov QWORD PTR [r13+STATUS],-10
cleanup_reaped:
    mov QWORD PTR [r13+CHILD_PID],0
cleanup_done:
    ret
unreaped:
    mov edi,74
    jmp exit
close_one:
    test rdi,rdi
    js close_done
    mov eax,3
    syscall
close_done:
    ret
close_nominal_fds:
    mov rbx,EXE_FD
close_next:
    mov rdi,[r13+rbx]
    call close_one
    mov QWORD PTR [r13+rbx],-1
    add rbx,8
    cmp rbx,TIMER_FD
    jbe close_next
    ret
input_invalid:
    mov eax,-1
    jmp stage_refusal
input_space:
    mov eax,-2
    jmp stage_refusal
stage_refusal:
    mov [r13+STATUS],rax
    mov QWORD PTR [r13+EXIT_STATUS],2
    cmp eax,-2
    jne fail
    mov QWORD PTR [r13+EXIT_STATUS],3
    jmp fail
bad_frame:
    mov QWORD PTR [r13+STATUS],-1
    mov QWORD PTR [r13+EXIT_STATUS],4
    jmp fail
timeout:
    mov QWORD PTR [r13+STATUS],-110
    mov QWORD PTR [r13+EXIT_STATUS],4
    jmp fail
io:
    mov [r13+STATUS],rax
    mov QWORD PTR [r13+EXIT_STATUS],4
fail:
    call cleanup_child
    call close_nominal_fds
    movabs rax,0x3152524554414948 /* HIATERR1 */
    mov [r13+ERROR_FRAME],rax
    mov rax,[r13+STAGE]
    mov [r13+ERROR_FRAME+8],rax
    mov rax,[r13+STATUS]
    mov [r13+ERROR_FRAME+16],rax
    mov rax,[r13+DIAG_LEN]
    mov [r13+ERROR_FRAME+24],rax
    mov edi,2
    lea rsi,[r13+ERROR_FRAME]
    mov edx,32
    call failure_write
    cmp QWORD PTR [r13+DIAG_LEN],0
    je failure_end
    mov edi,2
    lea rsi,[r12+NOMINAL]
    mov rdx,[r13+DIAG_LEN]
    call failure_write
failure_end:
    mov rdi,[r13+EXIT_STATUS]
    jmp exit
failure_write:
    test rdx,rdx
    jz failure_write_done
    mov eax,1
    syscall
    cmp rax,-4
    je failure_write
    test rax,rax
    jle failure_write_done
    cmp rax,rdx
    ja failure_write_done
    add rsi,rax
    sub rdx,rax
    jmp failure_write
failure_write_done:
    ret
usage_early:
    mov edi,64
    jmp exit
io_early:
    mov edi,4
exit:
    mov eax,60
    syscall
    ud2
memfd_name: .asciz "hia-typed-coordinator-v6"
admit_name: .asciz "hia-admit-agent-json"
verify_name: .asciz "hia-verify-core-json"
empty: .byte 0
