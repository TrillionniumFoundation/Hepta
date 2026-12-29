hia-asm.v2 hepta.hia.program.v9 loop_example
exports(count)
fn count(limit:u32) -> (u32) effects() entry(start)
block start(*)
  initial:u32 = const 0
  jump test(initial,limit)
block test(index:u32,bound:u32)
  keep:bool = compare.lt(index,bound)
  branch keep body(index,bound) stop(index)
block body(value:u32,last:u32)
  one:u32 = const 1
  next:u32 = int.add.wrap(value,one)  # loop increment
  jump test(next,last)
block stop(answer:u32)
  ret(answer)
end
