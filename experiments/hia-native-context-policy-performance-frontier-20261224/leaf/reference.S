.text
.globl choose_profile
.type choose_profile,@function
choose_profile:
  movzwl %si,%r9d
  movl %esi,%r10d
  shrl $16,%r10d
  movl $3,%eax
  orq $-1,%r11

  movl %edx,%esi
  cmpq %rdi,%rsi
  ja after0
  imulq %r10,%rsi
  shrq $32,%rdx
  imulq %r9,%rdx
  addq %rdx,%rsi
  movq %rsi,%r11
  xorl %eax,%eax
after0:
  movl %ecx,%esi
  cmpq %rdi,%rsi
  ja after1
  imulq %r10,%rsi
  shrq $32,%rcx
  imulq %r9,%rcx
  addq %rcx,%rsi
  cmpq %r11,%rsi
  jae after1
  movq %rsi,%r11
  movl $1,%eax
after1:
  movl %r8d,%esi
  cmpq %rdi,%rsi
  ja after2
  imulq %r10,%rsi
  shrq $32,%r8
  imulq %r9,%r8
  addq %r8,%rsi
  cmpq %r11,%rsi
  jae after2
  movl $2,%eax
after2:
  ret
.size choose_profile,.-choose_profile
.section .note.GNU-stack,"",@progbits
