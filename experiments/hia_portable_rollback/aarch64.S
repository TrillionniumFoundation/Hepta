.text
/* Immediately after descriptor checks. x2=ptr, x3=size. */
add x9,x3,#15
and x9,x9,#-16
add x9,x9,#1168
mov x10,sp
subs x11,x10,x9
b.lo .Lbad
cbz x1,.Lout
cmp x0,x10
b.hs .Lout
add x12,x0,x1
cmp x11,x12
b.lo .Lbad
.Lout:
cbz x3,.Lbegin
cmp x2,x10
b.hs .Lbegin
add x12,x2,x3
cmp x11,x12
b.hs .Lbegin
.Lbad:
mov x0,#0x400000000
ret
.Lbegin:
cmp x9,#4096
b.lo .Lready
sub sp,sp,#4096
strb wzr,[sp]
sub x9,x9,#4096
b .Lbegin
.Lready:
mov sp,x11
strb wzr,[sp]
str x2,[sp,#1152]
str x10,[sp,#1160]
mov x13,x2
add x2,sp,#1168
cbz x3,.Lstart
mov x9,xzr
.Lcopy:
ldrb w10,[x13,x9]
strb w10,[x2,x9]
add x9,x9,#1
cmp x9,x3
b.lo .Lcopy
.Lstart:
/* split */
lsr x9,x0,#32
cbnz x9,.Ldone
cbz x3,.Ldone
ldr x13,[sp,#1152]
mov x9,xzr
.Lcommit:
ldrb w10,[x2,x9]
strb w10,[x13,x9]
add x9,x9,#1
cmp x9,x3
b.lo .Lcommit
.Ldone:
ldr x10,[sp,#1160]
mov sp,x10
ret
