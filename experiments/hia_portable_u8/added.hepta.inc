hia-asm.v2 hepta.hia.program.v8 portable_add
exports(added_u32)
fn added_u32(p0:u32) -> (u32) effects() entry(entry)
block entry(*)
  mask:u32 = const 255
  byte:u32 = bit.and(p0,mask)
  maximum:u32 = const 255
  wide_added:u32 = int.add.wrap(byte,maximum)
  added:u32 = bit.and(wide_added,mask)
  three:u32 = const 3
  wide_multiplied:u32 = int.mul.wrap(added,three)
  multiplied:u32 = bit.and(wide_multiplied,mask)
  one:u32 = const 1
  wide_subtracted:u32 = int.sub.wrap(multiplied,one)
  subtracted:u32 = bit.and(wide_subtracted,mask)
  ret(added)
end
