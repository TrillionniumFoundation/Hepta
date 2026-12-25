"""Explicit developer native arena relocation/position row transport."""
import ctypes,struct
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_json_decode_native import materialize
from hepta.hia_json_source_positions_native import MAX_BYTES,MAX_NODES
HEADER=struct.Struct('<4Q')
MAX_ARENA=31457344
INVALID='invalid HIA JSON source-position arena'
class NativeArenaTransport(NativeHiaJsonImage):
    def _call(self,frame,cap,scratch):
        inp=ctypes.create_string_buffer(frame)
        out=ctypes.create_string_buffer(max(1,cap));w=ctypes.create_string_buffer(max(1,scratch))
        result=self._entry(inp,len(frame),out,cap,w,scratch)
        return result,out.raw[:result] if 0<=result<=cap else b''
    @staticmethod
    def _domain(arena,wire):
        if type(arena) is not bytes or not 64<=len(arena)<=MAX_ARENA or type(wire) is not bytes or len(wire)>MAX_BYTES:
            raise ValueError(INVALID)
    def relocate(self,arena,wire):
        self._domain(arena,wire)
        frame=HEADER.pack(1,len(arena),len(wire),0)+arena
        result,legacy=self._call(frame,len(arena),0)
        if not 64<=result<=len(arena):raise ValueError(INVALID)
        return legacy
    def validate(self,arena,wire):
        self._domain(arena,wire)
        frame=HEADER.pack(2,len(arena),len(wire),0)+arena+wire
        scratch=min(MAX_NODES,len(arena)//88)*8+8
        result,raw=self._call(frame,8,scratch)
        if result!=8:raise ValueError(INVALID)
        return struct.unpack('<Q',raw)[0]
def relocated_validated_value(transport,arena,wire):
    if type(transport) is not NativeArenaTransport:raise ValueError('exact native arena transport required')
    legacy=transport.relocate(arena,wire)
    try:value=materialize(legacy,wire)
    except (ValueError,UnicodeError,OverflowError,struct.error) as exc:raise ValueError(INVALID) from exc
    transport.validate(arena,wire)
    return value
