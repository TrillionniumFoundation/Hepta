"""Neutral mechanical Python graph field transport; all JSON serialization native."""
from hashlib import sha256
import ctypes
from .hia_json_preflight_native import NativeHiaJsonImage,MAX_BYTES,MAX_DEPTH,MAX_NODES
WORKSPACE_BYTES=1368
MAX_INT_BITS=4096

def graph_records(document):
    """Preorder typed fields, no JSON encoding, callbacks, decimals or escape policy."""
    out=bytearray();nodes=0;pending=1;stack=[('value',document,0)]
    def append(raw):
        if len(raw)>MAX_BYTES-len(out):raise OverflowError('native graph record byte bound')
        out.extend(raw)
    def string(tag,value):
        if type(value) is not str:raise ValueError('native graph requires ordinary string keys')
        if len(value)>MAX_BYTES:raise OverflowError('native graph string byte bound')
        raw=value.encode('utf-8','strict')
        append(bytes((tag,))+len(raw).to_bytes(4,'little'));append(raw)
    while stack:
        role,v,depth=stack.pop()
        if role=='end':append(bytes((v,)));continue
        if role=='key':string(8,v);continue
        pending-=1;nodes+=1
        if nodes>MAX_NODES or depth>MAX_DEPTH:raise OverflowError('native graph node/depth bound')
        k=type(v)
        if k is dict:
            if len(v)>MAX_NODES-nodes-pending:raise OverflowError('native graph node bound')
            pending+=len(v);append(b'\x07');stack.append(('end',10,depth))
            for key,item in reversed(v.items()):
                stack.append(('value',item,depth+1));stack.append(('key',key,depth))
        elif k is list or k is tuple:
            if len(v)>MAX_NODES-nodes-pending:raise OverflowError('native graph node bound')
            pending+=len(v);append(b'\x06');stack.append(('end',9,depth))
            stack.extend(('value',item,depth+1) for item in reversed(v))
        elif k is str:string(5,v)
        elif k is int:
            mag=abs(v);bits=mag.bit_length()
            if bits>MAX_INT_BITS:raise OverflowError('native graph magnitude bound')
            raw=mag.to_bytes((bits+7)//8,'big')
            append(b'\x04'+bytes((int(v<0),))+len(raw).to_bytes(4,'little'));append(raw)
        elif k is bool:append(b'\x03' if v else b'\x02')
        elif v is None:append(b'\x01')
        else:raise ValueError('native graph requires exact builtin integer JSON values')
    return bytes(out)

class NativeGraphSerializer(NativeHiaJsonImage):
    def serialize_records(self,record,capacity=None):
        if type(record) is not bytes or not 0<len(record)<=MAX_BYTES:raise ValueError('native graph record input profile')
        if capacity is None:capacity=min(MAX_BYTES,len(record)*7)
        if type(capacity) is not int or not 0<=capacity<=MAX_BYTES:raise ValueError('native graph capacity profile')
        source=ctypes.create_string_buffer(record);output=ctypes.create_string_buffer(max(1,capacity));scratch=ctypes.create_string_buffer(WORKSPACE_BYTES)
        result=self._entry(source,len(record),output,capacity,scratch,WORKSPACE_BYTES)
        if result==0xfffffffe:raise OverflowError('native graph output/depth/node budget')
        if result==0xffffffff:raise ValueError('native graph invalid record')
        if result==0xfffffffd:raise RuntimeError('native graph scratch invariant')
        if not 0<result<=capacity:raise RuntimeError('native graph returned invalid extent')
        return output.raw[:result]
    def serialize(self,document):
        return self.serialize_records(graph_records(document))

from pathlib import Path
SOURCE=Path(__file__).with_name("_json_graph")/"json-graph-records.hepta"
SCHEMA="hepta.hia.json-graph-records-development.v1"
SOURCE_SHA256="ccff1768a80394e5e53df63497745e0a21f40cdbb6cbad776435df9d04f1ce99"
IMAGE_SHA256="7e03ce6174506fec6250992df12e3686783142eacdcec95362c2290c4dcd6fb9"
