; Independent Microsoft caller; HIA divide supplied only as original COFF object.
.const
ALIGN 16
marker6 QWORD 01122334400000006h,05566778800000006h
marker7 QWORD 01122334400000007h,05566778800000007h
marker8 QWORD 01122334400000008h,05566778800000008h
marker9 QWORD 01122334400000009h,05566778800000009h
marker10 QWORD 0112233440000000ah,0556677880000000ah
marker11 QWORD 0112233440000000bh,0556677880000000bh
marker12 QWORD 0112233440000000ch,0556677880000000ch
marker13 QWORD 0112233440000000dh,0556677880000000dh
marker14 QWORD 0112233440000000eh,0556677880000000eh
marker15 QWORD 0112233440000000fh,0556677880000000fh
.code
PUBLIC observe_win64_divide
observe_win64_divide PROC FRAME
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
    sub rsp,232
    .allocstack 232
    movdqa XMMWORD PTR [rsp+64],xmm6
    .savexmm128 xmm6,64
    movdqa XMMWORD PTR [rsp+80],xmm7
    .savexmm128 xmm7,80
    movdqa XMMWORD PTR [rsp+96],xmm8
    .savexmm128 xmm8,96
    movdqa XMMWORD PTR [rsp+112],xmm9
    .savexmm128 xmm9,112
    movdqa XMMWORD PTR [rsp+128],xmm10
    .savexmm128 xmm10,128
    movdqa XMMWORD PTR [rsp+144],xmm11
    .savexmm128 xmm11,144
    movdqa XMMWORD PTR [rsp+160],xmm12
    .savexmm128 xmm12,160
    movdqa XMMWORD PTR [rsp+176],xmm13
    .savexmm128 xmm13,176
    movdqa XMMWORD PTR [rsp+192],xmm14
    .savexmm128 xmm14,192
    movdqa XMMWORD PTR [rsp+208],xmm15
    .savexmm128 xmm15,208
    .endprolog
    mov [rsp+32],r8
    mov [rsp+40],rsp
    stmxcsr DWORD PTR [rsp+48]
    fnstcw WORD PTR [rsp+52]
    cld
    mov r11,rcx
    mov rcx,rdx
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
    movdqa xmm6,XMMWORD PTR [marker6]
    movdqa xmm7,XMMWORD PTR [marker7]
    movdqa xmm8,XMMWORD PTR [marker8]
    movdqa xmm9,XMMWORD PTR [marker9]
    movdqa xmm10,XMMWORD PTR [marker10]
    movdqa xmm11,XMMWORD PTR [marker11]
    movdqa xmm12,XMMWORD PTR [marker12]
    movdqa xmm13,XMMWORD PTR [marker13]
    movdqa xmm14,XMMWORD PTR [marker14]
    movdqa xmm15,XMMWORD PTR [marker15]
    call r11
    pushfq
    pop r11
    mov r10,[rsp+32]
    mov [r10+272],r11
    mov [r10],rax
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
    movdqu XMMWORD PTR [r10+112],xmm6
    movdqu XMMWORD PTR [r10+128],xmm7
    movdqu XMMWORD PTR [r10+144],xmm8
    movdqu XMMWORD PTR [r10+160],xmm9
    movdqu XMMWORD PTR [r10+176],xmm10
    movdqu XMMWORD PTR [r10+192],xmm11
    movdqu XMMWORD PTR [r10+208],xmm12
    movdqu XMMWORD PTR [r10+224],xmm13
    movdqu XMMWORD PTR [r10+240],xmm14
    movdqu XMMWORD PTR [r10+256],xmm15
    mov r11d,DWORD PTR [rsp+48]
    mov DWORD PTR [r10+280],r11d
    stmxcsr DWORD PTR [r10+284]
    movzx r11d,WORD PTR [rsp+52]
    mov WORD PTR [r10+288],r11w
    fnstcw WORD PTR [r10+290]
    cld
    movdqa xmm6,XMMWORD PTR [rsp+64]
    movdqa xmm7,XMMWORD PTR [rsp+80]
    movdqa xmm8,XMMWORD PTR [rsp+96]
    movdqa xmm9,XMMWORD PTR [rsp+112]
    movdqa xmm10,XMMWORD PTR [rsp+128]
    movdqa xmm11,XMMWORD PTR [rsp+144]
    movdqa xmm12,XMMWORD PTR [rsp+160]
    movdqa xmm13,XMMWORD PTR [rsp+176]
    movdqa xmm14,XMMWORD PTR [rsp+192]
    movdqa xmm15,XMMWORD PTR [rsp+208]
    add rsp,232
    pop r15
    pop r14
    pop r13
    pop r12
    pop rsi
    pop rdi
    pop rbp
    pop rbx
    ret
observe_win64_divide ENDP
END
