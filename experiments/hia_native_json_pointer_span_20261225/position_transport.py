"""Explicit developer positional selection. Existing arena/value validator remains."""
from hashlib import sha256
import ctypes,struct
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_json_source_positions_native import PositionedJson,MAX_BYTES,MAX_NODES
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
