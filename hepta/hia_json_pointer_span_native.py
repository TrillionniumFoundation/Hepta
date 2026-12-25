"""Explicit developer positional selection. Existing arena/value validator remains."""
from hashlib import sha256
import ctypes,struct
from .hia_json_preflight_native import NativeHiaJsonImage
from .hia_json_source_positions_native import PositionedJson,MAX_BYTES,MAX_NODES
HEADER=struct.Struct('<4Q')
TRIPLE=struct.Struct('<3Q')
PAIR=struct.Struct('<2Q')
WORKSPACE=32768
MAX_ARENA=31457344

class NativePositionSelection(NativeHiaJsonImage):
    def _call(self,frame,capacity):
        source=ctypes.create_string_buffer(frame)
        output=ctypes.create_string_buffer(max(1,capacity))
        work=ctypes.create_string_buffer(WORKSPACE)
        result=self._entry(source,len(frame),output,capacity,work,WORKSPACE)
        return result,output.raw[:result] if 0<=result<=capacity else b''
    def pointer(self,arena,path,*,key=False):
        if type(path) is not str or len(path)>4096:
            raise ValueError('a bounded JSON pointer is required')
        if type(arena) is not bytes or not 64<=len(arena)<=MAX_ARENA or type(key) is not bool:
            raise ValueError('outside native pointer transport profile')
        # Surrogate-pass preserves the original Python string comparison
        # domain; no valid decoded arena key can equal a surrogate string.
        raw=path.encode('utf-8','surrogatepass')
        frame=HEADER.pack(1,len(arena),len(raw),int(key))+arena+raw
        code,output=self._call(frame,TRIPLE.size)
        if code==0xfffffff0:raise ValueError('a bounded JSON pointer is required')
        if code==0xfffffff1:raise ValueError('source pointer exceeds the Core depth bound')
        if code==0xfffffff2:raise ValueError('invalid JSON pointer escape')
        if code==0xfffffff3:raise KeyError(path)
        if code==0xfffffff4:raise KeyError('JSON node has no object key: '+path)
        if code!=TRIPLE.size:raise ValueError('invalid native position pointer frame')
        return TRIPLE.unpack(output)
    def coordinates(self,wire,points):
        if type(wire) is not bytes or len(wire)>MAX_BYTES or type(points) is not list or len(points)>MAX_NODES*2:
            raise ValueError('outside native coordinate frame')
        if any(type(p) is not int or not 0<=p<=len(wire) for p in points):
            raise ValueError('outside native coordinate endpoint profile')
        frame=HEADER.pack(2,len(wire),len(points),0)+wire+b''.join(struct.pack('<Q',p) for p in points)
        capacity=PAIR.size*len(points)
        code,output=self._call(frame,capacity)
        if code==0xfffffff5:raise ValueError('native coordinate invalid UTF-8 segment')
        if code!=capacity:raise ValueError('invalid native coordinate frame')
        return list(PAIR.iter_unpack(output))

class ExplicitNativePositionedJson:
    """Original validation and materialization, then no hosted pointer/spans."""
    def __init__(self,selector,arena,wire):
        if type(selector) is not NativePositionSelection:
            raise ValueError('exact native position selector required')
        # No bypass or substitute for the original complete arena validator.
        reference=PositionedJson(arena,wire)
        self.value=reference.value
        self.source_sha256=reference.source_sha256
        self._selector=selector;self._arena=arena;self.wire=wire
    def node(self,path):
        return self._selector.pointer(self._arena,path)[0]
    def spans(self,paths,*,keys=False):
        if type(paths) not in (list,tuple) or len(paths)>MAX_NODES:
            raise ValueError('a bounded sequence of JSON pointers is required')
        if type(keys) is not bool:raise ValueError('outside native position key mode')
        spans=[]
        for path in paths:
            _,begin,finish=self._selector.pointer(self._arena,path,key=keys)
            spans.append({'kind':'json_key' if keys else 'json_value','path':path,'byte_start':begin,'byte_end':finish})
        points=sorted({v for span in spans for v in (span['byte_start'],span['byte_end'])})
        positions=dict(zip(points,self._selector.coordinates(self.wire,points)))
        for span in spans:
            span['line'],span['column']=positions[span['byte_start']]
            span['end_line'],span['end_column']=positions[span['byte_end']]
        return spans
    def span(self,path,*,key=False):
        return self.spans([path],keys=key)[0]

# A distinct explicit developer binding. It does not register a selector or
# replace the ordinary native/source-position loader or admission authority.
from pathlib import Path
import os
SOURCE=Path(__file__).with_name("_json_pointer_span")/"json-pointer-span.hepta"
SCHEMA="hepta.hia.json-pointer-span-development.v1"
SOURCE_SHA256="a0f7a8ba44a479a1638909e5d621b423d057058e0f921500816d1454f77b901e"
IMAGE_SHA256="c0f1b69a7a3a399aea0e163c5350f12f0716c3492c9de5b331b346573a37c76d"
COMPILER_SHA256="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
_UNREGISTERED_SELECTOR="HEPTA_HIA_JSON_POINTER_SPAN_MANIFEST"


class NativePointerSpanBinding:
    """Exact external developer manifest and immutable direct package source/image."""
    @staticmethod
    def _check_scope():
        from . import hia_native_helpers as h
        from .hia_local_pure_parser_ssa_v2 import _foreign_scope_active
        from .hia_local_pure_graph_cli import _LOCAL_PURE_GRAPH_V1
        from .hia_producer_scope_state import LOCAL_PURE_MAPPED_SOURCE_V1,LOCAL_PURE_PARSER_SSA_V2,LOCAL_PURE_PRETTY_JSON_V1
        if (h.native_helpers_scope_active() or h._selectors() or _foreign_scope_active()
                or LOCAL_PURE_MAPPED_SOURCE_V1.get() is not None or LOCAL_PURE_PARSER_SSA_V2.get() is not None
                or LOCAL_PURE_PRETTY_JSON_V1.get() is not None or _LOCAL_PURE_GRAPH_V1.get() is not None
                or _UNREGISTERED_SELECTOR in os.environ):
            raise ValueError("explicit pointer/span binding requires an unselected local scope")

    def __init__(self,manifest_path,manifest_sha256):
        from . import hia_native_helpers as h
        self._check_scope()
        manifest=h._read(h._path(manifest_path),h.MAX_MANIFEST_BYTES)
        if not h._digest(manifest_sha256) or sha256(manifest.raw).hexdigest()!=manifest_sha256:
            raise ValueError("exact native pointer/span manifest digest required")
        record=h._decode(manifest.raw)
        if (type(record) is not dict or set(record)!={"schema","source_sha256","image_sha256","image_path","compiler_sha256"}
                or record["schema"]!=SCHEMA or record["source_sha256"]!=SOURCE_SHA256
                or record["image_sha256"]!=IMAGE_SHA256 or record["compiler_sha256"]!=COMPILER_SHA256):
            raise ValueError("invalid explicit pointer/span manifest identity")
        source=h._read(SOURCE,h.MAX_SOURCE_BYTES)
        image=h._read(h._path(record["image_path"],manifest.path.parent),h.MAX_IMAGE_BYTES)
        if sha256(source.raw).hexdigest()!=SOURCE_SHA256 or sha256(image.raw).hexdigest()!=IMAGE_SHA256:
            raise ValueError("native pointer/span exact source/image identity mismatch")
        self.native=NativePositionSelection(image.raw,IMAGE_SHA256)
        self.native.admitted_source_sha256=SOURCE_SHA256
        self.native.admitted_manifest_sha256=manifest_sha256
        self.snapshots=((manifest,h.MAX_MANIFEST_BYTES),(source,h.MAX_SOURCE_BYTES),(image,h.MAX_IMAGE_BYTES))
        self.check_files()

    def check_files(self):
        from . import hia_native_helpers as h
        self._check_scope()
        for before,limit in self.snapshots:
            if h._read(before.path,limit)!=before:
                raise ValueError("explicit native pointer/span selected file changed")


class BoundNativePointerPositions(ExplicitNativePositionedJson):
    """Existing arena validation, immutable selected native pointer/coordinate owner."""
    def __init__(self,binding,arena,wire):
        if type(binding) is not NativePointerSpanBinding:
            raise ValueError("exact native pointer/span binding required")
        self._binding=binding
        binding.check_files()
        try:
            super().__init__(binding.native,arena,wire)
            self._bound_arena=arena;self._bound_wire=wire
        finally:binding.check_files()

    def _check(self):
        if (self._arena is not self._bound_arena or self.wire is not self._bound_wire
                or self._selector is not self._binding.native):
            raise ValueError("native pointer/span original immutable input identity changed")
        self._binding.check_files()

    def node(self,path):
        self._check()
        try:return super().node(path)
        finally:self._check()

    def spans(self,paths,*,keys=False):
        self._check()
        try:return super().spans(paths,keys=keys)
        finally:self._check()


def explicit_native_pointer_positions(arena,wire,*,manifest_path,manifest_sha256):
    """Explicit standalone developer API; original full validation is mandatory."""
    binding=NativePointerSpanBinding(manifest_path,manifest_sha256)
    return BoundNativePointerPositions(binding,arena,wire)
