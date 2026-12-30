# Fixed Linux x86-64 test caller for HIA f0(readbuf,mutbuf,mutbuf) -> u32.
# No file I/O. One record on standard input, one on standard output.
.intel_syntax noprefix
.text
.globl _start
.equ frame, 0x4000000
.equ input_max, 65536
.equ output_max, 4194304
.equ work_max, 268435456
_start:
    mov esi, frame
    mov edx, 32
    call .Lreceive
    mov r12d, frame
    cmp DWORD PTR [r12], 0
    jne .Lfail
    cmp DWORD PTR [r12+4], 0x5aa5544a
    jne .Lfail
    mov r13, [r12+8]
    cmp r13, input_max
    ja .Lfail
    mov r14, [r12+16]
    cmp r14, output_max
    ja .Lfail
    mov r15, [r12+24]
    cmp r15, work_max
    ja .Lfail
    lea rbx, [r13+r14+96]
    add rbx, r15
    lea rsi, [r12+32]
    lea rdx, [rbx-32]
    call .Lreceive

    # Frame is header, marker, input, marker, output, marker, scratch, marker.
    lea rdi, [r12+48]
    mov rsi, r13
    lea rdx, [rdi+r13+16]
    mov rcx, r14
    lea r8, [rdx+r14+16]
    mov r9, r15
    push r12
    push rbx
    call .Lhia
    pop rdx
    pop rsi
    mov [rsi], eax

.Lsend:
    mov eax, 1
    mov edi, 1
    syscall
    test rax, rax
    jle .Lfail
    add rsi, rax
    sub rdx, rax
    jne .Lsend
    xor edi, edi
    jmp .Lexit

.Lreceive:
    xor eax, eax
    xor edi, edi
    syscall
    test rax, rax
    jle .Lfail
    add rsi, rax
    sub rdx, rax
    jne .Lreceive
    ret
.Lfail:
    mov edi, 2
.Lexit:
    mov eax, 60
    syscall
    ud2

# Append the exact flat image at this label. The local branch has no relocation.
.Lhia:
