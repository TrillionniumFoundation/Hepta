"""Data fixtures for the separate finite native negative and ABI controls.

These exact source programs are independently packet-checked before any later
native plan. No fixture is a native execution or a completed qualification.
"""
TAIL_LIBRARY = b"""hia-asm.v1 hepta.hia.program.v9 tail_library
fn f1(v0:u64,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64,v1:u64)
  v2:u64 = const() {"value":0}
  v3:bool = compare.eq(v0,v2)
  branch v3 b1(v1) b2(v0,v1)
block b1(v4:u64)
  ret(v4)
block b2(v5:u64,v6:u64)
  v7:u64 = const() {"value":1}
  v8:u64 = int.sub.wrap(v5,v7)
  v9:u64 = int.add.wrap(v6,v7)
  v10:u64 = call(v8,v9) {"function":"f1"}
  ret(v10)
end
"""
TAIL_ENTRY = b"""hia-asm.v1 hepta.hia.program.v9 tail_entry
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = const() {"value":0}
  v4:u8 = const() {"value":85}
  _ = buffer.store(v1,v3,v4)
  v5:u64 = const() {"value":10000}
  v6:u64 = const() {"value":0}
  v7:u64 = call(v5,v6) {"function":"f1"}
  v8:u64 = const() {"value":3}
  v9:u64 = call(v8,v6) {"function":"f1"}
  v10:u64 = int.add.wrap(v7,v9)
  v11:u8 = int.cast(v10) {"mode":"wrap"}
  _ = buffer.store(v1,v3,v11)
  v12:u32 = const() {"value":1}
  ret(v12)
end
"""
DIV_REM = b"""hia-asm.v1 hepta.hia.program.v9 div_then_rem
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = const() {"value":0}
  v4:usize = const() {"value":8}
  v5:u64 = buffer.load.u64.le(v0,v3)
  v6:u64 = buffer.load.u64.le(v0,v4)
  v7:u8 = const() {"value":81}
  _ = buffer.store(v1,v3,v7)
  v8:u64 = int.div.checked(v5,v6)
  v9:u64 = int.rem.checked(v5,v6)
  _ = buffer.store.u64.le(v1,v4,v8)
  v10:usize = const() {"value":16}
  _ = buffer.store.u64.le(v1,v10,v9)
  v11:u32 = const() {"value":24}
  ret(v11)
end
"""
REM_DIV = DIV_REM.replace(b'div_then_rem', b'rem_then_div').replace(
    b'v8:u64 = int.div.checked', b'v8:u64 = int.rem.checked').replace(
    b'v9:u64 = int.rem.checked', b'v9:u64 = int.div.checked')

BORROW_LIBRARY = b"""hia-asm.v1 hepta.hia.program.v9 borrow_library
fn f1(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  ret(v2)
end
"""
BORROW_ENTRY = b"""hia-asm.v1 hepta.hia.program.v9 borrow_entry
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = call(v1,v2) {"function":"f1"}
  v4:u32 = int.cast(v3) {"mode":"wrap"}
  ret(v4)
end
"""
BORROW_ALIAS = BORROW_ENTRY.replace(b'call(v1,v2)', b'call(v1,v1)')

