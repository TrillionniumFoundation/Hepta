"""Distinct HIALIN02 full-raw-cap selected developer line span.

No global selection, default installation, registry or loader modification.
An existing exact mapped owner must be passed explicitly for each fallback.
"""
from hashlib import sha256
from pathlib import Path
import struct

SCHEMA="hepta.hia.source-line-span-local-development.v2"
SOURCE=Path(__file__).with_name("_source_display_v1")/"source-line-span-v2.hepta"
SOURCE_SHA256="3cc9a8df383a67ad6580c81a0601144eb9249c800e36275cef6686f5bced33e5"
IMAGE_SHA256="a3b2af3034338ec1e9fcd4d56ee623809baf22d393b4e58ae336569e67016790"
COMPILER_SHA256="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
COLD_SHA256="17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f"
FRAME=struct.Struct("<8s3Q")
RESULT=struct.Struct("<5Q")
MAX_SOURCE=1<<20
MAX_LINE=(1<<64)-1

from .hia_source_line_span_explicit import ExplicitSourceLineSpanUnsupported,_span

class ExplicitSourceLineSpanV2:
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
        from hepta.hia_local_pure_display_cli import LocalPureDisplayBinding
        from hepta.hia_producer_scope_state import LOCAL_PURE_MAPPED_SOURCE_V1
        if (type(owner) is not LocalPureMappedSourceBinding
                or LOCAL_PURE_MAPPED_SOURCE_V1.get() is not owner
                or type(owner.display_companion) is not LocalPureDisplayBinding
                or owner.display_companion.diagnostic_version!=3
                or owner.display_companion.line is not self):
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
                raise ExplicitSourceLineSpanUnsupported("source-line outside exact HIALIN02 bounded display domain")
            from hepta.hia_json_preflight_native import ctypes
            header=FRAME.pack(b"HIALIN02",line,len(raw),0)
            inp=ctypes.create_string_buffer(raw,max(1,len(raw)))
            out=ctypes.create_string_buffer(b"\xa5"*RESULT.size,RESULT.size)
            work=ctypes.create_string_buffer(header,FRAME.size)
            code=self._native._checked_default_entry(inp,len(raw),out,RESULT.size,work,FRAME.size)
            if inp.raw[:len(raw)]!=raw or work.raw!=header:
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

