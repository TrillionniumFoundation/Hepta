/* Fixed sealed byte transport for the complete public selfhost HIA owner.
 * No program schema, JSON, source syntax, lowering or diagnostic decisions
 * exist here. One HIA policy controls every continuation and final packet.
 * Embedded roles, pins and the immutable transport are bound by its HIA
 * packer. The original D and E executables run without a path or runtime. */
.intel_syntax noprefix
.text
.global _start
.global owner_call_hole, public_address_hole, public_length_hole
.global nominal_address_hole, nominal_length_hole, binding_address_hole
.equ MIB, 1048576
.equ WIRE_LIMIT, 8*MIB
.equ FRAME_LIMIT, 96+17*MIB
.equ OUT_LIMIT, 18*MIB
.equ RAW, 0
.equ CAPTURE, 8*MIB+4096
.equ PROJECT, CAPTURE
.equ NOMINAL, CAPTURE
.equ RESULT, CAPTURE+OUT_LIMIT
.equ STATE, RESULT+OUT_LIMIT
.equ META, STATE+32*MIB
.equ MAP_BYTES, META+4096
/* Private transport words never overlap the HIA policy workspace. */
.equ STAGE, 0
.equ STATUS, 8
.equ RAW_LEN, 16
.equ CURRENT_PTR, 24
.equ CURRENT_LEN, 32
.equ ROLE, 40
.equ RESULT_LEN, 48
.equ STEPS, 56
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
.equ ERROR_FRAME, 640
.equ TIMER_VALUE, 704
.equ SIGNAL_ZERO, 768
.equ SIGNAL_ACTION, 800
.equ LIMIT_VALUES, 832
.equ PUBLIC_FD, 960
.equ NOMINAL_FD, 968
.equ OWNER_META, 131072
.equ OWNER_STATUS, OWNER_META+8
.equ OWNER_SIZE, OWNER_META+16
.equ OWNER_EXIT, OWNER_META+24
.equ OWNER_BINDING, 131200

_start:
    cmp QWORD PTR [rsp],1
    jne usage_early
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
    mov QWORD PTR [r13+PUBLIC_FD],-1
    mov QWORD PTR [r13+NOMINAL_FD],-1
    mov QWORD PTR [r13+SIGNAL_ACTION],1
    mov eax,13
    mov edi,13
    lea rsi,[r13+SIGNAL_ACTION]
    xor edx,edx
    mov r10d,8
    syscall
    test rax,rax
    jne io
    mov QWORD PTR [r13+SIGNAL_ACTION],0
    mov eax,13
    mov edi,17
    lea rsi,[r13+SIGNAL_ACTION]
    xor edx,edx
    mov r10d,8
    syscall
    test rax,rax
    jne io
    mov eax,39
    syscall
    cmp rax,1
    jle io
    mov [r13+OWN_PID],rax
    call monotonic_now
    mov rax,[r13+NOW]
    add rax,30
    jc io
    mov [r13+DEADLINE],rax
    mov rax,[r13+NOW+8]
    mov [r13+DEADLINE+8],rax
    mov eax,283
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
    /* Packer supplies two copies of the exact compiler+contract identity.
     * Equality and the nonzero identity checks belong to the HIA policy. */
    .byte 0x48,0x8d,0x35
binding_address_hole: .long 0
    lea rdi,[r12+STATE+OWNER_BINDING]
    mov ecx,128
    cld
    rep movsb
    lea rdi,[rip+memfd_name]
    call make_memfd
    mov [r13+PUBLIC_FD],rax
    mov rdi,rax
    .byte 0x48,0x8d,0x35
public_address_hole: .long 0
    .byte 0xba
public_length_hole: .long 0
    call write_exact
    mov rdi,[r13+PUBLIC_FD]
    mov esi,0x140
    call seal_fd
    lea rdi,[rip+memfd_name]
    call make_memfd
    mov [r13+NOMINAL_FD],rax
    mov rdi,rax
    .byte 0x48,0x8d,0x35
nominal_address_hole: .long 0
    .byte 0xba
nominal_length_hole: .long 0
    call write_exact
    mov rdi,[r13+NOMINAL_FD]
    mov esi,0x140
    call seal_fd
read_raw:
    call check_deadline
    mov DWORD PTR [r13+POLL_ROWS],0
    mov DWORD PTR [r13+POLL_ROWS+4],1
    mov rax,[r13+TIMER_FD]
    mov DWORD PTR [r13+POLL_ROWS+8],eax
    mov DWORD PTR [r13+POLL_ROWS+12],1
read_poll:
    mov eax,7
    lea rdi,[r13+POLL_ROWS]
    mov esi,2
    mov edx,-1
    syscall
    cmp rax,-4
    je read_poll
    test rax,rax
    jle io
    test WORD PTR [r13+POLL_ROWS+6],0x28
    jnz io
    test WORD PTR [r13+POLL_ROWS+14],0x28
    jnz io
    test WORD PTR [r13+POLL_ROWS+14],1
    jnz timeout
    test WORD PTR [r13+POLL_ROWS+6],0x11
    jz io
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
    mov [r13+CURRENT_PTR],r12
    mov rax,[r13+RAW_LEN]
    mov [r13+CURRENT_LEN],rax
owner_loop:
    call check_deadline
    inc QWORD PTR [r13+STEPS]
    cmp QWORD PTR [r13+STEPS],5
    ja bad_frame
    mov rax,[r12+STATE+OWNER_META]
    inc rax
    mov [r13+STAGE],rax
    mov rdi,[r13+CURRENT_PTR]
    mov rsi,[r13+CURRENT_LEN]
    lea rdx,[r12+RESULT]
    mov ecx,OUT_LIMIT
    lea r8,[r12+STATE]
    mov r9d,32*MIB
    .byte 0xe8
owner_call_hole: .long 0
    mov eax,eax
    cmp eax,1
    jb stage_refusal
    cmp eax,4
    ja stage_refusal
    mov [r13+ROLE],rax
    mov rbx,[r12+STATE+OWNER_SIZE]
    mov [r13+RESULT_LEN],rbx
    cmp eax,4
    je completed
    cmp rbx,WIRE_LIMIT
    ja bad_frame
    mov rax,[r13+PUBLIC_FD]
    cmp QWORD PTR [r13+ROLE],1
    je executable_ready
    mov rax,[r13+NOMINAL_FD]
executable_ready:
    mov [r13+EXE_FD],rax
    mov rdi,[r13+INPUT_FD]
    call close_one
    mov QWORD PTR [r13+INPUT_FD],-1
    lea rdi,[rip+memfd_name]
    call make_memfd
    mov [r13+INPUT_FD],rax
    mov rdi,rax
    lea rsi,[r12+RESULT]
    mov rdx,[r13+RESULT_LEN]
    call write_exact
    mov rdi,[r13+INPUT_FD]
    mov esi,0x100
    call seal_fd
    call run_nominal
    mov [r12+STATE+OWNER_STATUS],rax
    mov rdi,[r13+OUTPUT_FD]
    lea rsi,[r12+CAPTURE]
    mov edx,FRAME_LIMIT
    call read_sealed_fd
    mov [r13+CURRENT_LEN],rax
    lea rax,[r12+CAPTURE]
    mov [r13+CURRENT_PTR],rax
    jmp owner_loop
completed:
    cmp rbx,96
    jb bad_frame
    cmp rbx,FRAME_LIMIT+224
    ja bad_frame
    mov rax,[r12+STATE+OWNER_EXIT]
    test rax,rax
    je final_status_ready
    cmp rax,2
    jne bad_frame
final_status_ready:
    mov [r13+EXIT_STATUS],rax
    call check_deadline
    call close_nominal_fds
    mov edi,1
    lea rsi,[r12+RESULT]
    mov rdx,[r13+RESULT_LEN]
    call write_exact
    mov rdi,[r13+EXIT_STATUS]
    jmp exit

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

/* One trusted embedded D or E child at a time, fixed argv0 and empty env.
 * The absolute deadline covers the complete HIA-selected continuation. */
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
    lea rax,[rip+public_name]
    cmp QWORD PTR [r13+ROLE],1
    je nominal_name_ready
    lea rax,[rip+admit_name]
    cmp QWORD PTR [r13+ROLE],2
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
    mov eax,64+16*MIB
    cmp QWORD PTR [r13+ROLE],1
    jne child_limit_ready
    mov eax,96+17*MIB
child_limit_ready:
    mov [r13+LIMIT_VALUES],rax
    mov [r13+LIMIT_VALUES+8],rax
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
/* Only one fixed child can exist here. Both source-bound D and E perform
 * no fork. Outer component ownership still independently checks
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
    mov rbx,INPUT_FD
close_next:
    mov rdi,[r13+rbx]
    call close_one
    mov QWORD PTR [r13+rbx],-1
    add rbx,8
    cmp rbx,TIMER_FD
    jbe close_next
    mov rdi,[r13+PUBLIC_FD]
    call close_one
    mov QWORD PTR [r13+PUBLIC_FD],-1
    mov rdi,[r13+NOMINAL_FD]
    call close_one
    mov QWORD PTR [r13+NOMINAL_FD],-1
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
    movabs rax,0x3152524550414948 /* HIAPERR1 */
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
memfd_name: .asciz "hia-public-selfhost-owner"
public_name: .asciz "hia-public-selfhost"
admit_name: .asciz "hia-admit-agent-json"
verify_name: .asciz "hia-verify-core-json"
empty: .byte 0
