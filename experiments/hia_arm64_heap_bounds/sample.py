# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Trusted synthetic numerical probes only. No Runtime program data."""
HEADER = """hia-asm.v1 hepta.hia.program.v9 arena_probe
exports(probe)
fn probe(first:u64,second:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(first:u64,second:u64)
  x:usize = int.cast(first) {"mode":"wrap"}
  a:buffer,ok:bool = buffer.try_new(x)
  one:u32 = const() {"value":1}
  zero:u32 = const() {"value":0}
  first_ok:u32 = select(ok,one,zero)
  _ = owner.drop(a)
  second_ok:u32 = call(second) {"function":"attempt"}
  result:u32 = int.add.wrap(first_ok,second_ok)
  ret(result)
end
fn attempt(n:u64) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(n:u64)
  y:usize = int.cast(n) {"mode":"wrap"}
  b:buffer,valid:bool = buffer.try_new(y)
  two:u32 = const() {"value":2}
  none:u32 = const() {"value":0}
  second_bit:u32 = select(valid,two,none)
  _ = owner.drop(b)
  ret(second_bit)
end
"""


def source():
    # Trigger the same large-document layout as the four measured modules.
    # These extra local arithmetic functions are never called by the probe.
    code = HEADER
    for i in range(32):
        code += f"fn add_{i}(v0:u64) -> (u64) effects() entry(start)\nblock start(v0:u64)\n"
        for n in range(1,63):
            code += f"  v{n}:u64 = int.add.wrap(v{n-1},v0)\n"
        code += "  ret(v62)\nend\n"
    return code.encode()
