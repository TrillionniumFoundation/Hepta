/* SPDX-License-Identifier: Apache-2.0 */
/* Test only. Map a six-span shared data file on stdin, never executable. */
.text
.global _start
.global protect
.global map_data
_start:
#ifdef __aarch64__
    bl check_all
    mov w8, #93
    svc #0
protect:
    mov w8, #226
    svc #0
    ret
map_data:
    mov x0, #0
    mov x1, #393216
    mov x2, #3
    mov x3, #1
    mov x4, #0
    mov x5, #0
    mov w8, #222
    svc #0
    ret
#elif defined(__x86_64__)
    call check_all
    mov %eax, %edi
    mov $60, %eax
    syscall
protect:
    mov $10, %eax
    syscall
    ret
map_data:
    xor %edi, %edi
    mov $393216, %esi
    mov $3, %edx
    mov $1, %r10d
    xor %r8d, %r8d
    xor %r9d, %r9d
    mov $9, %eax
    syscall
    ret
#else
#error Unsupported Linux runner
#endif
