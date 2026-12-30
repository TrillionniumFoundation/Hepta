# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Only the two reviewed arithmetic modules below can reach a native call."""
from collections import defaultdict
from hashlib import sha256
import json

import model
import sdk
from model import check

MATH = b"""hia-asm.v1 hepta.hia.program.v9 proof
exports(add_low,invert,last)
fn add_low(a:u8,b:u8) -> (u8) effects() entry(begin)
block result(z:u8)
  ret(z)
block begin(a:u8,b:u8)
  sum:u8 = call(a,b) {"function":"plus"}
  jump result(sum)
end
fn plus(a:u8,b:u8) -> (u8) effects() entry(start)
block start(a:u8,b:u8)
  s:u8 = int.add.wrap(a,b)
  ret(s)
end
fn invert(v:bool) -> (bool) effects() entry(start)
block start(v:bool)
  answer:bool = bool.not(v)
  ret(answer)
end
fn last(a:u64,b:u8,c:u32,d:i32,e:bool,f:u64,g:u64,h:u8) -> (u8) effects() entry(start)
block start(a:u64,b:u8,c:u32,d:i32,e:bool,f:u64,g:u64,h:u8)
  answer:u8 = select(e,b,h)
  ret(answer)
end
"""
BORROW = b"""hia-asm.v1 hepta.hia.program.v9 borrowed
exports(sample_write)
fn sample_write(src:readbuf,dst:mutbuf,index:usize) -> (u8) effects(read,write,trap) entry(start)
block start(src:readbuf,dst:mutbuf,index:usize)
  x:u8 = buffer.load(src,index)
  _ = buffer.store(dst,index,x)
  ret(x)
end
"""

ABI = {"u8": "uint8_t", "i32": "int32_t", "i64": "int64_t", "u32": "uint32_t", "u64": "uint64_t"}


def integer(n):
    if n == -(1 << 63):
        return "INT64_MIN"
    if n < 0:
        return f"-INT64_C({-n})"
    return f"UINT64_C({n})"


def harness(checked, rows):
    header = ["#include <stdint.h>", "#include <stdio.h>"]
    body = ["int main(void) {"]
    keep = defaultdict(list)
    for name, a, b, expected in rows:
        if expected is not None:
            keep[name].append(tuple(map(integer, (a, b, expected))))
    check(len(keep) == len(checked["functions"]) == 18, "arithmetic signatures")
    for f in checked["functions"]:
        name = f["name"]
        t = ABI[f["params"][0]["type"]]
        ret = ABI[f["returns"][0]]
        binary = len(f["params"]) == 2
        header.append(f"extern {ret} {name}({t}" + (f",{t}" if binary else "") + ");")
        header.append("static const struct { " + t + " a,b; " + ret + " r; } seq_" + name + "[] = {")
        header.extend("{" + ",".join(item) + "}," for item in keep[name])
        header.append("};")
        args = f"seq_{name}[i].a" + (f",seq_{name}[i].b" if binary else "")
        body.extend([f"for (int i = 0; i < {len(keep[name])}; i++)",
                     f"  if ({name}({args}) != seq_{name}[i].r) return 1;"])
    header.extend(["extern uint8_t add_low(uint8_t,uint8_t);",
                   "extern _Bool invert(_Bool);",
                   "extern uint8_t last(uint64_t,uint8_t,uint32_t,int32_t,_Bool,uint64_t,uint64_t,uint8_t);"])
    body.extend(["for (int a = 0; a < 256; a++) {",
                 "  for (int b = 0; b < 256; b++)",
                 "    if (add_low(a,b) != (uint8_t)(a+b)) return 2;",
                 "  for (int v = 0; v <= 1; v++)",
                 "    if (last(UINT64_MAX,a,UINT32_MAX,INT32_MIN,v,1,2,255-a) != (v ? a : 255-a)) return 3;",
                 "}",
                 "if (invert(1) || !invert(0)) return 4;",
                 'puts("arithmetic-ok");', "return 0;", "}"])
    return ("\n".join(header+body)+"\n").encode(), sum(map(len, keep.values()))


def run(mac, a64, arithmetic, g3, out, tools):
    trusted, rows = arithmetic.arithmetic()
    work = out/"proofs"
    work.mkdir()
    docs = {}
    tasks = []
    for name, src in (("arithmetic", trusted), ("math", MATH), ("borrow", BORROW.replace(b"exports(sample_write)\n", b""))):
        core = mac.invoke(g3/"frontend", src)
        doc = json.loads(core)
        docs[name] = doc
        row = model.listing(a64, doc)
        text = model.native_body(mac, [row], work)
        for key, tool in tools.items():
            raw = mac.invoke(tool, core)
            check(raw == model.object_file(text, row[2], key), ("arithmetic bytes", key, name))
            path = work/f"{name}-{key}.o"
            path.write_bytes(raw)
            tasks.append((key, path, text, doc, row))
    audit = sdk.examine(mac, work, tasks)
    check(audit["public_borrowed"] == 0 and audit["borrowed"] == 1 and
          audit["late_entry"] == 1, "witness profile")
    src, n = harness(docs["arithmetic"], rows)
    caller = work/"caller.c"
    caller.write_bytes(src)
    # The text front-end parses this export. The Core owner check rejects it.
    invalid = mac.invoke(g3/"frontend", BORROW)
    for tool in [g3/"emit", *tools.values()]:
        mac.invoke(tool, invalid, status=2)
    # Only the independently matched arithmetic objects enter this executable.
    program = work/"arithmetic-test"
    mac.call(mac.FLAGS+["-fno-lto", caller, work/"arithmetic-macos.o", work/"math-macos.o", "-o", program])
    check(mac.call([program]) == b"arithmetic-ok\n", "math")
    return dict(functions_called=21, arithmetic=n, skipped_exceptional=len(rows)-n,
                u8_pairs=65536, bool_calls=2, eight_register_calls=512,
                macos_calls=n+65536+2+512, public_borrow_rejections=3, borrowed_calls=0,
                checked_per_target=audit, caller_sha256=sha256(src).hexdigest())
