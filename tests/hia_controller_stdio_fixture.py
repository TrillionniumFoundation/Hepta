"""Linux sealed input fixture for the original controller stdio tests."""
from contextlib import contextmanager
import fcntl
import os


@contextmanager
def sealed_reference_bytes(image, *additional_parts):
    fd = os.memfd_create('hia-controller-test-input', os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    try:
        with os.fdopen(os.dup(fd), 'wb') as stream:
            stream.write(image)
            for part in additional_parts:
                stream.write(part)
        # Linux UAPI numbers retain the same kernel seals when a Python build
        # does not export the named fcntl constants.
        fcntl.fcntl(fd, getattr(fcntl, 'F_ADD_SEALS', 1033), 15)
        if fcntl.fcntl(fd, getattr(fcntl, 'F_GET_SEALS', 1034)) & 15 != 15:
            raise RuntimeError('controller test input did not retain all four seals')
        yield fd
    finally:
        os.close(fd)
