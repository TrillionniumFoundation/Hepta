"""Digest and ELF-header custody for a captured release image.

The Store adapter re-exports these exact objects. This module never opens a
Store connection, initializes state, or executes an image.
"""
from hashlib import sha256
import struct
from .hia_native_helpers import _read

class StoreProtocolError(OSError):
    """No exact transport reply, or the admission state can no longer be used."""

def capture_release_image(release, name, limit, digest):
    captured = _read(release / name, limit)
    code = captured.raw
    if (sha256(code).hexdigest() != digest or len(code) < 176
            or code[:7] != b'\x7fELF\x02\x01\x01' or struct.unpack_from('<2H', code, 16) != (2, 62)):
        raise StoreProtocolError(f'native Store executable identity differs: {name}')
    return captured

StoreProtocolError.__module__ = __package__ + ".hia_agent_store_native"
capture_release_image.__module__ = __package__ + ".hia_agent_store_native"

from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
