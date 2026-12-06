"""Disable core collection only in children expected to terminate by a signal."""


def without_core_dump(script: str) -> str:
    """Keep the original child body and its parent's exact signal assertion.

    Linux invokes a piped core handler even with RLIMIT_CORE set to zero.
    Make this deliberately crashing child non-dumpable as well, and read the
    setting back. This prelude is never run in the test supervisor, a normal
    Worker, or a successful loaded-byte observation process.
    """
    prelude = (
        "import ctypes,resource; "
        "resource.setrlimit(resource.RLIMIT_CORE,(0,0)); "
        "_trap_libc=ctypes.CDLL(None,use_errno=True); "
        "_trap_libc.prctl.argtypes=[ctypes.c_int]+[ctypes.c_ulong]*4; "
        "_trap_libc.prctl.restype=ctypes.c_int; "
        "assert _trap_libc.prctl(4,0,0,0,0)==0,('PR_SET_DUMPABLE',ctypes.get_errno()); "
        "assert _trap_libc.prctl(3,0,0,0,0)==0,'PR_GET_DUMPABLE'; "
        "del _trap_libc\n"
    )
    return prelude + script
