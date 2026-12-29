hia-asm.v2 hepta.hia.program.v8 arithmetic
exports(join)
fn join(a:u8,b:u8) -> (u8) effects() entry(begin)
block begin(*)
  plus:u8 = int.add.wrap(a,b)
  mix:u8 = bit.xor(a,b)
  discard:u8 = int.mul.wrap(plus,plus)
  picked:u8 = bit.and(mix,b)
  left:u8 = int.sub.wrap(plus,picked)
  answer:u8 = bit.or(left,a)
  unused:u8 = int.add.wrap(discard,discard)
  ret(answer)
end
