"""Source-bound byte transport for the independently checked zero-call leaf.

The HIA image parses complete supplied ELF bytes and checks the exact leaf
instruction policy. Python transports immutable bytes and decodes a bounded
answer. This component neither emits code nor grants loading or adoption.
"""
from __future__ import annotations

import ctypes
from hashlib import sha256
import os
import struct

from .hia_json_preflight_native import NativeHiaJsonImage, _installed_json_image, _source_resource_path
from .hia_safe_core_leaf_elf import LEAF_LAYOUT

SOURCE = _source_resource_path("examples/hia_bootstrap/safe_core_leaf_binder.hepta")
SCHEMA = "hepta.hia.safe-core-leaf-binder-native.v1"
SELECTOR = "HEPTA_HIA_SAFE_CORE_LEAF_BINDER_MANIFEST"
PROFILE = "hia.safe-core.pure-u8-scalar-leaf.native-elf-binding.x86_64.v1"
REQUEST = int.from_bytes(b"HIALBND1", "little")
REPLY = int.from_bytes(b"HIALBNR1", "little")
POLICY_REQUEST = int.from_bytes(b"HIALPOL1", "little")
POLICY_REPLY = int.from_bytes(b"HIALPOR1", "little")
REQUEST_HEAD = struct.Struct("<4Q256s")
REPLY_HEAD = struct.Struct("<8Q")
MAX_ELF = 8 << 20
MAX_TEXT = 65536
MAX_INSTRUCTIONS = 8192
WORKSPACE = 8192
OUTPUT = REPLY_HEAD.size + MAX_TEXT


def require(value, message):
    if not value:
        raise ValueError("E_HIA_NATIVE_LEAF_BINDER: " + message)


class NativeLeafELFBinder(NativeHiaJsonImage):
    def _exchange(self, frame):
        source = ctypes.create_string_buffer(frame, len(frame))
        output = ctypes.create_string_buffer(OUTPUT)
        scratch = ctypes.create_string_buffer(WORKSPACE)
        size = self._checked_default_entry(source, len(source), output, len(output), scratch, len(scratch))
        require(source.raw == frame, "owner changed its immutable request")
        if size == 0:
            return None
        require(REPLY_HEAD.size <= size <= OUTPUT and not any(output.raw[size:]),
                "native reply extent or zero tail differs")
        return output.raw[:size]

    def bind(self, obj, final, export):
        require(all(type(raw) is bytes and 64 <= len(raw) <= MAX_ELF for raw in (obj, final)),
                "bounded immutable object and final bytes required")
        require(type(export) is str, "explicit export name required")
        try:
            name = export.encode("ascii")
        except UnicodeEncodeError as error:
            raise ValueError("E_HIA_NATIVE_LEAF_BINDER: bounded ASCII export required") from error
        require(0 < len(name) <= 256 and b"\0" not in name, "bounded ASCII export required")
        raw = self._exchange(REQUEST_HEAD.pack(REQUEST, len(obj), len(final), len(name), name) + obj + final)
        if raw is None:
            return None
        magic, offset, address, count, entry, protected_start, protected_end, reserved = REPLY_HEAD.unpack_from(raw)
        require(magic == REPLY and reserved == 0 and entry == 0 and 0 < count <= MAX_TEXT
                and len(raw) == REPLY_HEAD.size + count and offset <= len(final) - count
                and protected_start < protected_end and protected_start % 4096 == protected_end % 4096 == 0,
                "native complete leaf inventory differs")
        text = raw[REPLY_HEAD.size:]
        require(text == final[offset:offset + count], "reply text differs from the captured final bytes")
        binding = {"layout": LEAF_LAYOUT, "object_sha256": sha256(obj).hexdigest(),
                   "final_image_sha256": sha256(final).hexdigest(),
                   "linked_text_sha256": sha256(text).hexdigest(),
                   "linked_text_file_offset": offset, "linked_text_vaddr": address,
                   "relocations": [], "entry_offset": 0, "entry_symbol": export,
                   "dynamic_binding": "NOW", "dynamic_imports": [],
                   "external_semantics": "no imported calls or loader hooks",
                   "effective_relro_vaddr": [protected_start, protected_end]}
        return {"text": text, "text_vaddr": address, "entry": 0, "calls": {}, "binding": binding}

    def check_policy(self, text, decoded_frame, *, immediate=False):
        """Check a freshly native-decoded frame over these exact bound bytes.

        This standalone predicate is not proof authority. The complete proof
        entry always creates the frame itself from the source-bound decoder.
        """
        require(type(text) is bytes and 0 < len(text) <= MAX_TEXT
                and type(decoded_frame) is bytes and 32 <= len(decoded_frame) <= 32 + 48 * MAX_INSTRUCTIONS
                and type(immediate) is bool, "bounded immutable text/frame and explicit policy required")
        raw = self._exchange(struct.pack("<4Q", POLICY_REQUEST, len(text), len(decoded_frame), int(immediate))
                             + text + decoded_frame)
        if raw is None:
            return False
        fields = REPLY_HEAD.unpack_from(raw)
        require(len(raw) == REPLY_HEAD.size and fields[0] == POLICY_REPLY
                and 3 <= fields[1] <= MAX_INSTRUCTIONS and fields[2:4] == (len(text), int(immediate))
                and fields[4:] == (0, 0, 0, 0) and len(decoded_frame) == 32 + fields[1] * 48,
                "native leaf instruction-policy reply differs")
        return True


def selected_leaf_binder():
    manifest = os.environ.get(SELECTOR)
    if manifest is None:
        return None
    require(bool(manifest), "selector must not be empty")
    return _installed_json_image(manifest, SOURCE, SCHEMA, NativeLeafELFBinder)


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
