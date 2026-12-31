.intel_syntax noprefix
.text
.global _start
_start:
 cmp QWORD PTR [rsp], 1
 je .Ljson_profile
 cmp QWORD PTR [rsp], 3
 jne .Lbad
 mov r12, [rsp+16]
 mov r13, [rsp+24]
 sub rsp, 256
 mov rbp, rsp
 mov rsi, r12
 call .Lparse_fd
 mov DWORD PTR [rbp+160], eax
 mov rsi, r13
 call .Lparse_fd
 cmp eax, DWORD PTR [rbp+160]
 je .Lbad
 mov DWORD PTR [rbp+164], eax

 /* The immutable request mapping occupies only the first HIA read buffer. */
 mov edi, DWORD PTR [rbp+160]
 call .Lsealed_stat
 mov rax, [rbp+48]
 cmp rax, 128
 jb .Lbad
 cmp rax, 1025166312
 ja .Lbad
 mov [rbp+184], rax
 mov rsi, rax
 mov r8d, DWORD PTR [rbp+160]
 call .Lmap_readonly
 mov [rbp+176], rax

 /* An empty sealed row descriptor represents projection, without mmap(0). */
 mov edi, DWORD PTR [rbp+164]
 call .Lsealed_stat
 mov rax, [rbp+48]
 cmp rax, 1000000144
 ja .Lbad
 mov [rbp+200], rax
 mov QWORD PTR [rbp+192], 0
 test rax, rax
 jz .Lrow_ready
 cmp rax, 112
 jb .Lbad
 mov rsi, rax
 mov r8d, DWORD PTR [rbp+164]
 call .Lmap_readonly
 mov [rbp+192], rax
.Lrow_ready:
 xor edi, edi
 mov esi, 8388608
 mov edx, 3
 mov r10d, 34
 mov r8, -1
 xor r9d, r9d
 mov eax, 9
 syscall
 cmp rax, -4095
 jae .Lio
 mov [rbp+208], rax
 mov rdi, [rbp+176]
 mov rsi, [rbp+184]
 mov rdx, [rbp+208]
 mov ecx, 8388608
 mov r8, [rbp+192]
 mov r9, [rbp+200]
 cld
 call .Lpolicy
 cmp eax, 8388608
 ja .Lbad
 mov r12d, eax
 mov r13, [rbp+208]
.Lwrite:
 test r12, r12
 jz .Lok
 mov edi, 1
 mov rsi, r13
 mov rdx, r12
 mov eax, 1
 syscall
 cmp rax, -4
 je .Lwrite
 test rax, rax
 jle .Lio
 add r13, rax
 sub r12, rax
 jmp .Lwrite

.Lparse_fd:
 xor edx, edx
 xor ecx, ecx
.Ldigit:
 movzx eax, BYTE PTR [rsi]
 test eax, eax
 jz .Lnumber_end
 cmp ecx, 10
 jae .Lbad
 sub eax, 48
 cmp eax, 9
 ja .Lbad
 imul rdx, rdx, 10
 add rdx, rax
 cmp rdx, 2147483647
 ja .Lbad
 inc rsi
 inc ecx
 jmp .Ldigit
.Lnumber_end:
 cmp edx, 3
 jb .Lbad
 mov eax, edx
 ret

.Lsealed_stat:
 mov esi, 1034
 mov eax, 72
 syscall
 cmp eax, 15
 jne .Lbad
 mov rsi, rbp
 mov eax, 5
 syscall
 test rax, rax
 jne .Lbad
 mov eax, DWORD PTR [rbp+24]
 and eax, 61440
 cmp eax, 32768
 jne .Lbad
 ret

.Lmap_readonly:
 xor edi, edi
 mov edx, 1
 mov r10d, 2
 xor r9d, r9d
 mov eax, 9
 syscall
 cmp rax, -4095
 jae .Lio
 ret

 /* Both ingress shapes invoke this one unchanged HIA body and six-register ABI. */
.Lpolicy:
 sub rsp, 8
 .byte 0xe8
.global service_filter_policy_hole
service_filter_policy_hole:
 .long 0
 add rsp, 8
 ret

.Lok:
 xor edi, edi
 jmp .Lexit
.Lbad:
 mov edi, 2
 jmp .Lexit
.Lio:
 mov edi, 4
.Lexit:
 mov eax, 60
 syscall
 ud2

 /* The original JSON profile bytes remain exact except their fixed call target. */
.Ljson_profile:
 .byte 72,131,60,36,1,15,133,27,1,0,0,49,255,190,0,16
 .byte 0,5,186,3,0,0,0,65,186,34,0,0,0,73,199,192
 .byte 255,255,255,255,69,49,201,184,9,0,0,0,15,5,72,61
 .byte 1,240,255,255,15,131,226,0,0,0,73,137,196,69,49,237
 .byte 49,192,49,255,75,141,52,44,186,1,0,128,0,76,41,234
 .byte 15,5,72,131,248,252,15,132,228,255,255,255,72,133,192,15
 .byte 136,183,0,0,0,15,132,21,0,0,0,73,1,197,73,129
 .byte 253,0,0,128,0,15,135,151,0,0,0,233,192,255,255,255
 .byte 76,137,231,76,137,238,73,141,148,36,0,16,128,0,185,0
 .byte 0,128,0,77,141,132,36,0,16,0,1,65,185,0,0,0
 .byte 4
 call .Lpolicy
 .byte 131,248,254,15,132,99,0,0,0,61,0,0,128,0,15,135
 .byte 78,0,0,0,65,137,198,77,141,188,36,0,16,128,0,77
 .byte 133,246,15,132,48,0,0,0,184,1,0,0,0,191,1,0
 .byte 0,0,76,137,254,76,137,242,15,5,72,131,248,252,15,132
 .byte 219,255,255,255,72,133,192,15,142,41,0,0,0,73,1,199
 .byte 73,41,198,233,199,255,255,255,191,0,0,0,0,233,40,0
 .byte 0,0,191,2,0,0,0,233,30,0,0,0,191,3,0,0
 .byte 0,233,20,0,0,0,191,4,0,0,0,233,10,0,0,0
 .byte 191,64,0,0,0,233,0,0,0,0,184,60,0,0,0,15
 .byte 5,15,11
.section .note.GNU-stack,"",@progbits
