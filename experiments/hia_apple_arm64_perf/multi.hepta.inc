hia-asm.v2 hepta.hia.program.v9 crossed
exports(step,hot)
fn fold(a:u32,b:u32) -> (u32) effects() entry(start)
block start(*)
  p:u32 = int.add.wrap(a,b)
  q:u32 = int.sub.wrap(a,b)
  y:u32 = bit.xor(p,q)
  ret(y)
end
fn scale(x:u32,y:u32) -> (u32) effects() entry(start)
block start(*)
  three:u32 = const 3
  t:u32 = int.mul.wrap(x,three)
  z:u32 = int.add.wrap(t,y)
  ret(z)
end
fn step(a:u32,b:u32) -> (u32) effects() entry(start)
block start(*)
  t:u32 = call(a,b) {"function":"fold"}
  y:u32 = call(t,a) {"function":"scale"}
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
  z:u32 = call(a,b) {"function":"step"}
  one:u32 = const 1
  next:u32 = int.add.wrap(b,one)
  jump loop(z,next,limit)
block done(value:u32)
  ret(value)
end
