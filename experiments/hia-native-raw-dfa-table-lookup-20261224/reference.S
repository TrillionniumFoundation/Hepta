.text
.globl transition
.type transition,@function
transition:
  cmpq $STATE_COUNT,%rdi
  jae invalid
  cmpq $255,%rsi
  ja invalid
  leaq table(%rip),%rax
  movq (%rax,%rdi,8),%rdx
  cmpl $257,%edx
  je multi
  cmpl %esi,%edx
  jne invalid
  sarq $32,%rdx
  movq %rdx,%rax
  ret
multi:
  shrq $32,%rdx
  addq %rax,%rdx
  cmpl %esi,0(%rdx)
  je first
  cmpl %esi,8(%rdx)
  je second
  cmpl %esi,16(%rdx)
  je third
  cmpl %esi,24(%rdx)
  je fourth
invalid:
  movq $-1,%rax
  ret
first:
  movslq 4(%rdx),%rax
  ret
second:
  movslq 12(%rdx),%rax
  ret
third:
  movslq 20(%rdx),%rax
  ret
fourth:
  movslq 28(%rdx),%rax
  ret
.size transition,.-transition
.p2align 3
table:
.space TABLE_BYTES,0
.section .note.GNU-stack,"",@progbits
