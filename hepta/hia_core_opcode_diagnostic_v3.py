"""Explicit local development Core diagnostic v3; not a selected runtime owner."""
import ctypes
import struct
from hashlib import sha256
from pathlib import Path
from .hia_core_admission_native import NativeCoreAdmission, ERROR_CODES, CORE_ERROR_MESSAGES, scratch_sizes, MAX_BYTES
from .hia_core_diagnostic_protocol import decode_diagnostic, TRAILER_BYTES
from .hia_core_ssa_diagnostic_v2 import decode_v2

SCHEMA='hepta.hia.core-admission-opcode-development.v3'
SOURCE=Path(__file__).with_name('_core_opcode_v3')/'core-admission-opcode-v3.hepta'
# Fixed to actual generated source and independently observed compiled image.
SOURCE_SHA256='19f3420057c6f5e022271959ebb45f1abb3127930bc8f47f5174ced06f341667'
COMPILER_SHA256='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
IMAGE_SHA256='971cd44b40b0ae2e1f64816b29af8acaeec421008394d25626130a0d864116c4'


def decode_v3(state,arena,source_bytes,status):
    base=len(state)-TRAILER_BYTES
    if base<0:raise RuntimeError('invalid native v3 diagnostic trailer')
    version,reason=struct.unpack_from('<Q',state,base+8)[0],struct.unpack_from('<Q',state,base+152)[0]
    if version!=3 or reason not in (0,1,2):raise RuntimeError('invalid native v3 diagnostic version/reason')
    if reason in (0,1):
        struct.pack_into('<Q',state,base+8,2)
        try:return decode_v2(state,arena,source_bytes,status)
        finally:struct.pack_into('<Q',state,base+8,version)
    # Reason2 transports a native-captured decoded opcode node as value;
    # the original v1 decoder owns every other bounded structural field.
    struct.pack_into('<Q',state,base+8,1)
    struct.pack_into('<Q',state,base+152,0)
    try:location,related=decode_diagnostic(state,arena,source_bytes,status)
    finally:
        struct.pack_into('<Q',state,base+8,version)
        struct.pack_into('<Q',state,base+152,reason)
    keys={'kind','path','function','block','operation','function_index','block_index','value'}
    if status!=0xfffffff0 or type(location) is not dict or set(location)!=keys or location['kind']!='instruction' or type(location['value']) is not str:
        raise RuntimeError('invalid native v3 unknown-opcode reason context')
    if location['path']!='/functions/{function_index}/blocks/{block_index}/ops/{operation}'.format(**location):
        raise RuntimeError('invalid native v3 unknown-opcode path')
    return location,related,reason


class NativeCoreAdmissionOpcode3(NativeCoreAdmission):
    def _result_v3(self,wire):
        if type(wire) is not bytes:raise TypeError('exact JSON bytes required')
        if len(wire)>MAX_BYTES:return 0xfffffffe,None,(),0
        state_size,arena_size=scratch_sizes(len(wire))
        source=ctypes.create_string_buffer(wire,max(1,len(wire)));state=ctypes.create_string_buffer(state_size);arena=ctypes.create_string_buffer(arena_size)
        status=self._entry(source,len(wire),state,state_size,arena,arena_size)
        if status not in {0,0xfffffffd,*ERROR_CODES}:raise RuntimeError('invalid native v3 whole Core admission result')
        if status==0xfffffffd:return status,None,(),0
        location,related,reason=decode_v3(state,arena,len(wire),status)
        return status,location,related,reason

    def _result(self,wire):return self._result_v3(wire)[:3]

    def admit(self,wire):
        from .hia_program import HIAProgramRejected
        status,location,related,reason=self._result_v3(wire)
        if status==0xfffffffd:raise RuntimeError('native v3 whole Core scratch/ABI refusal')
        if not status:return
        if reason in (1,2):
            fn,block,value=(location[k] for k in ('function','block','value'))
            message=f'{fn}/{block}: undefined/nonlocal value {value}' if reason==1 else f'unsupported opcode {value}'
            rendered=HIAProgramRejected(message,ERROR_CODES[status],location={'function':fn,'block':block,'operation':location['operation'],'kind':'instruction'},related_values=related)
            rendered.native_location=dict(location);rendered.native_related_values=related;rendered.native_diagnostic_reason=reason
            raise rendered
        raise HIAProgramRejected(CORE_ERROR_MESSAGES.get(status,'native primitive Core admission rejected'),ERROR_CODES[status],location=location,related_values=related)


class OpcodeV3Selection:
    """Local explicit diagnostic comparison, no public verify_program routing."""
    def __init__(self,manifest,expected_sha256):
        from . import hia_native_helpers as h
        if h.native_helpers_scope_active() or h._selectors():raise ValueError('developer v3 comparison requires no active helper selection')
        if not h._digest(expected_sha256):raise ValueError('exact developer v3 manifest identity required')
        pin=h._read(h._path(manifest),h.MAX_MANIFEST_BYTES)
        if sha256(pin.raw).hexdigest()!=expected_sha256:raise ValueError('developer v3 manifest identity mismatch')
        value=h._decode(pin.raw)
        if type(value) is not dict or set(value)!={'schema','source_sha256','image_path','image_sha256','compiler_sha256'} or value['schema']!=SCHEMA or any(not h._digest(value[k]) for k in ('source_sha256','image_sha256','compiler_sha256')):
            raise ValueError('invalid developer v3 manifest')
        if value['compiler_sha256']!=COMPILER_SHA256:raise ValueError('developer v3 compiler identity mismatch')
        source=h._read(SOURCE,h.MAX_SOURCE_BYTES);image=h._read(h._path(value['image_path'],pin.path.parent),h.MAX_IMAGE_BYTES)
        if sha256(source.raw).hexdigest()!=value['source_sha256'] or value['source_sha256']!=SOURCE_SHA256 or sha256(image.raw).hexdigest()!=value['image_sha256'] or value['image_sha256']!=IMAGE_SHA256:
            raise ValueError('developer v3 source/image identity mismatch')
        self._snapshots=((pin,h.MAX_MANIFEST_BYTES),(source,h.MAX_SOURCE_BYTES),(image,h.MAX_IMAGE_BYTES))
        self.image=NativeCoreAdmissionOpcode3(image.raw,IMAGE_SHA256);self.image.admitted_source_sha256=SOURCE_SHA256
        self.check()

    def check(self):
        from . import hia_native_helpers as h
        if h.native_helpers_scope_active() or h._selectors():raise ValueError('developer v3 comparison outside explicit scope')
        for pin,limit in self._snapshots:
            if h._read(pin.path,limit)!=pin:raise ValueError('developer v3 selected file changed')

    def admit(self,wire):
        self.check()
        try:return self.image.admit(wire)
        finally:self.check()
