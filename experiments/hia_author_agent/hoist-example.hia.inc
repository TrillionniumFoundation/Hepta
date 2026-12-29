hia-asm.v2 hepta.hia.program.v9 schedule
exports(mix)
fn mix(x:u32,y:u32) -> (u32) effects() entry(start)
block start(*)
  # First compute the sum.
  sum:u32 = int.add.wrap(x,y)  # x + y
  doubled:u32 = int.add.wrap(sum,sum)
  # Independent of sum and doubled.
  # Keep this pair of lines together.
  independent:u32 = bit.xor(x,y)  # x XOR y
  result:u32 = int.sub.wrap(doubled,independent)
  ret(result)
end
