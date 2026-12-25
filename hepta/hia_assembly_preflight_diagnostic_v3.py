"""Exact explicit developer parser v3; original grammar/Core admission unchanged."""
from pathlib import Path
from hashlib import sha256
import ctypes
import struct
from .hia_assembly_core_native import NativeAssemblyCoreFrontend, MAX_SOURCE_BYTES, MAX_OUTPUT_BYTES, WORKSPACE_BYTES

SCHEMA='hepta.hia.assembly-preflight-diagnostic-development.v3'
SOURCE=Path(__file__).with_name('_assembly_preflight_v3')/'assembly-preflight-diagnostic-v3.hepta'
SOURCE_SHA256='74c25f683478f544b9e263f64da2d170d2f9a71284f29434eb8d8147734e97c2'
IMAGE_SHA256='48dd22e8157b6f747875c0c992956ae947849cbd9b6b9642815a1c25f356b032'
COMPILER_SHA256='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
COLD_SHA256='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
_REASONS={
    1:(0xffffffff,'E_HIA_ASSEMBLY','unterminated function; explicit end required'),
    2:(0xffffffff,'E_HIA_ASSEMBLY','source is not valid UTF-8'),
    3:(0xffffffff,'E_HIA_ASSEMBLY','unsupported control character or byte-order mark'),
    4:(0xfffffffe,'E_HIA_ASSEMBLY_LIMIT','source exceeds line budget'),
    5:(0xfffffffe,'E_HIA_ASSEMBLY_LIMIT','line exceeds byte budget'),
    6:(0xffffffff,'E_HIA_ASSEMBLY','carriage return must be part of CRLF'),
}

def _native_reason(result,version,reason,phase,line,count,source_length):
    """Validate actual native origin before constructing a NEW refusal."""
    if (any(type(v) is not int for v in (result,version,reason,phase,line,count,source_length))
            or version!=3 or reason not in range(7) or not 0<=source_length<=MAX_SOURCE_BYTES
            or not 0<=line<=source_length+1 or not 0<=phase<=4 or not 0<=count<=source_length+1):
        raise RuntimeError('invalid native assembly preflight diagnostic protocol')
    if reason==0:return None
    status,code,message=_REASONS[reason]
    if result!=status:raise RuntimeError('invalid native assembly preflight diagnostic status')
    if reason==1:
        if phase not in (2,3,4) or line==0:raise RuntimeError('invalid native assembly EOF reason context')
    elif (phase!=0 or count!=0 or (reason<=4 and line!=0)
          or (reason>=5 and not 1<=line<=min(16384,source_length+1))):
        raise RuntimeError('invalid native assembly physical preflight reason context')
    return code,message,line or None

class NativeAssemblyPreflightDiagnosticV3(NativeAssemblyCoreFrontend):
    def _render(self,source,*,positions):
        from .hia_agent_assembly import HIAAssemblyRejected
        if type(source) is not bytes:raise HIAAssemblyRejected('native assembly source must be UTF-8 bytes')
        if len(source)>MAX_SOURCE_BYTES:raise HIAAssemblyRejected('source exceeds byte budget','E_HIA_ASSEMBLY_LIMIT')
        original=ctypes.create_string_buffer(source,max(1,len(source)))
        output=ctypes.create_string_buffer(MAX_OUTPUT_BYTES)
        record_capacity=len(source)+1 if positions else 0
        workspace_size=WORKSPACE_BYTES+record_capacity*128
        workspace=ctypes.create_string_buffer(workspace_size)
        struct.pack_into('<Q',workspace,136,int(positions))
        result=self._entry(original,len(source),output,MAX_OUTPUT_BYTES,workspace,workspace_size)
        if original.raw[:len(source)]!=source:raise RuntimeError('native assembly preflight changed source bytes')
        line,phase,version,reason,count=(struct.unpack_from('<Q',workspace,at)[0] for at in (112,48,208,240,144))
        identified=_native_reason(result,version,reason,phase,line,count,len(source))
        if identified is not None:
            code,message,selected_line=identified
            error=HIAAssemblyRejected(message,code,line=selected_line)
            error.native_diagnostic_reason=reason
            error.native_parser_phase=phase
            raise error
        if result==0xfffffffe:
            raise HIAAssemblyRejected('native assembly syntax/representation budget exceeded','E_HIA_ASSEMBLY_LIMIT',line=line or None)
        if result==0xffffffff:raise HIAAssemblyRejected('native assembly syntax refused',line=line or None)
        if not 0<result<=MAX_OUTPUT_BYTES:raise RuntimeError('native assembly frontend returned an invalid status')
        if count>record_capacity:raise RuntimeError('native assembly position count exceeds its workspace')
        records=ctypes.string_at(ctypes.addressof(workspace)+WORKSPACE_BYTES,count*128)
        return ctypes.string_at(output,result),records

def bind_explicit_parser(manifest_path,manifest_sha256):
    from . import hia_native_helpers as h
    from .hia_local_pure_parser_ssa_v2 import _require_v3_display,_foreign_scope_active
    from .hia_producer_scope_state import LOCAL_PURE_MAPPED_SOURCE_V1,LOCAL_PURE_PARSER_SSA_V2
    if (h.native_helpers_scope_active() or h._selectors() or _foreign_scope_active()
            or LOCAL_PURE_PARSER_SSA_V2.get() is not None):
        raise ValueError('native preflight v3 must bind before paired helper scope')
    mapped=LOCAL_PURE_MAPPED_SOURCE_V1.get()
    if mapped is None:raise ValueError('native preflight v3 requires exact mapped display owner')
    _require_v3_display(mapped.profile)
    m=h._read(h._path(manifest_path),h.MAX_MANIFEST_BYTES)
    if not h._digest(manifest_sha256) or sha256(m.raw).hexdigest()!=manifest_sha256:
        raise ValueError('exact native preflight v3 manifest digest required')
    d=h._decode(m.raw)
    if (type(d) is not dict or set(d)!={'schema','source_sha256','image_sha256','image_path',
            'compiler_sha256','cold_report_path','cold_report_sha256'}
            or d['schema']!=SCHEMA or d['source_sha256']!=SOURCE_SHA256
            or d['image_sha256']!=IMAGE_SHA256 or d['compiler_sha256']!=COMPILER_SHA256
            or d['cold_report_sha256']!=COLD_SHA256):
        raise ValueError('invalid exact native preflight v3 manifest')
    source=h._read(SOURCE,h.MAX_SOURCE_BYTES)
    image=h._read(h._path(d['image_path'],m.path.parent),h.MAX_IMAGE_BYTES)
    cold=h._read(h._path(d['cold_report_path'],m.path.parent),h.MAX_SOURCE_BYTES)
    if (sha256(source.raw).hexdigest()!=SOURCE_SHA256 or sha256(image.raw).hexdigest()!=IMAGE_SHA256
            or sha256(cold.raw).hexdigest()!=COLD_SHA256):
        raise ValueError('native preflight v3 pinned bytes changed')
    native=NativeAssemblyPreflightDiagnosticV3(image.raw,IMAGE_SHA256)
    native.admitted_source_sha256=SOURCE_SHA256
    native.admitted_manifest_sha256=manifest_sha256
    return native,((m,h.MAX_MANIFEST_BYTES),(source,h.MAX_SOURCE_BYTES),(image,h.MAX_IMAGE_BYTES),(cold,h.MAX_SOURCE_BYTES))
