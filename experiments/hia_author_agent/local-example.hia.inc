hia-asm.v2 hepta.hia.program.v9 adjust
# Keep this comment and the source spelling.
fn mix(x:u32,y:u32) -> (u32) effects() entry(start)
block start(*)
  one:u32 = const 1     # 初始值
  total:u32  =  int.add.wrap( x , one )  # x, one
  result:u32 = call carry(total,y)  # carry
  ret(result)
end

fn carry(x:u32,y:u32) -> (u32) effects() entry(start)
block start(*)
  result:u32 = int.add.wrap(x,y)
  ret(result)
end
