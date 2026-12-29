hia-asm.v2 hepta.hia.program.v9 ordered
fn run(a:u8,b:u8,c:u8,d:u8) -> (u8) effects() entry(run)
block run(*)
  first:u8,skipLeft:u8 = call pair(a,b)
  skipRight:u8,last:u8 = call pair(c,d)
  result:u8 = int.add.wrap(first,last)
  ret(result)
end
fn pair(left:u8,right:u8) -> (u8,u8) effects() entry(take)
block take(*)
  ret(left,right)
end
