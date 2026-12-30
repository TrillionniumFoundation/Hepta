hia-asm.v2 hepta.hia.program.v8 portable_shift
exports(shift_once_u32)
fn shift_once_u32(x:u32) -> (u32) effects() entry(start)
block start(*)
  mask:u32 = const 255
  byte:u32 = bit.and(x,mask)
  delta:u32 = const 51
  wide_result:u32 = int.add.wrap(byte,delta)
  result:u32 = bit.and(wide_result,mask)
  ret(result)
end
