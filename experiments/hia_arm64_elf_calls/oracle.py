# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Fixed offline ARM64 arithmetic and ELF references. No device imports."""
import ast
from struct import pack,pack_into
import subprocess
from types import FunctionType,SimpleNamespace

PINS = {
    "cold/observer":"a978d41742954303d82b327bf9cee8b49a3866b858362ca08e23b5c34c87de43",
    "cold/layout":"595278255d1cb51109bd41145e6e7762c6e085bdd3be14732838ad5c828a943d",
    "cli/cli":"8aa0a881d6e2d5d89d991e84dd8a48891a4843a8a9adfd98c7e0c14a680ed86a",
    "exec/service_cases":"0e9010afc7f5719956eb2f237496bc15e322326fd546a7456aae342a10ee5325",
    "exec/exec_link":"184d64d765f3625dcfaf478d015bd8d6b051a6a013fe04eb51fa4aabfa4336d2",
    "roles/role_link":"066c989b6217c62c55ae67c5015e27a5ef7b8a7f3a2de62b2ea90e0ad42fcf24",
}


def references(t):
    # Reuse only the pure layout and instruction-plan functions from the
    # pinned offline models. Skip all imports, drivers and module initializers.
    def parts(path,functions,**bindings):
        p = t.root/"experiments"/("hia_a64_"+path+".py")
        tree = ast.parse(t.c.pin(p,PINS[path]))
        keep = [node for node in tree.body if
                (isinstance(node,ast.Assign) and ast.unparse(node.targets[0]) != "ENTRY") or
                (isinstance(node,ast.FunctionDef) and node.name in functions)]
        scope = dict(need=t.c.need,pin=t.c.digest,pack=pack,pack_into=pack_into,
                     SimpleNamespace=SimpleNamespace,FunctionType=FunctionType,**bindings)
        exec(compile(ast.Module(keep,type_ignores=[]),str(p),"exec"),scope)
        return SimpleNamespace(**{name:value for name,value in scope.items() if not name.startswith("_")})
    obs = parts("cold/observer",("program",))
    layout = parts("cold/layout",("statement","entry","expected"),observer=obs)
    cli = parts("cli/cli",("program","bind","standalone"),observer=obs,layout=layout,
                CONDITIONS=obs.CONDITIONS,ORIG=obs.ORIG,MAX=obs.MAX)
    common = dict(layout=layout,bind=cli.bind,cli=cli,CONDITIONS=obs.CONDITIONS,STATE=obs.STATE)
    roles = parts("exec/service_cases",()).ROLES
    link = parts("exec/exec_link",("runtime","expected"),ROLES=roles,**common)
    role = parts("roles/role_link",("runtime","expected"),**common)
    return cli.standalone,link.expected,role.expected


def assembly(k,c):
    # Independent spelling of the AAPCS64 body in LLVM assembler notation.
    # Three pointer-length pairs occupy six argument slots. Scalar temporaries
    # use one 16-byte slot each. Register x1 holds the input byte length.
    def imm(n):
        fields = [(n>>(16*j))&65535 for j in range(4)]
        return "\n".join([f"movz x9, #{fields[0]}"] +
                         [f"movk x9, #{x}, lsl #{16*j}" for j,x in enumerate(fields) if x and j])
    return f""".text
stp x29, x30, [sp, #-16]!
mov x29, sp
sub sp, sp, #8, lsl #12
movz x16, #127
str x0, [sp, #1024]
str x1, [sp, #1032]
str x2, [sp, #1040]
str x3, [sp, #1048]
str x4, [sp, #1056]
str x5, [sp, #1064]
ldr x9, [sp, #1032]
str x9, [sp, #1072]
str xzr, [sp, #1080]
ldr x9, [sp, #1072]
str x9, [sp, #1088]
str xzr, [sp, #1096]
{imm(k)}
str x9, [sp, #1104]
str xzr, [sp, #1112]
ldr x9, [sp, #1088]
ldr x10, [sp, #1104]
mul x9, x9, x10
str x9, [sp, #1120]
str xzr, [sp, #1128]
{imm(c)}
str x9, [sp, #1136]
str xzr, [sp, #1144]
ldr x9, [sp, #1120]
ldr x10, [sp, #1136]
adds x9, x9, x10
str x9, [sp, #1152]
str xzr, [sp, #1160]
ldr x9, [sp, #1152]
mov w9, w9
str x9, [sp, #1168]
str xzr, [sp, #1176]
ldr x0, [sp, #1168]
mov sp, x29
ldp x29, x30, [sp], #16
ret
"""


def body(tmp,k,c):
    subprocess.run(["clang-21","-target","aarch64-linux-gnu","-x","assembler","-c","-","-o","model.o"],
                   input=assembly(k,c).encode(),cwd=tmp,check=True,timeout=10)
    subprocess.run(["llvm-objcopy-21","-O","binary","-j",".text","model.o","model.bin"],
                   cwd=tmp,check=True,timeout=10)
    return (tmp/"model.bin").read_bytes()
