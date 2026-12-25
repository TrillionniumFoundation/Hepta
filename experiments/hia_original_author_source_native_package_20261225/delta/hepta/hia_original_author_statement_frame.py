"""Bounded author body statement/control range schema."""
import struct
MAGIC=int.from_bytes(b'HIASTM01','little');HEADER=64;ROW=128;MAX_TOKENS=2048;MAX_STMTS=512
FIELDS=('kind','start_token','end_token','expression_start','expression_end','target_token','newline_token','parent_owner','parent_branch','depth','else_if_owner','source_start','source_end','start_position','end_position','reserved')
def frame(token_slice,base,source_size):
 assert len(token_slice)%32==0 and 2<=len(token_slice)//32<=MAX_TOKENS
 return struct.pack('<8Q',MAGIC,len(token_slice)//32,base,source_size,0,0,0,0)+token_slice
def decode(raw):return dict(zip(FIELDS,struct.unpack('<16Q',raw)))
