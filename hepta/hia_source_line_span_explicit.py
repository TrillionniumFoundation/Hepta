"""Unregistered local mapped source-line display companion (developer proposal).

No global selection, default installation, registry or loader modification.
An existing exact mapped owner must be passed explicitly for each fallback.
"""
from hashlib import sha256
from pathlib import Path
import struct

SCHEMA="hepta.hia.source-line-span-local-development.v1"
SOURCE=Path(__file__).with_name("_source_display_v1")/"source-line-span.hepta"
SOURCE_SHA256="eb581d4c0c17c69fdea8b0ad952c7921ee95682e9c87a3b98f9e60d2ef160353"
IMAGE_SHA256="4751d23be93c95230cf3663f0927c2a4fa21ea409da19cdc1c585be7c5acad69"
COMPILER_SHA256="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
COLD_SHA256="2dc1f9c63613afbaec21dbb18c008bc94c93a324e754cbf1a4086b9d4533631b"
FRAME=struct.Struct("<8s3Q")
RESULT=struct.Struct("<5Q")
MAX_SOURCE=(1<<20)-FRAME.size
MAX_LINE=(1<<64)-1

class ExplicitSourceLineSpanUnsupported(ValueError):
    """Selected display companion cannot represent this source or line."""

def _span(result, raw_length, line):
    if type(result) is not bytes or len(result)!=RESULT.size:
        raise ValueError("malformed native source-line result size")
    present, selected, start, end, column=RESULT.unpack(result)
    if present==0:
        if any((selected,start,end,column)):
            raise ValueError("malformed absent source-line result")
        return None
    if (present!=1 or selected!=line or not 0<=start<=end<=raw_length
            or not 1<=column<=end-start+1):
        raise ValueError("malformed native source-line result fields")
    return {"kind":"source_line","line":selected,"column":1,
            "end_line":selected,"end_column":column,
            "byte_start":start,"byte_end":end}

class ExplicitSourceLineSpan:
    """Bound exact known developer image; never dispatch via host oracle.

    Must be constructed before a mapped scope begins and supplied directly to
    the later display call. File readback and mapped scope checks bracket any
    native invocation. No source or image selection can occur via environment.
    """
    def __init__(self, manifest_path, manifest_sha256):
        from hepta import hia_native_helpers as h
        from hepta.hia_local_pure_parser_ssa_v2 import _foreign_scope_active
        from hepta.hia_producer_scope_state import LOCAL_PURE_MAPPED_SOURCE_V1, LOCAL_PURE_PARSER_SSA_V2
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        if (h.native_helpers_scope_active() or h._selectors() or _foreign_scope_active()
                or LOCAL_PURE_MAPPED_SOURCE_V1.get() is not None
                or LOCAL_PURE_PARSER_SSA_V2.get() is not None):
            raise ValueError("line span must be locally bound before a selected scope")
        manifest=h._read(h._path(manifest_path),h.MAX_MANIFEST_BYTES)
        if not h._digest(manifest_sha256) or sha256(manifest.raw).hexdigest()!=manifest_sha256:
            raise ValueError("exact source-line manifest digest required")
        record=h._decode(manifest.raw)
        if (type(record) is not dict or set(record)!={"schema","source_sha256",
                "image_path","image_sha256","compiler_sha256","cold_report_path","cold_report_sha256"}
                or record["schema"]!=SCHEMA or record["source_sha256"]!=SOURCE_SHA256
                or record["image_sha256"]!=IMAGE_SHA256 or record["compiler_sha256"]!=COMPILER_SHA256
                or record["cold_report_sha256"]!=COLD_SHA256):
            raise ValueError("invalid exact source-line companion manifest")
        source=h._read(SOURCE,h.MAX_SOURCE_BYTES)
        image=h._read(h._path(record["image_path"],manifest.path.parent),h.MAX_IMAGE_BYTES)
        cold=h._read(h._path(record["cold_report_path"],manifest.path.parent),h.MAX_SOURCE_BYTES)
        if (sha256(source.raw).hexdigest()!=SOURCE_SHA256
                or sha256(image.raw).hexdigest()!=IMAGE_SHA256
                or sha256(cold.raw).hexdigest()!=COLD_SHA256):
            raise ValueError("source-line companion pinned bytes changed")
        self._snapshots=((manifest,h.MAX_MANIFEST_BYTES),(source,h.MAX_SOURCE_BYTES),
                         (image,h.MAX_IMAGE_BYTES),(cold,h.MAX_SOURCE_BYTES))
        self._native=NativeHiaJsonImage(image.raw,IMAGE_SHA256)
        self._native.admitted_source_sha256=SOURCE_SHA256
        self._native.admitted_manifest_sha256=manifest_sha256
        self.check_files()

    def check_files(self):
        from hepta import hia_native_helpers as h
        for snapshot,limit in self._snapshots:
            if h._read(snapshot.path,limit)!=snapshot:
                raise ValueError("source-line companion selected files changed")

    def _check(self, owner):
        from hepta.hia_local_pure_mapped_cli import LocalPureMappedSourceBinding
        from hepta.hia_producer_scope_state import LOCAL_PURE_MAPPED_SOURCE_V1
        if (type(owner) is not LocalPureMappedSourceBinding
                or LOCAL_PURE_MAPPED_SOURCE_V1.get() is not owner):
            raise ValueError("source-line fallback outside exact mapped owner")
        owner.check()
        self.check_files()

    def span(self, owner, raw, line):
        """No invisible hosted retry: unsupported positive input is an error.

        Non-bytes/no known positive integer line remains the host API boundary;
        valid positive wire inputs execute exact native candidate.
        """
        self._check(owner)
        try:
            if type(raw) is not bytes or type(line) is not int or line<1:
                return None
            if len(raw)>MAX_SOURCE or line>MAX_LINE:
                raise ExplicitSourceLineSpanUnsupported("source-line outside exact HIALIN01 bounded display domain")
            from hepta.hia_json_preflight_native import ctypes
            wire=FRAME.pack(b"HIALIN01",line,len(raw),0)+raw
            inp=ctypes.create_string_buffer(wire)
            out=ctypes.create_string_buffer(b"\xa5"*RESULT.size,RESULT.size)
            work=ctypes.create_string_buffer(b"\x5a",1)
            code=self._native._checked_default_entry(inp,len(wire),out,RESULT.size,work,1)
            if inp.raw[:len(wire)]!=wire or work.raw!=b"\x5a":
                raise ValueError("native source-line request or workspace mutated")
            if code in (0xffffffff,0xfffffffe):
                if out.raw!=b"\xa5"*RESULT.size:
                    raise ValueError("native source-line refusal mutated output")
                raise ExplicitSourceLineSpanUnsupported("native source-line refused bounded display wire")
            if type(code) is not int or code!=RESULT.size:
                raise ValueError("native source-line returned malformed extent")
            return _span(out.raw,len(raw),line)
        finally:
            self._check(owner)

def explicit_fallback(binding, owner, raw, line, existing_span, existing_column):
    """Mechanical fallback precedence; future consumer must pass exact binding.

    The binder still owns the prior structural/token span and all original
    exception/admission state. Only an absent span may invoke line display.
    """
    if type(binding) is not ExplicitSourceLineSpan:
        raise TypeError("explicit source-line binding required")
    binding._check(owner)
    if existing_span is not None:
        return existing_span,existing_column
    span=binding.span(owner,raw,line)
    return span,1 if span is not None else existing_column
