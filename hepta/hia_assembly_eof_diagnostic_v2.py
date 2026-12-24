"""Distinct explicit development-only parser; no default/worker selection registration."""
import ctypes
import struct
from pathlib import Path
from hashlib import sha256
from .hia_assembly_core_native import (
    NativeAssemblyCoreFrontend, MAX_SOURCE_BYTES, MAX_OUTPUT_BYTES, WORKSPACE_BYTES,
)

SCHEMA='hepta.hia.assembly-eof-diagnostic-development.v2'
# Replace after actual generated source/image observed; never use wildcards.
SOURCE_SHA256='a500d3d4073cdbe65d3faf8a48e3680c0b9761416c8b999fb3780ac3b894e47c'
IMAGE_SHA256='2b6786c3f3de5328968991c384ce0a3b3e65b302c3dab4c894e96f47c27e358d'

class NativeAssemblyEofDiagnosticV2(NativeAssemblyCoreFrontend):
    def _render(self, source, *, positions):
        from .hia_agent_assembly import HIAAssemblyRejected
        if type(source) is not bytes:
            raise HIAAssemblyRejected('native assembly source must be UTF-8 bytes')
        if len(source)>MAX_SOURCE_BYTES:
            raise HIAAssemblyRejected('source exceeds byte budget','E_HIA_ASSEMBLY_LIMIT')
        original=ctypes.create_string_buffer(source,max(1,len(source)))
        output=ctypes.create_string_buffer(MAX_OUTPUT_BYTES)
        record_capacity=len(source)+1 if positions else 0
        workspace_size=WORKSPACE_BYTES+record_capacity*128
        workspace=ctypes.create_string_buffer(workspace_size)
        struct.pack_into('<Q',workspace,136,int(positions))
        result=self._entry(original,len(source),output,MAX_OUTPUT_BYTES,workspace,workspace_size)
        line=struct.unpack_from('<Q',workspace,112)[0] or None
        phase=struct.unpack_from('<Q',workspace,48)[0]
        version=struct.unpack_from('<Q',workspace,208)[0]
        reason=struct.unpack_from('<Q',workspace,240)[0]
        if version!=2 or reason not in (0,1):
            raise RuntimeError('invalid native assembly EOF diagnostic protocol')
        if reason==1:
            if result!=0xffffffff or phase not in (2,3,4) or line is None or line>len(source)+1:
                raise RuntimeError('invalid native assembly EOF reason context')
            error=HIAAssemblyRejected('unterminated function; explicit end required',line=line)
            error.native_diagnostic_reason=reason
            error.native_parser_phase=phase
            raise error
        if result==0xfffffffe:
            raise HIAAssemblyRejected('native assembly syntax/representation budget exceeded','E_HIA_ASSEMBLY_LIMIT',line=line)
        if result==0xffffffff:
            raise HIAAssemblyRejected('native assembly syntax refused',line=line)
        if not 0<result<=MAX_OUTPUT_BYTES:
            raise RuntimeError('native assembly frontend returned an invalid status')
        count=struct.unpack_from('<Q',workspace,144)[0]
        if count>record_capacity:
            raise RuntimeError('native assembly position count exceeds its workspace')
        records=ctypes.string_at(ctypes.addressof(workspace)+WORKSPACE_BYTES,count*128)
        return ctypes.string_at(output,result),records

SOURCE = Path(__file__).with_name("_assembly_eof_v2") / "assembly-eof-diagnostic-v2.hepta"
