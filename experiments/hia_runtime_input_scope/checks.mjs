// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
import {uses} from "./uses.mjs"

export function checks() {
  const head = "hia-asm.v1 hepta.hia.program.v8 test\n"+
    "fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)\n"+
    "block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)\n"+
    '  v3:usize = const() {"value":0}\n'
  const tail = '  v5:u32 = const() {"value":0}\n  ret(v5)\nend\n'
  const forward = '  v4:u32 = call(v0,v3) {"function":"f1"}\n'
  const helper = "fn f1(v0:readbuf,v1:usize) -> (u32) effects(read,write,trap) entry(b9)\n"+
    "block b9(v0:readbuf,v1:usize)\n  jump b4(v0,v1)\n"+
    "block b4(v2:readbuf,v3:usize)\n  v4:u8 = buffer.load(v2,v3)\n"+tail
  const tests=[
    [head+tail+helper,"none"],
    [head+"  v4:usize = buffer.len(v0)\n"+tail,"length"],
    [head+"  v4:u8 = buffer.load(v0,v3)\n"+tail,"bytes"],
    [head+"  v4:u8 = buffer.load(v2,v3)\n"+tail,"none"],
    [head+forward+tail+helper,"bytes"],
    [head+"  _ = buffer.copy_range(v1,v0,v3,v3,v3)\n"+tail,"bytes"],
    [head+forward+tail,null],
    [head+"  v4:u8 = unmodeled(v0,v3)\n"+tail,null]
  ]
  for (const [text,expected] of tests) {
    let result
    try { result=uses(text).usage }
    catch (e) { if (expected!==null) throw e; result=null }
    if (result!==expected) throw new Error("structural test")
  }
  return tests.length
}
