/* Immutable HIAWSC01 input and private HIA-owned ZIP span state.
 * The mechanical carrier writes only HIA-admitted spans, in bounded writes.
 * No archive parsing, Python, host library, child execution or writable code.
 */
.intel_syntax noprefix
.text
.global _start, archive_hole
.equ WORK,4096
.equ WORK_BYTES,262144
.equ INPUT,266240
.equ RAW_LIMIT,1078067328
.equ INPUT_CAP,1078071296
.equ OUTPUT,1078337536
.equ OUTPUT_CAP,4096
.equ MAP_BYTES,1078341632
.equ ZIP_LIMIT,1079115776
.equ MAX_CALLS,1166

_start:
 cmp QWORD PTR [rsp],1
 jne usage_exit
 xor edi,edi
 movabs rsi,MAP_BYTES
 mov edx,3
 mov r10d,0x22
 mov r8,-1
 xor r9d,r9d
 mov eax,9
 syscall
 cmp rax,-4095
 jae io_exit
 mov rbp,rax
 movabs r12,INPUT
 add r12,rbp
 movabs r14,OUTPUT
 add r14,rbp
 mov QWORD PTR [rbp+256],1
 mov edi,13
 lea rsi,[rbp+256]
 xor edx,edx
 mov r10d,8
 mov eax,13
 syscall
 test rax,rax
 js io_exit
 xor r13d,r13d
read_next:
 xor edi,edi
 lea rsi,[r12+r13]
 movabs rdx,RAW_LIMIT+1
 sub rdx,r13
 xor eax,eax
 syscall
 cmp rax,-4
 je read_next
 test rax,rax
 js io_exit
 jz read_done
 add r13,rax
 movabs rdx,RAW_LIMIT
 cmp r13,rdx
 ja space_exit
 jmp read_next
read_done:
 mov rdi,r12
 movabs rsi,INPUT_CAP
 mov edx,1
 mov eax,10
 syscall
 test rax,rax
 js io_exit
next_span:
 inc QWORD PTR [rbp+24]
 cmp QWORD PTR [rbp+24],MAX_CALLS
 ja policy_exit
 mov rdi,r12
 mov rsi,r13
 mov rdx,r14
 mov ecx,OUTPUT_CAP
 lea r8,[rbp+WORK]
 mov r9d,WORK_BYTES
 .byte 0xe8
archive_hole: .long 0
 cmp rax,64
 jb policy_exit
 cmp rax,OUTPUT_CAP
 ja policy_exit
 mov [rbp+32],rax
 movabs rax,0x31304f5357414948
 cmp [r14],rax
 jne policy_exit
 mov rax,[r14+48]
 or rax,[r14+56]
 jnz policy_exit
 mov rax,[r14+32]
 test rax,rax
 jz policy_exit
 movabs rdx,ZIP_LIMIT
 cmp rax,rdx
 ja policy_exit
 mov rcx,[r14+40]
 cmp rcx,5
 jb policy_exit
 cmp rcx,388
 ja policy_exit
 cmp QWORD PTR [rbp],0
 jne check_totals
 mov [rbp],rax
 mov [rbp+16],rcx
check_totals:
 cmp [rbp],rax
 jne policy_exit
 cmp [rbp+16],rcx
 jne policy_exit
 mov rcx,[r14+8]
 mov r8,[r14+16]
 mov rdx,[r14+24]
 cmp rcx,3
 ja policy_exit
 test rcx,rcx
 jz finished
 cmp rcx,1
 je output_span
 cmp QWORD PTR [rbp+32],64
 jne policy_exit
 cmp rcx,2
 je input_span
 cmp r8,WORK_BYTES
 ja policy_exit
 mov eax,WORK_BYTES
 sub rax,r8
 cmp rdx,rax
 ja policy_exit
 lea rsi,[rbp+WORK]
 add rsi,r8
 jmp span_ready
input_span:
 cmp r8,r13
 ja policy_exit
 mov rax,r13
 sub rax,r8
 cmp rdx,rax
 ja policy_exit
 lea rsi,[r12+r8]
 jmp span_ready
output_span:
 cmp r8,64
 jne policy_exit
 mov rax,[rbp+32]
 sub rax,64
 cmp rdx,rax
 jne policy_exit
 lea rsi,[r14+64]
span_ready:
 mov rax,[rbp]
 sub rax,[rbp+8]
 cmp rdx,rax
 ja policy_exit
 mov [rbp+40],rsi
 mov [rbp+48],rdx
write_next:
 cmp QWORD PTR [rbp+48],0
 je next_span
 mov edi,1
 mov rsi,[rbp+40]
 mov rdx,[rbp+48]
 cmp rdx,65536
 jbe write_size
 mov edx,65536
write_size:
 mov eax,1
 syscall
 cmp rax,-4
 je write_next
 test rax,rax
 jle io_exit
 add [rbp+40],rax
 sub [rbp+48],rax
 add [rbp+8],rax
 jmp write_next
finished:
 or r8,rdx
 jnz policy_exit
 cmp QWORD PTR [rbp+32],64
 jne policy_exit
 mov rax,[rbp+8]
 cmp rax,[rbp]
 jne policy_exit
 xor edi,edi
 jmp exit
usage_exit:
 mov edi,64
 jmp exit
policy_exit:
 mov edi,65
 jmp exit
space_exit:
 mov edi,17
 jmp exit
io_exit:
 mov edi,74
exit:
 mov eax,60
 syscall
 ud2
.section .note.GNU-stack,"",@progbits
