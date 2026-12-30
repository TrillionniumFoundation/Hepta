hia-asm.v2 hepta.hia.program.v9 add_pair
exports(add_pair)
fn add_pair(v0:u32,v1:u32) -> (u32) effects() entry(b0)
block b0(*)
  v2:u32 = int.add.wrap(v0,v1)
  ret(v2)
end
