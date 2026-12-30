# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Closed test set only. Link validated register-only Linux arithmetic with a fixed caller."""
import json
from pathlib import Path
from random import Random
from struct import pack
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path(__file__).resolve().parent))
from check import digest,inspect,install,need,plans,run,TARGETS
from values import result


def test(target):
    with TemporaryDirectory() as path:
        tmp = Path(path)
        tool = tmp/"hia-leaf"
        install(target,tool)
        entries,paths = [],[]
        combined = bytearray()
        for i,plan in enumerate(plans()):
            artifact = run("qemu-aarch64",tool,wire=(TARGETS[0]+"\n"+plan).encode())
            name,n,off,body,ops = inspect(artifact,0,plan)
            combined.extend(body)
            entries.append((name,n,ops))
            paths.append(tmp/f"{i}.o")
            paths[-1].write_bytes(artifact)
        need(digest(combined)=="abeaecfb4d8861016bb2c8fd91ce38b6ea70a6d1b990c62b8316696e2c67deaa","LLVM text")
        need([name for name,_,_ in entries]==["pair","a","eight888","b"*63]+
             [f"sample_{i}" for i in range(72)],"fixed public functions")
        r = Random(11)
        edge = (0,1,65535,65536,2147483647,2147483648,4294967295)
        vectors = [(a,b,a,b,b,a) for a in edge for b in edge]
        vectors.extend(tuple(r.getrandbits(32) for _ in range(6)) for _ in range(256))
        expected = b"".join(pack("<I",result(ops,row[:n])) for row in vectors for _,n,ops in entries)
        data = ",\n".join("{"+",".join(map(str,row))+"}" for row in vectors)
        declarations,invocations = [],[]
        for name,n,_ in entries:
            declarations.append(f"extern U {name}("+",".join(["U"]*n)+");")
            args = ",".join(f"arg[i][{j}]" for j in range(n))
            invocations.append(f"    out[k++] = {name}({args});")
        src = tmp/"calls.c"
        src.write_text("typedef unsigned U;\n"+"\n".join(declarations)+f"""
static const U arg[][6] = {{ {data} }};
U out[{len(expected)//4}];
void calls(void) {{
  U k = 0;
  for (U i = 0; i < {len(vectors)}; i++) {{
{chr(10).join(invocations)}
  }}
}}
""")
        start = tmp/"caller.S"
        start.write_text(f"""
.text
.globl _start
_start:
  bl calls
  adrp x1, out
  add x1, x1, :lo12:out
  mov w2, #{len(expected)&65535}
  movk w2, #{len(expected)>>16}, lsl #16
1:
  mov w0, #1
  mov w8, #64
  svc #0
  cmp x0, #0
  b.le 2f
  add x1, x1, x0
  subs x2, x2, x0
  b.ne 1b
  mov w0, #0
  b 3f
2:
  mov w0, #1
3:
  mov w8, #93
  svc #0
""")
        exe = tmp/"calls"
        run("clang-21","--target=aarch64-linux-gnu","-O2","-nostdlib","-ffreestanding",
            "-fno-stack-protector","-fuse-ld=lld-21","-static",src,start,*paths,"-o",exe)
        actual = run("qemu-aarch64",exe)
        need(actual==expected,"concrete arithmetic")
        return dict(target=TARGETS[0],functions=len(entries),inputs=len(vectors),calls=len(actual)//4,
                    results_sha256=digest(actual),emulated=True,physical_device=False)


if __name__=="__main__":
    print(json.dumps(test(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
