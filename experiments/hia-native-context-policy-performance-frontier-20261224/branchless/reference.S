.text
.globl choose_profile
.type choose_profile,@function
choose_profile:
  movzwl %si,%r9d
  movl %esi,%r10d
  shrl $16,%r10d
  movl $768,%eax

  movl %edx,%esi
  cmpq %rdi,%rsi
  seta %al
  imulq %r10,%rsi
  shrq $32,%rdx
  imulq %r9,%rdx
  addq %rsi,%rdx
  orq $-1,%rsi
  testb %al,%al
  cmovneq %rsi,%rdx
  movq %rdx,%r11
  movl $0,%esi
  cmoveq %rsi,%rax

  movl %ecx,%esi
  cmpq %rdi,%rsi
  seta %al
  imulq %r10,%rsi
  shrq $32,%rcx
  imulq %r9,%rcx
  addq %rsi,%rcx
  orq $-1,%rsi
  testb %al,%al
  cmovneq %rsi,%rcx
  cmpq %r11,%rcx
  movl $256,%esi
  cmovbq %rcx,%r11
  cmovbq %rsi,%rax

  movl %r8d,%esi
  cmpq %rdi,%rsi
  seta %al
  imulq %r10,%rsi
  shrq $32,%r8
  imulq %r9,%r8
  addq %rsi,%r8
  orq $-1,%rsi
  testb %al,%al
  cmovneq %rsi,%r8
  cmpq %r11,%r8
  movl $512,%esi
  cmovbq %rsi,%rax
  shrq $8,%rax
  ret
.size choose_profile,.-choose_profile
.section .note.GNU-stack,"",@progbits
