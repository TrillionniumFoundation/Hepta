.text
.globl proc
.seh_proc proc
proc:
 stp x29,x30,[sp,#-16]!
 .seh_save_fplr_x 16
 mov x29,sp
 .seh_set_fp
 sub sp,sp,#1,lsl#12
 .seh_stackalloc 4096
 str xzr,[sp]
 .seh_nop
 .seh_endprologue
 add w0,w0,w1
 cbnz w0,test
 .seh_startepilogue
 mov sp,x29
 .seh_set_fp
 ldp x29,x30,[sp],#16
 .seh_save_fplr_x 16
 .seh_endepilogue
 ret
test:
 .seh_startepilogue
 mov sp,x29
 .seh_set_fp
 ldp x29,x30,[sp],#16
 .seh_save_fplr_x 16
 .seh_endepilogue
 ret
.seh_endproc
