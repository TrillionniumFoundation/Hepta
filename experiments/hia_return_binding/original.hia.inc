hia-asm.v1 hepta.hia.program.v8 linear_pair
exports(pair)
fn pair(v1:u32,v2:u32) -> (u32) effects() entry(start)
block start(v1:u32,v2:u32)
  v3:u32 = const() {"value":3}
  v4:u32 = const() {"value":5}
  v5:u32 = int.mul.wrap(v1,v3)
  v6:u32 = int.add.wrap(v5,v4)
  v7:u32 = int.mul.wrap(v2,v3)
  v8:u32 = int.add.wrap(v7,v4)
  v9:u32 = int.add.wrap(v6,v8)
  ret(v9)
end
