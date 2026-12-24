"""Developer-only explicit display projection after actual native rejection."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import struct

SCHEMA='hepta.hia.display-preflight-reason-local-development.v1'
SOURCE=Path(__file__).with_name('_source_display_v1')/'display-preflight-reason.hepta'
SOURCE_SHA256='e417964cb4596cb08fb2f7152760fc3411d91502fff1666a8a44d68ce2821051'
IMAGE_SHA256='3d2b5c49aed3c22896b46b01587e31d86fd43b5341b5e0a5b87b387c9492a4d5'
COMPILER_SHA256='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
COLD_SHA256='48ab65ab654ec657431b6b583a2bb47bf7c38f059930461d1f2a62d441431eb7'
RESULT=struct.Struct('<5Q')
MAX_SOURCE=1<<20
REASONS={1:('E_HIA_ASSEMBLY','source is not valid UTF-8'),
         2:('E_HIA_ASSEMBLY','unsupported control character or byte-order mark'),
         3:('E_HIA_ASSEMBLY_LIMIT','source exceeds line budget'),
         4:('E_HIA_ASSEMBLY_LIMIT','line exceeds byte budget'),
         5:('E_HIA_ASSEMBLY','carriage return must be part of CRLF')}

class DisplayPreflightUnsupported(ValueError):pass

def _decode(result,raw_length):
    if type(result) is not bytes or len(result)!=RESULT.size:
        raise ValueError('preflight display malformed result extent')
    reason,line,start,end,column=RESULT.unpack(result)
    if reason not in (0,1,2,3,4,5):
        raise ValueError('preflight display unknown reason code')
    if reason<=3:
        if any((line,start,end,column)):
            raise ValueError('preflight display unexpected line fields')
        return reason,None,None
    if not 1<=line<=raw_length+1 or not 0<=start<=end<=raw_length or not 1<=column<=end-start+1:
        raise ValueError('preflight display malformed line fields')
    span={'kind':'source_line','line':line,'column':1,'end_line':line,
          'end_column':column,'byte_start':start,'byte_end':end}
    return reason,line,span

class ExplicitPreflightReason:
    def __init__(self,manifest_path,manifest_sha256):
        from hepta import hia_native_helpers as h
        from hepta.hia_local_pure_parser_ssa_v2 import _foreign_scope_active
        from hepta.hia_producer_scope_state import LOCAL_PURE_MAPPED_SOURCE_V1,LOCAL_PURE_PARSER_SSA_V2
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        if (h.native_helpers_scope_active() or h._selectors() or _foreign_scope_active()
                or LOCAL_PURE_MAPPED_SOURCE_V1.get() is not None or LOCAL_PURE_PARSER_SSA_V2.get() is not None):
            raise ValueError('preflight display must bind before selected local scope')
        manifest=h._read(h._path(manifest_path),h.MAX_MANIFEST_BYTES)
        if not h._digest(manifest_sha256) or sha256(manifest.raw).hexdigest()!=manifest_sha256:
            raise ValueError('preflight display exact manifest digest required')
        d=h._decode(manifest.raw)
        if (type(d) is not dict or set(d)!={'schema','source_sha256','image_path','image_sha256','compiler_sha256','cold_report_path','cold_report_sha256'}
                or d['schema']!=SCHEMA or d['source_sha256']!=SOURCE_SHA256
                or d['image_sha256']!=IMAGE_SHA256 or d['compiler_sha256']!=COMPILER_SHA256
                or d['cold_report_sha256']!=COLD_SHA256):
            raise ValueError('preflight display exact manifest fields required')
        src=h._read(SOURCE,h.MAX_SOURCE_BYTES)
        image=h._read(h._path(d['image_path'],manifest.path.parent),h.MAX_IMAGE_BYTES)
        cold=h._read(h._path(d['cold_report_path'],manifest.path.parent),h.MAX_SOURCE_BYTES)
        if (sha256(src.raw).hexdigest()!=SOURCE_SHA256 or sha256(image.raw).hexdigest()!=IMAGE_SHA256
                or sha256(cold.raw).hexdigest()!=COLD_SHA256):
            raise ValueError('preflight display pinned bytes mismatch')
        self._snapshots=((manifest,h.MAX_MANIFEST_BYTES),(src,h.MAX_SOURCE_BYTES),(image,h.MAX_IMAGE_BYTES),(cold,h.MAX_SOURCE_BYTES))
        self._native=NativeHiaJsonImage(image.raw,IMAGE_SHA256)
        self._native.admitted_source_sha256=SOURCE_SHA256
        self._native.admitted_manifest_sha256=manifest_sha256
        self.check_files()

    def check_files(self):
        from hepta import hia_native_helpers as h
        for snap,limit in self._snapshots:
            if h._read(snap.path,limit)!=snap:
                raise ValueError('preflight display selected files changed')

    def _check(self,owner):
        from hepta.hia_local_pure_mapped_cli import LocalPureMappedSourceBinding
        from hepta.hia_producer_scope_state import LOCAL_PURE_MAPPED_SOURCE_V1
        if type(owner) is not LocalPureMappedSourceBinding or LOCAL_PURE_MAPPED_SOURCE_V1.get() is not owner:
            raise ValueError('preflight display outside exact mapped scope')
        owner.check()
        self.check_files()

    def _classify(self,owner,raw):
        self._check(owner)
        try:
            if type(raw) is not bytes or len(raw)>MAX_SOURCE:
                raise DisplayPreflightUnsupported('display preflight source outside bounded raw domain')
            from hepta.hia_json_preflight_native import ctypes
            inp=ctypes.create_string_buffer(raw,max(1,len(raw)))
            out=ctypes.create_string_buffer(b'\xa5'*RESULT.size,RESULT.size)
            work=ctypes.create_string_buffer(b'\x5a',1)
            code=self._native._checked_default_entry(inp,len(raw),out,RESULT.size,work,1)
            if inp.raw[:len(raw)]!=raw or work.raw!=b'\x5a':
                raise ValueError('preflight display source/workspace changed')
            if code in (0xffffffff,0xfffffffe):
                if out.raw!=b'\xa5'*RESULT.size:
                    raise ValueError('preflight display refusal modified output')
                raise DisplayPreflightUnsupported('preflight display native refusal')
            if type(code) is not int or code!=RESULT.size:
                raise ValueError('preflight display malformed return extent')
            return _decode(out.raw,len(raw))
        finally:self._check(owner)

    def project(self,owner,error,raw,diagnostic):
        """Return a separate display dictionary; never mutate original error.

        Only eligible original native syntax/representation refusal may be
        classified. A different original error code, unknown grammar or
        already-specific reason is retained, not guessed or retagged.
        """
        from hepta.hia_agent_assembly import HIAAssemblyRejected
        self._check(owner)
        try:
            if type(error) is not HIAAssemblyRejected or error.phase!='syntax':
                return diagnostic,{'status':'not_generic_native_syntax'}
            if getattr(error,'native_diagnostic_reason',None) not in (None,0):
                return diagnostic,{'status':'retain_specific_native_reason'}
            prefix=error.code+': '+(f'line {error.line}: ' if error.line is not None else '')
            suffix={'E_HIA_ASSEMBLY':'native assembly syntax refused','E_HIA_ASSEMBLY_LIMIT':'native assembly syntax/representation budget exceeded'}.get(error.code)
            if suffix is None or str(error)!=prefix+suffix:
                return diagnostic,{'status':'retain_nongeneric_refusal'}
            if (type(raw) is not bytes or type(diagnostic) is not dict
                    or diagnostic.get('code')!=error.code or diagnostic.get('message')!=str(error)
                    or diagnostic.get('phase')!='syntax' or diagnostic.get('source_sha256')!=sha256(raw).hexdigest()
                    or diagnostic.get('source_bytes')!=len(raw) or diagnostic.get('line')!=error.line
                    or diagnostic.get('core_location') is not None or diagnostic.get('related')!=[]):
                raise ValueError('preflight display source/refusal binding mismatch')
            reason,line,span=self._classify(owner,raw)
            if reason==0:
                return diagnostic,{'status':'unknown_grammar_retained','reason':0}
            code,reason_text=REASONS[reason]
            if code!=error.code:
                return diagnostic,{'status':'different_original_refusal_code_retained','reason':reason,
                                   'native_refusal_code':error.code,'preflight_reason_code':code}
            result=deepcopy(diagnostic)
            result['message']=code+': '+(f'line {line}: ' if line is not None else '')+reason_text
            result['line']=line
            result['column']=1 if span is not None else None
            result['span']=span
            return result,{'status':'exact_preflight_display','reason':reason}
        finally:self._check(owner)
