"""Reference instruction sequences. Labels are local to each sequence."""
PREFIX = (
"""cmp rsi,65535
jbe 1f
mov eax,1
shl rax,32
ret
1: test rsi,rsi
jz 3f
test rdi,rdi
jnz 2f
mov eax,2
shl rax,32
ret
2: mov rax,rdi
add rax,rsi
jnc 3f
mov eax,3
shl rax,32
ret
3: cmp rcx,65535
jbe 4f
mov eax,1
shl rax,32
ret
4: test rcx,rcx
jz 7f
test rdx,rdx
jnz 5f
mov eax,2
shl rax,32
ret
5: mov rax,rdx
add rax,rcx
jnc 6f
mov eax,3
shl rax,32
ret
6: test rsi,rsi
jz 7f
cmp rax,rdi
jbe 7f
mov rax,rdi
add rax,rsi
cmp rax,rdx
jbe 7f
mov eax,4
shl rax,32
ret
7: mov r10,rdx
mov r11,rcx
sub rsp,1152""",
"""mov x9,#65535
cmp x1,x9
b.ls 1f
mov x0,#0x100000000
ret
1: cbz x1,3f
cbnz x0,2f
mov x0,#0x200000000
ret
2: adds x10,x0,x1
b.cc 3f
mov x0,#0x300000000
ret
3: cmp x3,x9
b.ls 4f
mov x0,#0x100000000
ret
4: cbz x3,7f
cbnz x2,5f
mov x0,#0x200000000
ret
5: adds x11,x2,x3
b.cc 6f
mov x0,#0x300000000
ret
6: cbz x1,7f
cmp x11,x0
b.ls 7f
cmp x10,x2
b.ls 7f
mov x0,#0x400000000
ret
7: sub sp,sp,#1152""")

def bounds(arm, mutable, word):
    if arm:
        n = "x3" if mutable else "x1"
        if word:
            return (f"cmp {n},#8\nb.hs 1f\nudf #0\n1: sub x10,{n},#8\n"
                    "cmp x9,x10\nb.ls 2f\nudf #0\n2:")
        return f"cmp x9,{n}\nb.lo 1f\nudf #0\n1:"
    n = "r11" if mutable else "rsi"
    if word:
        return (f"cmp {n},8\njae 1f\nud2\n1: mov rcx,{n}\nsub rcx,8\n"
                "cmp rax,rcx\njbe 2f\nud2\n2:")
    return f"cmp rax,{n}\njb 1f\nud2\n1:"

def read(arm, mutable, word):
    if arm:
        base = "x2" if mutable else "x0"
        return ("ldr x9" if word else "ldrb w9")+f",[{base},x9]"
    base = "r10" if mutable else "rdi"
    return ("mov rax," if word else "movzx eax,BYTE PTR ")+f"[{base}+rax]"

def write(arm, word):
    if arm:
        return "str x11,[x2,x9]" if word else "strb w11,[x2,x9]"
    return "mov [r10+rax],rdx" if word else "mov [r10+rax],dl"

def range_guard(arm, mutable):
    if arm:
        idx, n = ("x9", "x3") if mutable else ("x10", "x1")
        return (f"cmp {idx},{n}\nb.ls 1f\nudf #0\n1: sub x12,{n},{idx}\n"
                "cmp x11,x12\nb.ls 2f\nudf #0\n2:")
    idx, n = ("rax","r11") if mutable else ("rcx","rsi")
    return (f"cmp {idx},{n}\njbe 1f\nud2\n1: mov r8,{n}\nsub r8,{idx}\n"
            "cmp rdx,r8\njbe 2f\nud2\n2:")

BULK_COPY = (
"""test rdx,rdx
jz 2f
1: mov r8b,[rdi+rcx]
mov [r10+rax],r8b
inc rcx
inc rax
dec rdx
jnz 1b
2:""",
"""cbz x11,2f
1: ldrb w12,[x0,x10]
strb w12,[x2,x9]
add x10,x10,#1
add x9,x9,#1
subs x11,x11,#1
b.ne 1b
2:""")
BULK_FILL = (
"""test rdx,rdx
jz 2f
1: mov [r10+rax],cl
inc rax
dec rdx
jnz 1b
2:""",
"""cbz x11,2f
1: strb w10,[x2,x9]
add x9,x9,#1
subs x11,x11,#1
b.ne 1b
2:""")
