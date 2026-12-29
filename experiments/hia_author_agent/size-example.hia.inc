hia-asm.v2 hepta.hia.program.v9 choose_size
exports(score)
fn score(x:u32,y:u32) -> (u32) effects() entry(start)
block start(*)
  sum:u32 = int.add.wrap(x,y)
  twice:u32 = int.add.wrap(sum,y)
  masked:u32 = bit.and(twice,x)
  result:u32 = int.mul.wrap(y,masked)  # review this exchange
  ret(result)
end
