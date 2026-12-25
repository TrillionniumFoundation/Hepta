"""Cache key controls only for synthetic explicit Builder calls, not executable Core."""
import ast

def builder_node():return ast.parse('def synthetic(x:u64,y:u64,c:bool,r:readbuf,w:mutbuf)->u64:\n    return x\n').body[0]
def controls(b):
 x,y,c,r,w=b.params
 # c key preserves distinct Python value type, even when numerically equal.
 for t in ('u64','bool','i64'):
  for v in (1,True,1,True,0,False,0,False,-1,-1):b.c(v,t)
 # Direct const op is not c's memo namespace.
 b.op('const',[],'u64',value=1);b.op('const',[],'u64',value=1)
 for op,args,t in [('int.add.wrap',[x,y],'u64'),('int.add.wrap',[y,x],'u64'),('int.sub.wrap',[x,y],'u64'),('int.mul.wrap',[x,y],'u64'),('bit.and',[x,y],'u64'),('bit.or',[x,y],'u64'),('bit.xor',[x,y],'u64'),('bit.not',[x],'u64'),('bool.and',[c,c],'bool'),('bool.or',[c,c],'bool'),('bool.not',[c],'bool'),('compare.eq',[x,y],'bool'),('compare.ne',[x,y],'bool'),('compare.lt',[x,y],'bool'),('compare.le',[x,y],'bool'),('compare.gt',[x,y],'bool'),('compare.ge',[x,y],'bool'),('select',[c,x,y],'u64')]:
  b.op(op,args,t);b.op(op,args,t)
 # Required cast mode; checked/effect/trap/read/call/resource never reuse.
 for mode in ('wrap','checked','wrap','checked'):b.op('int.cast',[x],'u32',mode=mode)
 idx=b.c(0,'usize');val=b.c(1,'u8')
 for op,args,t,kw in [('int.add.checked',[x,y],'u64',{}),('int.shl.checked',[x,y],'u64',{}),('int.div.checked',[x,y],'u64',{}),('buffer.load',[r,idx],'u8',{}),('buffer.len',[r],'usize',{}),('buffer.store',[w,idx,val],None,{}),('call',[x],'u64',{'function':'f1'}),('int.add.wrap',[x,y],'readbuf',{})]:
  b.op(op,args,t,**kw);b.op(op,args,t,**kw)
 # Key-only probes with arbitrary attrs/mismatched Core types are never executed
 # and not presented as valid Core. Original Python cache key equality oracle.
 b.op('int.add.wrap',[x,y],'u64',function='f1',value=1)
 b.op('int.add.wrap',[x,y],'u64',value=True,function='f1')
 b.op('int.add.wrap',[x,y],'u64',value=2,function='f1')
 b.op('int.add.wrap',[x,y],'u64',value=2,function='f2')
 b.op('int.add.wrap',[x,y],'u32');b.op('int.add.wrap',[x,y],'u32')
 first=b.block;ret=b.op('int.add.wrap',[x,y],'u64');b.block,_=b.fresh(b.env)
 # Same raw operand identities deliberately relay two block scopes in this key-only test.
 cross=b.op('int.add.wrap',[x,y],'u64');assert cross!=ret
 b.block=first;assert b.op('int.add.wrap',[x,y],'u64')==ret
