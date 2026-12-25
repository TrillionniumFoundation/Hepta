"""Isolated developer display-only grammar companion after exact lexical unknown."""
from hashlib import sha256
from pathlib import Path
from copy import deepcopy
import struct
SCHEMA='hepta.hia.bare-return-display-reason-local-development.v1'
SOURCE=Path(__file__).with_name('_source_display_v1')/'display-bare-return-reason.hepta'
SOURCE_SHA256='eb7f70230b30c02ce91afb050b187135e597e27d73bc67b2082cfe23ad2429ba'
IMAGE_SHA256='d30829b1ae118ca584f0056f1bb4f869de70cf01f19f58caabbb9eebd7c86ba7'
COMPILER_SHA256='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
COLD_SHA256='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
RESULT=struct.Struct('<5Q')
MAX_SOURCE=1<<20

class ExplicitBareReturnReason:
    def __init__(self,manifest_path,manifest_sha256):
        from hepta import hia_native_helpers as h
        from hepta.hia_local_pure_parser_ssa_v2 import _foreign_scope_active
        from hepta.hia_producer_scope_state import LOCAL_PURE_MAPPED_SOURCE_V1,LOCAL_PURE_PARSER_SSA_V2,LOCAL_PURE_PRETTY_JSON_V1
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        if (h.native_helpers_scope_active() or h._selectors() or _foreign_scope_active()
                or LOCAL_PURE_MAPPED_SOURCE_V1.get() is not None or LOCAL_PURE_PARSER_SSA_V2.get() is not None
                or LOCAL_PURE_PRETTY_JSON_V1.get() is not None):
            raise ValueError('bare-return display bind before local scope')
        m=h._read(h._path(manifest_path),h.MAX_MANIFEST_BYTES)
        if not h._digest(manifest_sha256) or sha256(m.raw).hexdigest()!=manifest_sha256:
            raise ValueError('bare-return manifest exact digest required')
        d=h._decode(m.raw)
        if (type(d) is not dict or set(d)!={'schema','source_sha256','image_path','image_sha256','compiler_sha256','cold_report_path','cold_report_sha256'}
                or d['schema']!=SCHEMA or d['source_sha256']!=SOURCE_SHA256
                or d['image_sha256']!=IMAGE_SHA256 or d['compiler_sha256']!=COMPILER_SHA256
                or d['cold_report_sha256']!=COLD_SHA256):
            raise ValueError('bare-return exact manifest fields')
        source=h._read(SOURCE,h.MAX_SOURCE_BYTES)
        image=h._read(h._path(d['image_path'],m.path.parent),h.MAX_IMAGE_BYTES)
        cold=h._read(h._path(d['cold_report_path'],m.path.parent),h.MAX_SOURCE_BYTES)
        if sha256(source.raw).hexdigest()!=SOURCE_SHA256 or sha256(image.raw).hexdigest()!=IMAGE_SHA256 or sha256(cold.raw).hexdigest()!=COLD_SHA256:
            raise ValueError('bare-return pinned selected bytes mismatch')
        self._snapshots=((m,h.MAX_MANIFEST_BYTES),(source,h.MAX_SOURCE_BYTES),(image,h.MAX_IMAGE_BYTES),(cold,h.MAX_SOURCE_BYTES))
        self._native=NativeHiaJsonImage(image.raw,IMAGE_SHA256)
        self._native.admitted_source_sha256=SOURCE_SHA256
        self._native.admitted_manifest_sha256=manifest_sha256
        self.check_files()

    def check_files(self):
        from hepta import hia_native_helpers as h
        for before,limit in self._snapshots:
            if h._read(before.path,limit)!=before:
                raise ValueError('bare-return selected files changed')

    def _check(self,owner):
        from hepta.hia_local_pure_mapped_cli import LocalPureMappedSourceBinding
        from hepta.hia_local_pure_display_cli import LocalPureDisplayBinding
        from hepta.hia_producer_scope_state import LOCAL_PURE_MAPPED_SOURCE_V1
        if type(owner) is not LocalPureMappedSourceBinding or LOCAL_PURE_MAPPED_SOURCE_V1.get() is not owner or type(owner.display_companion) is not LocalPureDisplayBinding or owner.display_companion.grammar is not self:
            raise ValueError('bare-return outside original exact scoped display')
        owner.display_companion.check(owner)
        self.check_files()

    def _classify(self,owner,raw):
        self._check(owner)
        try:
            if type(raw) is not bytes or len(raw)>MAX_SOURCE:
                raise ValueError('bare-return raw outside bounded domain')
            from hepta.hia_json_preflight_native import ctypes
            inp=ctypes.create_string_buffer(raw,max(1,len(raw)))
            out=ctypes.create_string_buffer(b'\xa5'*RESULT.size,RESULT.size)
            work=ctypes.create_string_buffer(b'\x5a',1)
            code=self._native._checked_default_entry(inp,len(raw),out,RESULT.size,work,1)
            if inp.raw[:len(raw)]!=raw or work.raw!=b'\x5a':
                raise ValueError('bare-return source/workspace mutation')
            if code!=RESULT.size:
                raise ValueError('bare-return unexpected native extent')
            reason,line,start,end,column=RESULT.unpack(out.raw)
            if reason==0:
                if any((line,start,end,column)):raise ValueError('bare-return malformed unknown')
                return None
            if (reason!=6 or not 1<=line<=len(raw)+1 or not 0<=start<=end<=len(raw)
                    or column!=end-start+1):
                raise ValueError('bare-return malformed exact closed-prefix result')
            return {'kind':'source_line','line':line,'column':1,'end_line':line,'end_column':column,'byte_start':start,'byte_end':end}
        finally:self._check(owner)

    def project_after_lexical(self,owner,error,raw,diagnostic,effect):
        """Called by exact display companion immediately following its actual
        original preflight native projection on this same refusal.
        """
        from hepta.hia_agent_assembly import HIAAssemblyRejected
        self._check(owner)
        try:
            if effect!={'status':'unknown_grammar_retained','reason':0}:
                return diagnostic,{'status':'not_native_lexical_reason_zero'}
            if (type(error) is not HIAAssemblyRejected or error.phase!='syntax'
                    or error.code!='E_HIA_ASSEMBLY' or type(error.line) is not int or error.line<1
                    or getattr(error,'native_diagnostic_reason',None) not in (None,0)
                    or str(error)!=f'E_HIA_ASSEMBLY: line {error.line}: native assembly syntax refused'):
                return diagnostic,{'status':'retain_nongeneric_or_unlocated_refusal'}
            if (type(raw) is not bytes or type(diagnostic) is not dict
                    or diagnostic.get('source_sha256')!=sha256(raw).hexdigest() or diagnostic.get('source_bytes')!=len(raw)
                    or diagnostic.get('code')!=error.code or diagnostic.get('message')!=str(error)
                    or diagnostic.get('line')!=error.line or diagnostic.get('phase')!='syntax'
                    or diagnostic.get('core_location') is not None or diagnostic.get('related')!=[]):
                raise ValueError('bare-return original refusal/source identity mismatch')
            candidate=self._classify(owner,raw)
            if candidate is None:return diagnostic,{'status':'unknown_canonical_prefix'}
            if candidate['line']!=error.line or diagnostic.get('span')!=candidate:
                return diagnostic,{'status':'retain_original_line_or_span_conflict'}
            result=deepcopy(diagnostic)
            result['message']=f'E_HIA_ASSEMBLY: line {error.line}: expected typed instruction or explicit terminator'
            return result,{'status':'exact_bare_return_display','reason':6,'line':error.line}
        finally:self._check(owner)
