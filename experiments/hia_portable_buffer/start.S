/* SPDX-License-Identifier: Apache-2.0 */
/* Test only. Linux entry and mprotect. Caller ABI matches the Linux register ABI. */
.text
.global _start
.global protect
_start:
#ifdef __aarch64__
    ldr x0, [sp,#16]
    bl check_all
    mov w8, #93
    svc #0
protect:
    mov w8, #226
    svc #0
    ret
#elif defined(__x86_64__)
    mov 16(%rsp), %rdi
    call check_all
    mov %eax, %edi
    mov $60, %eax
    syscall
protect:
    mov $10, %eax
    syscall
    ret
#else
#error Unsupported Linux runner
#endif
