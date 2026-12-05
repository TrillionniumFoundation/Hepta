/* Mechanical argument capture and bounded mkdirat for the HIA bootstrap-root profile.
 * HIA selects every prefix, mode, retry transition and final custody check.
 * The original argv is never edited. No parent traversal policy lives here.
 */
.text
.equ ROOT_PATH, 106496
.equ ROOT_PATH_BYTES, ROOT_PATH + 4096
.Lboot_root_error:
 test rax, rax
 jns .Lrefused
 jmp .Lboot_result

.Lboot_root_argument:
 mov rsi, [r15+16]
 xor eax, eax
.Lboot_root_argument_length:
 cmp BYTE PTR [rsi+rax], 0
 je .Lboot_root_argument_ready
 inc rax
 cmp rax, 4083
 jb .Lboot_root_argument_length
 jmp .Lrefused
.Lboot_root_argument_ready:
 mov r12, rax
 lea rdi, [rbp+OBS+64]
 mov rcx, rax
 rep movsb
 mov rax, r12
 jmp .Lboot_payload

/* Retain exactly the HIA-selected argv prefix in a disjoint fixed span. */
.Lboot_root_retain:
 xor r13d, r13d
 lea rdi, [rbp+ROOT_PATH]
 jmp .Lboot_root_span
.Lboot_root_prefix:
 mov r13, [rbp+COMMAND+80]
 cmp r13, 511
 ja .Lrefused
 lea rdi, [rbp+SCRATCH]
.Lboot_root_span:
 mov r12, [rbp+COMMAND+72]
 test r12, r12
 jz .Lrefused
 cmp r12, 4082
 ja .Lrefused
 mov rsi, [r15+16]
 xor ecx, ecx
.Lboot_root_prefix_copy:
 cmp rcx, r12
 jae .Lboot_root_prefix_ready
 mov al, BYTE PTR [rsi+rcx]
 test al, al
 jz .Lrefused
 mov BYTE PTR [rdi+rcx], al
 inc rcx
 jmp .Lboot_root_prefix_copy
.Lboot_root_prefix_ready:
 mov BYTE PTR [rdi+r12], 0
 cmp QWORD PTR [rbp+CURRENT], 30
 jne .Lboot_root_mkdir_ready
 mov [rbp+ROOT_PATH_BYTES], r12
 jmp .Lnext
.Lboot_root_mkdir_ready:
 mov edi, -100
 lea rsi, [rbp+SCRATCH]
 mov rdx, r13
.Lboot_root_prefix_call:
 mov eax, 258
 syscall
 cmp rax, -4
 je .Lboot_root_prefix_call
 jmp .Lboot_result
