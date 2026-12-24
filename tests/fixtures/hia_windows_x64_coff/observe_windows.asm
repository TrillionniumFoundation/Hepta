; Independent Microsoft x64 caller/observer. HIA bodies are external COFF objects.
; The observer itself has ordinary MASM unwind records; the HIA leaves do not.
.code
PUBLIC observe_win64_leaf
observe_win64_leaf PROC FRAME
    push rbx
    .pushreg rbx
    push rbp
    .pushreg rbp
    push rdi
    .pushreg rdi
    push rsi
    .pushreg rsi
    push r12
    .pushreg r12
    push r13
    .pushreg r13
    push r14
    .pushreg r14
    push r15
    .pushreg r15
    sub rsp,56
    .allocstack 56
    .endprolog
    ; Entry: fn=RCX, a=RDX, b=R8, c=R9, d=[entry RSP+40],
    ; row=[entry RSP+48]. The saved frame is 120 bytes; align before CALL.
    mov r11,rcx
    mov rcx,rdx
    mov rdx,r8
    mov r8,r9
    mov r9,[rsp+160]
    mov rax,[rsp+168]
    mov [rsp+32],rax
    mov [rsp+40],rsp
    mov QWORD PTR [rsp+0],12345670h
    mov QWORD PTR [rsp+8],12345671h
    mov QWORD PTR [rsp+16],12345672h
    mov QWORD PTR [rsp+24],12345673h
    mov rbx,09e3779b900000001h
    mov rbp,09e3779b900000002h
    mov rdi,09e3779b900000003h
    mov rsi,09e3779b900000004h
    mov r12,09e3779b900000005h
    mov r13,09e3779b900000006h
    mov r14,09e3779b900000007h
    mov r15,09e3779b900000008h
    call r11
    mov r10,[rsp+32]
    mov [r10+0],rax
    mov [r10+8],rbx
    mov [r10+16],rbp
    mov [r10+24],rdi
    mov [r10+32],rsi
    mov [r10+40],r12
    mov [r10+48],r13
    mov [r10+56],r14
    mov [r10+64],r15
    mov r11,rsp
    sub r11,[rsp+40]
    mov [r10+72],r11
    mov r11,[rsp+0]
    mov [r10+80],r11
    mov r11,[rsp+8]
    mov [r10+88],r11
    mov r11,[rsp+16]
    mov [r10+96],r11
    mov r11,[rsp+24]
    mov [r10+104],r11
    add rsp,56
    pop r15
    pop r14
    pop r13
    pop r12
    pop rsi
    pop rdi
    pop rbp
    pop rbx
    ret
observe_win64_leaf ENDP
END
