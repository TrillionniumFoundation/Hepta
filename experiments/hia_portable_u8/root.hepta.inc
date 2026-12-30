hia-asm.v2 hepta.hia.program.v8 portable_root
exports(root_action_u32)
fn root_action_u32(draw:u32,threshold:u32) -> (u32) effects() entry(entry)
block entry(*)
  below:bool = compare.lt(draw,threshold)
  wait:u32 = const 1
  submit:u32 = const 4
  action:u32 = select(below,wait,submit)
  ret(action)
end
