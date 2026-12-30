/* SPDX-License-Identifier: Apache-2.0 */
/* Freestanding Linux test runner only. */
.text
.global _start
_start:
#ifdef __aarch64__
    bl check_all
    mov w8, #93
    svc #0
#elif defined(__x86_64__)
    call check_all
    mov %eax, %edi
    mov $60, %eax
    syscall
#else
#error Unsupported runner
#endif
