# Original labels, spacing and comments survive the preview.
hia-asm.v2 hepta.hia.program.v9 offset
exports(adjust)
fn plus(x:u8,y:u8) -> (u8) effects() entry(start)
block start(x:u8,y:u8)
  total:u8 = int.add.wrap(x,y)
  ret(total)
end
fn adjust(value:u8) -> (u8) effects() entry(start)
block start(value:u8)  # 原始参数
  n:u8   = const() {"value":5}   # constant
  sum:u8 = call( value , n ) {"function":"plus"}  # retain this call
  ret(sum)
end
