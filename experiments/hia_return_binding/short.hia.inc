hia-asm.v1 hepta.hia.program.v8 linear_pair
exports(pair)
fn pair(v1:u32,v2:u32) -> (u32) effects() entry(start)
block start(v1:u32,v2:u32)
  v3:u32 = const() {"value":3}
  v4:u32 = const() {"value":10}
  v5:u32 = int.add.wrap(v1,v2)
  v6:u32 = int.mul.wrap(v5,v3)
  v7:u32 = int.add.wrap(v6,v4)
  ret(v7)
end
