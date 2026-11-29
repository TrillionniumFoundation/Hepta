/* Mechanical bounded stdin/output transport. HIA owns the complete request,
 * package validation, digest binding and replacement bytes. The three views
 * are disjoint; input and completed output become read-only. */
.intel_syntax noprefix
.text
.global _start, release_hole
.equ WORK,4096
.equ WORK_BYTES,262144
.equ INPUT,266240
.equ RAW_LIMIT,272629888
.equ INPUT_CAP,272633856
.equ OUTPUT,272900096
.equ OUTPUT_CAP,268435456
.equ MAP_BYTES,541335552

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
 mov rdi,r12
 mov rsi,r13
 movabs rdx,OUTPUT
 add rdx,rbp
 movabs rcx,OUTPUT_CAP
 lea r8,[rbp+WORK]
 mov r9d,WORK_BYTES
 .byte 0xe8
release_hole: .long 0
 mov edx,0xfffffffd
 cmp rax,rdx
 jae policy_exit
 cmp rax,24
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
