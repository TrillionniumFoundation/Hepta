import ctypes
import os
import resource
import subprocess

lib = ctypes.CDLL('libseccomp.so.2')
lib.seccomp_init.argtypes = [ctypes.c_uint32]
lib.seccomp_init.restype = ctypes.c_void_p
lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
lib.seccomp_rule_add.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint]
lib.seccomp_load.argtypes = [ctypes.c_void_p]
lib.seccomp_release.argtypes = [ctypes.c_void_p]
lib.seccomp_release.restype = None


def limited(path, payload=b'', *, build=False, mib=48):
    # Linux x86-64 only. Preassemble the seccomp context before forking a single-threaded driver.
    ctx = lib.seccomp_init(0x80000000)
    if not ctx:
        raise RuntimeError('cannot initialize seccomp')
    try:
        names = ['execve', 'exit', 'exit_group', 'mmap', 'munmap']
        if build:
            names += ['read', 'write', 'prctl']
        for name in names:
            number = lib.seccomp_syscall_resolve_name(name.encode())
            if number < 0 or lib.seccomp_rule_add(ctx, 0x7fff0000, number, 0):
                raise RuntimeError('cannot set syscall rules')

        def restrict():
            for key, value in ((resource.RLIMIT_CORE, 0), (resource.RLIMIT_CPU, 8 if build else 2),
                               (resource.RLIMIT_AS, mib << 20), (resource.RLIMIT_STACK, 8 << 20),
                               (resource.RLIMIT_NOFILE, 16), (resource.RLIMIT_FSIZE, 0)):
                resource.setrlimit(key, (value, value))
            if lib.seccomp_load(ctx):
                os._exit(126)

        path = path.resolve(strict=True)
        return subprocess.run([path], input=payload, cwd=path.parent, env={'LC_ALL': 'C', 'PATH': ''},
                              capture_output=True, timeout=10 if build else 4,
                              close_fds=False, preexec_fn=restrict)
    finally:
        lib.seccomp_release(ctx)
