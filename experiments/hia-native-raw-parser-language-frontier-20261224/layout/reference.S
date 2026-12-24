.text
.globl raw_step
.type raw_step,@function
raw_step:
  movq %rdi,%rax
  shrq $50,%rax
  jne invalid
  cmpq $255,%rsi
  ja invalid
  movl %edi,%edx
  andl $1023,%edx
  cmpl $2,%edx
  jbe special
normal:
  cmpl $STATE_COUNT,%edx
  jae invalid
  leaq table(%rip),%r8
  movq (%r8,%rdx,8),%rax
  cmpl $257,%eax
  je multi
  cmpl %esi,%eax
  jne invalid
  sarq $32,%rax
  jmp pack
multi:
  shrq $32,%rax
  addq %r8,%rax
  cmpl %esi,0(%rax)
  je first
  cmpl %esi,8(%rax)
  je second
  cmpl %esi,16(%rax)
  je third
  cmpl %esi,24(%rax)
  je fourth
  jmp invalid
first:
  movslq 4(%rax),%rax
  jmp pack
second:
  movslq 12(%rax),%rax
  jmp pack
third:
  movslq 20(%rax),%rax
  jmp pack
fourth:
  movslq 28(%rax),%rax
pack:
  andq $-1024,%rdi
  orq %rdi,%rax
  ret
special:
  testl %edx,%edx
  je normal
  cmpl $1,%edx
  je export_digit
  jmp function_digit
export_digit:
  movq %rdi,%r8
  shrq $30,%r8
  andl $255,%r8d
  movq %rdi,%r9
  shrq $46,%r9
  andl $3,%r9d
  leaq -48(%rsi),%rax
  cmpq $9,%rax
  ja export_close
  cmpq $3,%r9
  je invalid
  testq %r9,%r9
  je export_acc
  testq %r8,%r8
  je invalid
export_acc:
  imulq $10,%r8,%r8
  addq %r8,%rax
  cmpq $255,%rax
  ja invalid
  movabsq $0xffff3fc03fffffff,%r10
  andq %r10,%rdi
  shlq $30,%rax
  incq %r9
  shlq $46,%r9
  orq %r9,%rax
  orq %rdi,%rax
  ret
export_close:
  cmpq $41,%rsi
  jne invalid
  testq %r9,%r9
  je invalid
  andq $-1024,%rdi
  orq $3,%rdi
  movq %rdi,%rax
  ret
function_digit:
  movq %rdi,%r8
  shrq $38,%r8
  andl $255,%r8d
  movq %rdi,%r9
  shrq $48,%r9
  andl $3,%r9d
  leaq -48(%rsi),%rax
  cmpq $9,%rax
  ja function_close
  cmpq $3,%r9
  je invalid
  testq %r9,%r9
  je function_acc
  testq %r8,%r8
  je invalid
function_acc:
  imulq $10,%r8,%r8
  addq %r8,%rax
  cmpq $255,%rax
  ja invalid
  movabsq $0xfffcc03fffffffff,%r10
  andq %r10,%rdi
  shlq $38,%rax
  incq %r9
  shlq $48,%r9
  orq %r9,%rax
  orq %rdi,%rax
  ret
function_close:
  cmpq $40,%rsi
  jne invalid
  testq %r9,%r9
  je invalid
  movq %rdi,%r10
  shrq $30,%r10
  andl $255,%r10d
  cmpq %r10,%r8
  jne invalid
  movq %rdi,%r11
  shrq $46,%r11
  andl $3,%r11d
  cmpq %r11,%r9
  jne invalid
  andq $-1024,%rdi
  orq $4,%rdi
  movq %rdi,%rax
  ret
invalid:
  movq $-1,%rax
  ret
.size raw_step,.-raw_step
.globl raw_finish
.type raw_finish,@function
raw_finish:
  movq %rdi,%rax
  shrq $50,%rax
  jne finish_invalid
  movl %edi,%eax
  andl $1023,%eax
  cmpl $TERMINAL,%eax
  jne finish_invalid
  movq %rdi,%r8
  shrq $30,%r8
  andl $255,%r8d
  movq %rdi,%r9
  shrq $38,%r9
  andl $255,%r9d
  cmpq %r8,%r9
  jne finish_invalid
  movq %rdi,%r8
  shrq $46,%r8
  andl $3,%r8d
  testq %r8,%r8
  je finish_invalid
  movq %rdi,%r9
  shrq $48,%r9
  andl $3,%r9d
  cmpq %r8,%r9
  jne finish_invalid
  movq %rdi,%rax
  shrq $10,%rax
  andl $1048575,%eax
  ret
finish_invalid:
  movq $-1,%rax
  ret
.size raw_finish,.-raw_finish
.p2align 3
table:
.space TABLE_BYTES,0
.section .note.GNU-stack,"",@progbits
