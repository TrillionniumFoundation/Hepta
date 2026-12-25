"""Neutral mechanical original author operation/constant event framing."""
import struct
MAGIC=int.from_bytes(b'HIACCH01','little');ROW=336
OP_NAMES=('const','int.add.checked','int.add.wrap','int.sub.checked','int.sub.wrap','int.mul.checked','int.mul.wrap','int.div.checked','int.rem.checked','int.shl.checked','int.shr.checked','bit.and','bit.or','bit.xor','bit.not','int.neg.checked','compare.eq','compare.ne','compare.lt','compare.le','compare.gt','compare.ge','bool.not','bool.and','bool.or','int.cast','select','buffer.new','buffer.try_new','buffer.len','chain.empty','chain.try_push','chain.pop','chain.is_empty','chain.head_read','chain.head_mut','borrow.read','borrow.mut','loan.end','owner.move','owner.drop','buffer.load','buffer.store','buffer.fill','buffer.copy','buffer.move_within','buffer.swap','buffer.copy_range','buffer.fill_range','call','buffer.load.u64.le','buffer.load.u64.be','buffer.store.u64.le','buffer.store.u64.be')
OPS={k:i+1 for i,k in enumerate(OP_NAMES)};TYPES={k:i+1 for i,k in enumerate(('u64','usize','u32','u8','bool','readbuf','mutbuf','buffer','chain','u16','i64','isize','i32','i8','i16','unit'))};TOTAL=('int.add.wrap','int.sub.wrap','int.mul.wrap','bit.and','bit.or','bit.xor','bit.not','bool.and','bool.or','bool.not','compare.eq','compare.ne','compare.lt','compare.le','compare.gt','compare.ge','select')
def slot(x):
 assert type(x) is str and x.startswith('v') and x[1:].isdigit();return int(x[1:])+1
def integer(v):
 assert type(v) in (bool,int);assert abs(v)<1<<64;return (2 if type(v) is bool else 1,int(v<0),abs(int(v)))
class Relay:
 def __init__(self):self.keys={'mode':1,'value':2,'function':3};self.strings={'wrap':1,'checked':2};self.history=[]
 def intern(self,m,k):
  if k not in m:m[k]=len(m)+1
  assert len(m)<=2048;return m[k]
 def event(self,block,opcode,args,t,attrs,constant=None,is_constant=False):
  block=int(block[1:])+1;assert 1<=block<=256 and len(args)<=16 and len(attrs)<=4
  av=[(slot(a)<<8)|TYPES[typ] for a,typ in args];av += [0]*(16-len(av));props=[]
  for k,v in sorted(attrs.items()):
   ident=self.intern(self.keys,k)
   if type(v) in (bool,int):kind,sign,value=integer(v)
   elif type(v) is str:kind,sign,value=3,0,self.intern(self.strings,v)
   elif v is None:kind,sign,value=4,0,0
   else:raise TypeError('unsupported raw attribute value in developer frame')
   props.extend([ident,kind,sign,value])
  props += [0]*(16-len(props));ck,sign,value=integer(constant) if is_constant else (0,0,0)
  row=struct.pack('<42Q',int(is_constant),block,OPS[opcode],TYPES[t] if t is not None else 0,len(args),len(attrs),ck,sign,value,0,*av,*props);assert len(row)==ROW;return row
 def packet(self,row,next_id):
  assert len(self.history)<2048 and len(row)==ROW;return struct.pack('<8Q',MAGIC,len(self.history)+1,next_id,0,0,0,0,0)+b''.join(self.history)+row
 def record(self,row,result_id):
  out=bytearray(row);struct.pack_into('<Q',out,72,result_id);self.history.append(bytes(out))
