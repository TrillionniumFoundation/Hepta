"""Owned test-only bytes interface for a classic or linked v5 compiler.

No supplied pointer, descriptor slot or borrowed mutable alias is accepted.
Every invocation owns a read-only allocation and two fresh exclusive shared
regions. The parent may inspect shared files only after complete owner cleanup.
This is the existing trusted fixture ownership protocol, not a hostile-code
sandbox or a proof of all-input machine refinement.
"""
from __future__ import annotations

import ctypes
from hashlib import sha256
from pathlib import Path
import struct
import sys

from workspace_v5 import REPO
sys.path.insert(0, str(REPO))
from tests.hia_borrowed_cfg_owned_adapter import OwnedMutableRegion

LIMIT = 1 << 20


def require_disjoint_backings(regions):
    """Private helper; ranges come only from live allocations owned below."""
    for start, size, _name in regions:
        if type(start) is not int or type(size) is not int or not 0 < start < 1 << 64 or not 0 < size <= (1 << 64) - start:
            raise ValueError('invalid live backing extent')
    for i, (left, left_size, left_name) in enumerate(regions):
        for right, right_size, right_name in regions[i + 1:]:
            if not (left + left_size <= right or right + right_size <= left):
                raise ValueError('owned compiler backing overlap: ' + left_name + '/' + right_name)


def validate_return(status, result):
    if type(status) is not int or status != 0:
        raise ValueError('compiler C wrapper status is not success')
    if type(result) is not int or not 0 <= result <= 0xffffffff:
        raise ValueError('compiler Core result is not canonical zero-extended u32')


class OwnedCompiler:
    def __init__(self, folder, loaded, image, *, entry_offset=None):
        self.folder = Path(folder)
        self.loaded = loaded
        self.image = image
        self.address = ctypes.cast(loaded._entry, ctypes.c_void_p).value
        if not self.address or ctypes.string_at(self.address, len(image)) != image:
            raise ValueError('compiler RX mapping differs from retained bytes')
        self.slot_abi = entry_offset is not None
        if self.slot_abi:
            if type(entry_offset) is not int or not 256 <= entry_offset <= len(image) - 13:
                raise ValueError('exact bound callable compiler wrapper required')
            # The bound wrapper explicitly zeros EAX, hence all of RAX. Read
            # the whole register so high garbage cannot be silently truncated.
            self.entry = ctypes.CFUNCTYPE(ctypes.c_uint64, ctypes.c_void_p, ctypes.c_void_p)(self.address + entry_offset)
        else:
            self.entry = loaded._entry

    def invoke(self, name, source_raw, output_initial, workspace_initial):
        if any(type(raw) is not bytes or len(raw) > LIMIT for raw in (source_raw, output_initial, workspace_initial)):
            raise ValueError('compiler test ABI takes only owned bounded byte values')
        source = ctypes.create_string_buffer(b'\x73' * 16 + source_raw + b'\x37' * 16, len(source_raw) + 32)
        source_pointer = ctypes.addressof(source) + 16
        source_before = source.raw
        output_name = 'owned-cfg-' + name + '-output.bin'
        workspace_name = 'owned-cfg-' + name + '-workspace.bin'
        with OwnedMutableRegion(self.folder, output_name, output_initial) as output:
            with OwnedMutableRegion(self.folder, workspace_name, workspace_initial) as workspace:
                slots = ctypes.create_string_buffer(b'\x53' * 16 + bytes(48) + b'\x35' * 16, 80)
                result = ctypes.create_string_buffer(b'\x93' * 8 + b'\xa5' * 8 + b'\x39' * 8, 24)
                struct.pack_into('<6Q', slots, 16, source_pointer, len(source_raw), output.pointer,
                                 len(output_initial), workspace.pointer, len(workspace_initial))
                slots_before = slots.raw
                # Use actual guarded allocation extents, including for zero
                # logical length. Empty byte regions do not erase backing alias.
                require_disjoint_backings([
                    (ctypes.addressof(source), len(source_before), 'source'),
                    (output.pointer - 16, output.size, 'output'),
                    (workspace.pointer - 16, workspace.size, 'workspace'),
                    (ctypes.addressof(slots), 80, 'argument_slots'),
                    (ctypes.addressof(result), 24, 'result_slot'),
                    (self.address, len(self.image), 'RX_image'),
                ])
                if self.slot_abi:
                    status = self.entry(ctypes.addressof(slots) + 16, ctypes.addressof(result) + 8)
                    value = struct.unpack_from('<Q', result.raw, 8)[0]
                    validate_return(status, value)
                    if result.raw[:8] != b'\x93' * 8 or result.raw[16:] != b'\x39' * 8:
                        raise AssertionError('compiler result slot redzone changed')
                else:
                    value = self.entry(source_pointer, len(source_raw), output.pointer, len(output_initial),
                                       workspace.pointer, len(workspace_initial))
                    status = value >> 32
                    validate_return(status, value)
                out, work = output.bytes(), workspace.bytes()
                if (source.raw != source_before or slots.raw != slots_before
                        or out[:16] != b'\xa7' * 16 or out[-16:] != b'\x7a' * 16
                        or work[:16] != b'\xa7' * 16 or work[-16:] != b'\x7a' * 16
                        or ctypes.string_at(self.address, len(self.image)) != self.image):
                    raise AssertionError('compiler source/slots/owned guards/RX bytes changed')
                output.flush(); workspace.flush()
                observation = {'name': name, 'core_u32': value, 'C_status': status,
                               'ABI': 'three-logical-16-byte-slots-and-result' if self.slot_abi else 'classic-six-C-arguments',
                               'source_sha256': sha256(source_raw).hexdigest(),
                               'output_sha256': sha256(out[16:-16]).hexdigest(),
                               'workspace_sha256': sha256(work[16:-16]).hexdigest(),
                               'output_storage': output_name, 'workspace_storage': workspace_name,
                               'output_identity': output.identity, 'workspace_identity': workspace.identity,
                               'source_unchanged': True, 'slots_unchanged': True, 'guards_unchanged': True,
                               'actual_backings_disjoint': True, 'Core_result_zero_extended_u32': True,
                               'image_sha256': sha256(self.image).hexdigest()}
                return observation, out[16:-16], work[16:-16]
