/* Linux ABI runner for the fixed C example. */
.text
.global _start
_start:
#ifdef __aarch64__
    bl kit_example
    mov w8,#93
    svc #0
#elif defined(__x86_64__)
    call kit_example
    mov %eax,%edi
    mov $60,%eax
    syscall
#else
#error Unsupported Linux runner
#endif
