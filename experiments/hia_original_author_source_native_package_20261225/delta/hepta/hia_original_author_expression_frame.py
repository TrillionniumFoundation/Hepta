"""Native finite author expression AST node record schema."""
import struct
MAGIC=int.from_bytes(b'HIAEXP02','little');HEADER=64;ROW=256;MAX_TOKENS=128;MAX_NODES=128;MAX_ARGS=16;MAX_BOOL_VALUES=16;MAX_DEPTH=4
FIELDS=('kind','subtype','start_token','end_token','leaf_token','child_count')
def frame(token_slice,base,source_size):
 assert len(token_slice)%32==0 and 1<=len(token_slice)//32<=MAX_TOKENS
 return struct.pack('<8Q',MAGIC,len(token_slice)//32,base,source_size,0,0,0,0)+token_slice
def decode(raw):
 v=struct.unpack('<32Q',raw);r=dict(zip(FIELDS,v[:6]));assert r['child_count']<=17 and not any(v[6+r['child_count']:]);r['children']=list(v[6:6+r['child_count']]);return r
