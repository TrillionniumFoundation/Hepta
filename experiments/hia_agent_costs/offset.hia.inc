# Subtract the exact zero point for each activated batch only once, after choosing a predecessor.
fn offset(s:readbuf,p:usize,key:u64) -> (u64) effects(read,write,trap) entry(start)
block start(*)
  zero:u64 = const 0
  jump next(s,p,key,zero)
block next(src:readbuf,at:usize,mask:u64,total:u64)
  step:usize = const 8
  stride:usize = const 72
  other:usize = int.add.wrap(at,step)
  first:u64 = buffer.load.u64.le(src,at)
  second:u64 = buffer.load.u64.le(src,other)
  count:u64 = int.add.wrap(first,second)
  none:u64 = const 0
  one:u64 = const 1
  flag:u64 = bit.and(mask,one)
  used:u64 = int.mul.wrap(count,flag)
  sum:u64 = int.add.wrap(total,used)
  rest:u64 = int.shr.checked(mask,one)
  again:bool = compare.ne(rest,none)
  pos:usize = int.add.wrap(at,stride)
  branch again next(src,pos,rest,sum) done(sum)
block done(batches:u64)
  shift:u64 = const 2147483648
  result:u64 = int.mul.wrap(batches,shift)
  ret(result)
end
