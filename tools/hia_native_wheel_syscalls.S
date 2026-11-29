/* Fixed transport only: captures argv/stdin, freezes input, calls the two
 * source-bound HIA owners and writes their complete admitted result.
 * HIA owns arguments, all package admission and every wheel/record byte.
 * No file lookup, subprocess, host library, executable input or W+X map.
 */
.intel_syntax noprefix
.text
.global _start, request_hole, archive_hole
.equ WORK,4096
.equ WORK_BYTES,262144
.equ INPUT,266240
.equ INPUT_CAP,268439552
.equ OUTPUT,268705792
.equ OUTPUT_CAP,269484032
.equ MAP_BYTES,538189824
.equ RAW_LIMIT,268435456
.equ ARGS,512

_start:
 mov r15,rsp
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
 /* SIGPIPE becomes a checked write failure. */
 mov QWORD PTR [rbp+256],1
 mov edi,13
 lea rsi,[rbp+256]
 xor edx,edx
 mov r10d,8
 mov eax,13
 syscall
 test rax,rax
 js io_exit
 mov rax,[r15]
 dec rax
 mov [rbp+ARGS],rax
 xor r8d,r8d
 xor r9d,r9d
 cmp rax,1
 jb args_ready
 mov rsi,[r15+16]
copy_arg1:
 cmp r8,65
 jae arg1_done
 mov al,[rsi+r8]
 test al,al
 jz arg1_done
 mov [rbp+ARGS+24+r8],al
 inc r8
 jmp copy_arg1
arg1_done:
 cmp QWORD PTR [rbp+ARGS],2
 jb args_ready
 mov rsi,[r15+24]
 lea rdi,[rbp+ARGS+24]
 add rdi,r8
copy_arg2:
 cmp r9,65
 jae args_ready
 mov al,[rsi+r9]
 test al,al
 jz args_ready
 mov [rdi+r9],al
 inc r9
 jmp copy_arg2
args_ready:
 mov [rbp+ARGS+8],r8
 mov [rbp+ARGS+16],r9
 lea rdi,[rbp+ARGS]
 lea rsi,[r8+r9+24]
 mov rdx,r12
 mov ecx,64
 xor r8d,r8d
 xor r9d,r9d
 .byte 0xe8
request_hole: .long 0
 cmp rax,64
 jne usage_exit
 xor r13d,r13d
read_next:
 xor edi,edi
 lea rsi,[r12+r13+64]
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
 mov [r12+16],r13
 add r13,64
 mov rdi,r12
 movabs rsi,INPUT_CAP
 mov edx,1
 mov eax,10
 syscall
 test rax,rax
 js io_exit
 mov rdi,r12
 mov rsi,r13
 movabs rdx,OUTPUT
 add rdx,rbp
 movabs rcx,OUTPUT_CAP
 lea r8,[rbp+WORK]
 mov r9d,WORK_BYTES
 .byte 0xe8
archive_hole: .long 0
 mov edx,0xfffffffd
 cmp rax,rdx
 jae policy_exit
 cmp rax,32
 jb policy_exit
 mov r14,rax
 movabs rdi,OUTPUT
 add rdi,rbp
 movabs rsi,OUTPUT_CAP
 mov edx,1
 mov eax,10
 syscall
 test rax,rax
 js io_exit
 xor r15d,r15d
write_next:
 cmp r15,r14
 jae success
 mov edi,1
 movabs rsi,OUTPUT
 add rsi,rbp
 add rsi,r15
 mov rdx,r14
 sub rdx,r15
 mov eax,1
 syscall
 cmp rax,-4
 je write_next
 test rax,rax
 jle io_exit
 add r15,rax
 jmp write_next
success:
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
