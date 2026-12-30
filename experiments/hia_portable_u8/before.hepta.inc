hia-asm.v2 hepta.hia.program.v8 portable_shift
exports(shift_twice_u32)
fn shift_twice_u32(x:u32) -> (u32) effects() entry(start)
block start(*)
  mask:u32 = const 255
  byte:u32 = bit.and(x,mask)
  first:u32 = const 14
  wide_step:u32 = int.add.wrap(byte,first)
  step:u32 = bit.and(wide_step,mask)
  second:u32 = const 37
  wide_result:u32 = int.add.wrap(step,second)
  result:u32 = bit.and(wide_result,mask)
  ret(result)
end
