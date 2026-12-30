"""Exercise fixed error paths by withholding a single allocation size."""
import ctypes as c
import errno
import os
import resource
import subprocess

from limits import lib

# Linux libseccomp's public scmp_arg_cmp and return-action values.
class Arg(c.Structure):
    _fields_ = [('arg', c.c_uint), ('op', c.c_int), ('a', c.c_uint64), ('b', c.c_uint64)]


lib.seccomp_rule_add_array.argtypes = [c.c_void_p,c.c_uint32,c.c_int,c.c_uint,c.POINTER(Arg)]
lib.seccomp_rule_add_array.restype = c.c_int
ALLOW, DENY_NOMEM = 0x7fff0000, 0x00050000 | errno.ENOMEM
NE, EQ = 1, 4


def run_with_refusal(path, payload_size):
    if payload_size not in (1,7,24):
        raise ValueError('unexpected request size')
    ctx = lib.seccomp_init(0x80000000)
    if not ctx:
        raise RuntimeError('cannot initialize seccomp')
    try:
        for name in ('execve','exit','exit_group','munmap'):
            num = lib.seccomp_syscall_resolve_name(name.encode())
            if num < 0 or lib.seccomp_rule_add(ctx,ALLOW,num,0):
                raise RuntimeError('cannot allow '+name)
        mmap = lib.seccomp_syscall_resolve_name(b'mmap')
        for comparison,action in [(EQ,DENY_NOMEM),(NE,ALLOW)]:
            test = Arg(1, comparison, payload_size+16, 0)
            if mmap < 0 or lib.seccomp_rule_add_array(ctx, action, mmap, 1, c.byref(test)):
                raise RuntimeError('cannot set memory limit')

        def restrict():
            for key,limit in [(resource.RLIMIT_CORE,0), (resource.RLIMIT_CPU,2),
                              (resource.RLIMIT_AS,48<<20), (resource.RLIMIT_STACK,8<<20),
                              (resource.RLIMIT_NOFILE,16), (resource.RLIMIT_FSIZE,0)]:
                resource.setrlimit(key,(limit,limit))
            if lib.seccomp_load(ctx):
                os._exit(126)

        return subprocess.run([path],cwd=path.parent,env={'PATH':'','LC_ALL':'C'},
                              input=b'',capture_output=True,timeout=4,close_fds=False,preexec_fn=restrict)
    finally:
        lib.seccomp_release(ctx)
