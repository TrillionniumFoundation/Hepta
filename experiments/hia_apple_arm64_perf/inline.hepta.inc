hia-asm.v2 hepta.hia.program.v9 flat
exports(step,hot)
fn step(a:u32,b:u32) -> (u32) effects() entry(start)
block start(*)
  p:u32 = int.add.wrap(a,b)
  q:u32 = int.sub.wrap(a,b)
  t:u32 = bit.xor(p,q)
  three:u32 = const 3
  z:u32 = int.mul.wrap(t,three)
  y:u32 = int.add.wrap(z,a)
  r:u32 = bit.xor(y,b)
  ret(r)
end
fn hot(seed:u32,n:u32) -> (u32) effects() entry(start)
block start(*)
  zero:u32 = const 0
  jump loop(seed,zero,n)
block loop(x:u32,i:u32,bound:u32)
  more:bool = compare.lt(i,bound)
  branch more body(x,i,bound) done(x)
block body(a:u32,b:u32,limit:u32)
  p:u32 = int.add.wrap(a,b)
  q:u32 = int.sub.wrap(a,b)
  t:u32 = bit.xor(p,q)
  three:u32 = const 3
  z:u32 = int.mul.wrap(t,three)
  y:u32 = int.add.wrap(z,a)
  r:u32 = bit.xor(y,b)
  one:u32 = const 1
  next:u32 = int.add.wrap(b,one)
  jump loop(r,next,limit)
block done(value:u32)
  ret(value)
end
