"""Neutral ordered numeric author-layout transport; no hosted plan."""
import re,struct
MAGIC=int.from_bytes(b'HIALAY01','little')
OUT=int.from_bytes(b'HIALYO01','little')
INVALID=0xffffffff;NO_SPACE=0xfffffffe
TYPE_NAMES=('u64','usize','u32','u8','bool','readbuf','mutbuf','buffer','chain','u16','i64','isize','i32','i8','i16','unit')
TYPES={k:i+1 for i,k in enumerate(TYPE_NAMES)}
MAX_ROWS=256;MAX_OUT=56+MAX_ROWS*24
def require(ok,msg):
    if not ok:raise ValueError('native author layout: '+msg)
def numeric(name,prefix):
    require(type(name) is str and re.fullmatch(prefix+r'(0|[1-9][0-9]*)',name) is not None,'exact numeric label')
    return int(name[1:])+1
def typename(code):
    require(type(code) is int and 1<=code<=len(TYPE_NAMES),'output type code')
    return TYPE_NAMES[code-1]
def value_pair(row):
    k,v,t=row
    require(1<=v<=2048,'output slot')
    return ('v'+str(v-1),typename(t))
def frame(op,nxt,blocks,target,rows,keys=()):
    require(len(rows)<=MAX_ROWS and len(keys)<=MAX_ROWS,'bounded row extent')
    return struct.pack('<8Q',MAGIC,1,op,nxt,blocks,target,len(rows),len(keys))+b''.join(struct.pack('<3Q',*r) for r in rows)+b''.join(struct.pack('<Q',k) for k in keys)
class Binding:
    def __init__(self):
        self.names=[];self.ids={}
    def key(self,name):
        require(type(name) is str,'key spelling')
        if name not in self.ids:
            require(len(self.names)<512,'local key identity bound')
            self.names.append(name);self.ids[name]=len(self.names)
        return self.ids[name]
    def name(self,k):
        require(1<=k<=len(self.names),'output key binding')
        return self.names[k-1]
    def rows(self,env):
        require(type(env) is dict,'exact environment')
        return [(self.key(k),numeric(v[0],'v'),TYPES[v[1]]) for k,v in env.items()]
def decode(raw,op):
    require(type(raw) is bytes and 56<=len(raw)<=MAX_OUT and (len(raw)-56)%24==0,'output extent')
    magic,version,kind,nxt,blocks,count,target=struct.unpack_from('<7Q',raw)
    require((magic,version,kind)==(OUT,1,op) and count<=MAX_ROWS and len(raw)==56+24*count,'output header')
    rows=tuple(struct.iter_unpack('<3Q',raw[56:]))
    require(all(1<=v<=2048 and 1<=t<=16 for k,v,t in rows),'numeric row bounds')
    if op in (1,2):
        require(blocks==target==0 and count==1 and rows[0][0]==0 and (2<=nxt<=2049 if op==1 else nxt==0),'single result geometry')
    else:
        require(1<=nxt<=2049 and 0<=blocks<=256 and 1<=target<=blocks and all(1<=k<=512 for k,v,t in rows),'block result geometry')
        if op==3:require(target==blocks and len(set(k for k,v,t in rows))==count,'fresh result geometry')
    return nxt,blocks,target,rows
