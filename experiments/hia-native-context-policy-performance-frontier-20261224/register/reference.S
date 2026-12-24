.text
.globl choose_profile
.type choose_profile,@function
choose_profile:
  movzwl %si,%r9d
  shrl $16,%esi

  movl %edx,%r10d
  shrq $32,%rdx
  imulq %r9,%rdx
  movq %r10,%r11
  imulq %rsi,%r11
  addq %r11,%rdx
  xorl %eax,%eax
  cmpq %rdi,%r10
  movq $-1,%r10
  cmovaq %r10,%rdx
  seta %al
  leal (%rax,%rax,2),%eax

  movl %ecx,%r10d
  shrq $32,%rcx
  imulq %r9,%rcx
  movq %r10,%r11
  imulq %rsi,%r11
  addq %r11,%rcx
  cmpq %rdi,%r10
  movq $-1,%r10
  cmovaq %r10,%rcx
  cmpq %rdx,%rcx
  cmovbq %rcx,%rdx
  movl $1,%r10d
  cmovbq %r10,%rax

  movl %r8d,%r10d
  shrq $32,%r8
  imulq %r9,%r8
  imulq %r10,%rsi
  addq %rsi,%r8
  movl $2,%r11d
  cmpq %rdx,%r8
  cmovaeq %rax,%r11
  cmpq %rdi,%r10
  cmovbeq %r11,%rax
  ret
.size choose_profile,.-choose_profile
.section .note.GNU-stack,"",@progbits
