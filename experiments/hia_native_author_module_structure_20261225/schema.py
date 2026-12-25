"""Native author module boundary and signature record schema."""
import struct
LEX_MAGIC=int.from_bytes(b'HIALEX01','little');MAGIC=int.from_bytes(b'HIAMOD01','little');HEADER=64;ROW=384;MAX_FUNCTIONS=128;MAX_ARGS=16
FIELDS=('def_token','name_token','return_annotation_token','colon_token','body_indent_token','body_dedent_token','first_code_token','last_code_token','parameter_count','source_start','source_end','start_position','end_position','reserved0','reserved1','reserved2')
def decode(raw):
 v=struct.unpack('<48Q',raw);m=dict(zip(FIELDS,v[:16]));m['parameters']=[{'name_token':v[16+2*i],'annotation_token':v[17+2*i]} for i in range(m['parameter_count'])];assert all(x==0 for x in v[16+2*m['parameter_count']:]);return m
