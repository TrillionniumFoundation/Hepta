/* Independent GNU as reference. Not read by the HIA program or its generator. */
.intel_syntax noprefix
.text
.global both
.type both,@function
.macro tally offset, masked
.if \masked
  vmovdqu8 zmm0{k3}{z},[rdi]
  vpcmpeqb k1{k3},zmm0,zmm1
  vpcmpb k2{k3},zmm0,zmm2,5
.else
  vmovdqu8 zmm0,[rdi+\offset]
  vpcmpeqb k1,zmm0,zmm1
  vpcmpb k2,zmm0,zmm2,5
.endif
  kmovq r8,k1
  kmovq r9,k2
  popcnt r8,r8
  popcnt r9,r9
  add eax,r8d
  add edx,r9d
.endm
both:
  cmp rsi,65535
  jbe .Lcheck
  mov eax,1
  shl rax,32
  ret
.Lcheck:
  xor eax,eax
  test esi,esi
  jnz .Lnonempty
  ret
.Lnonempty:
  test rdi,rdi
  jnz .Lptr
  mov eax,2
  shl rax,32
  ret
.Lptr:
  mov rcx,rdi
  add rcx,rsi
  jnc .Linit
  mov eax,3
  shl rax,32
  ret
.Linit:
  mov edx,NEEDLE
  vpbroadcastb zmm1,edx
  mov edx,192
  vpbroadcastb zmm2,edx
  xor edx,edx
.if WORDS > 1
  cmp esi,64*WORDS
  jb .Lsingle
.Lbig:
  tally 0,0
  tally 64,0
.if WORDS == 4
  tally 128,0
  tally 192,0
.endif
  add rdi,64*WORDS
  sub esi,64*WORDS
  cmp esi,64*WORDS
  jae .Lbig
.endif
.Lsingle:
  cmp esi,64
  jb .Lrest
.Lone:
  tally 0,0
  add rdi,64
  sub esi,64
  cmp esi,64
  jae .Lone
.Lrest:
  test esi,esi
  jz .Lfinish
  mov ecx,esi
  mov r10d,1
  shl r10,cl
  dec r10
  kmovq k3,r10
  tally 0,1
.Lfinish:
  shl edx,16
  or eax,edx
  vzeroupper
  ret
.size both,.-both
.section .note.GNU-stack,"",@progbits
