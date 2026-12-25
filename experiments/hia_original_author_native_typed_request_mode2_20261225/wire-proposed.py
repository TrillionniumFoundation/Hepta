"""Proposed detached mode2 wire only; no native execution or selected syntax decisions."""
import struct
MAGIC=int.from_bytes(b'HIAEXI01','little')
PARSER=int.from_bytes(b'HIAEXP02','little')
SEMANTIC=int.from_bytes(b'HIAEXP01','little')
MAX=1048576
OUT=456
FAIL=0xfffffffd
SOURCE=109674
TABLE=28288
ROUTE=192
SSA_BOUND=2048
TYPE_NAMES=('u64','usize','u32','u8','bool','readbuf','mutbuf','buffer','chain','u16','i64','isize','i32','i8','i16','unit')

def require(ok,msg):
    if not ok:raise ValueError('mode2 mechanical transfer: '+msg)

def frame(slot,statement,ordinal,request,result,source,actual_route,actual_table,children):
    """Children are actual returned (raw descriptor ordinal, typed SSA id, type).
    No host callee/selector/signature selection or old expected frame input.
    """
    require(type(slot)is int and 1<=slot<=126 and type(statement)is int and 1<=statement<=512 and type(ordinal)is int and 1<=ordinal<=128,'coordinate')
    require(all(type(x)is bytes for x in (request,result,source,actual_route,actual_table)),'immutable input')
    require(len(source)==SOURCE and len(actual_route)==ROUTE and len(actual_table)==TABLE and len(request)>=64 and len(result)>=64,'fixed lengths')
    m,t,b,size,*z=struct.unpack_from('<8Q',request)
    require(m==PARSER and 1<=t<=128 and 1<=b and b+t<=32495 and size==SOURCE and len(request)==64+32*t and not any(z),'parser request geometry')
    n=struct.unpack_from('<Q',result,8)[0]
    require(1<=ordinal<=n<=128 and len(result)==64+256*n,'parser result extent')
    start=struct.unpack_from('<Q',request,72)[0]&0xffffffff
    end=struct.unpack_from('<Q',request,64+32*(t-1)+8)[0]>>32
    require(0<=start<end<=SOURCE,'contiguous raw source extent')
    require(type(children) in (tuple,list) and len(children)<=16,'returned child row extent')
    rows=[]
    for child,ssa,ty in children:
        require(type(child)is int and 1<=child<=128,'child descriptor ordinal')
        require(type(ssa)is str and ssa.startswith('v') and ssa[1:].isascii() and ssa[1:].isdigit(),'SSA spelling')
        v=int(ssa[1:]);require(ssa=='v'+str(v) and 0<=v<SSA_BOUND,'SSA range')
        require(type(ty)is str and ty in TYPE_NAMES,'typed child vocabulary')
        rows.append(struct.pack('<3Q',child,v+1,TYPE_NAMES.index(ty)+1))
    out=struct.pack('<16Q',MAGIC,1,2,slot,statement,ordinal,len(request),len(result),start,end-start,ROUTE,TABLE,len(rows),24*len(rows),0,0)+request+result+source[start:end]+actual_route+actual_table+b''.join(rows)
    require(len(out)<=MAX,'original unchanged input cap')
    return out

def decode(raw,coordinate):
    """Independent output geometry only; return actual old semantic frame."""
    require(type(raw)is bytes and len(raw)==OUT,'output extent')
    m,v,f,s,i,target,size,z=struct.unpack_from('<8Q',raw)
    require((m,v)==(MAGIC,1) and (f,s,i)==coordinate and 0<=target<=126 and size==392 and z==0,'output coordinate/target/extent')
    packet=raw[64:]
    magic,kind,selector,n,has_sig,arity,ret,namelen,flags,name,*types=struct.unpack('<9Q64s32Q',packet)
    require(magic==SEMANTIC and kind in (1,2,3) and n<=16 and has_sig in (0,1) and arity<=16 and ret<=16 and namelen<=64,'old frame header')
    require(not any(name[namelen:]) and all(1<=x<=16 for x in types[:n]) and not any(types[n:16]) and all(1<=x<=16 for x in types[16:16+arity]) and not any(types[16+arity:]),'old frame vector padding')
    require((target==0 and has_sig==arity==ret==0) or (target>0 and kind==3 and has_sig==1 and 1<=ret<=16),'target/signature relationship')
    require((kind==1 and 1<=selector<=8 and n==2 and namelen==flags==0 and target==0) or (kind==2 and 1<=selector<=6 and n==2 and namelen==0 and flags==1 and target==0) or (kind==3 and selector==flags==0 and 1<=namelen<=64),'old frame selected shape')
    return target,packet
