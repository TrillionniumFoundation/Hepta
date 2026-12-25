"""Neutral existing native raw-envelope transport; never precomputes output labels/JSON."""
import struct
MAGIC=int.from_bytes(b'HIAENV01','little');HEADER=128;LIMIT=1048576
MODES={'function':1,'initial':2,'fresh':3,'ret':4,'jump':5,'branch':6,'module_open':7,'module_close':8,'function_close':9,'comma':10}
def frame(mode,*,ordinal=0,block=0,slot=0,typ=0,source=b'',headers=b'',tokens=b'',params=(),a=b'',b=b'',return_type=b'',stmt=0):
 m=MODES[mode];assert len(tokens)%40==0 and all(len(x)==80 for x in params)
 head=struct.pack('<16Q',MAGIC,m,ordinal,block,slot,typ,len(source),len(headers),len(tokens)//40,len(params),len(a),len(b),len(return_type),stmt,0,0)
 raw=head+source+headers+tokens+b''.join(params)+a+b+return_type;assert len(raw)<=LIMIT;return raw
def numeric(s,prefix):
 assert type(s) is str and s.startswith(prefix) and s[len(prefix):].isascii() and s[len(prefix):].isdigit() and s==prefix+str(int(s[len(prefix):]))
 return int(s[len(prefix):])+1
TYPES={k:i+1 for i,k in enumerate(('u64','usize','u32','u8','bool','readbuf','mutbuf','buffer','chain','u16','i64','isize','i32','i8','i16','unit'))}
