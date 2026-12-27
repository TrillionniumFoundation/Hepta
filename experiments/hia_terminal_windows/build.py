"""Offline emitter for four frozen WSP plans. No loader or arbitrary code input."""
import argparse
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
PLANS = HERE.parent / "hia_context_evidence" / "terminal-plan"
NAME = "wsp_terminal_majority"
CORE = "ccad7143de5da67d7049c47f6d753bcb2f390a891ff034823ca746b323824fc0"
SOURCE = "b85f49c2a1ee1c6c4d97494e0532eaf99004019af8becd08f32e71227789bba4"
PLAN = {
    "x86": "e9b4158a3159205a7a3c253ea72ba791a3e015b5c03ccb847b3cc1b7039f46c0",
    "small": "5da0b2e7bff7f2bf73426cd77a8e46c479988dd188573dd4463dda253f5fc8db",
    "arm": "5f0d74ad2df5f4de8130dbf796e17eba2b300e6d11093c604baf93c6a3bc7187",
    "csinc": "3f71b4e3322a5af4432c44bc75bb8a7216b80bd2529b1b2cb78262d9bfdc52f8",
}
# Raw Git blob identities in Hepta 0785eef. Remaining imports rely on a trusted checkout.
BLOBS = {
    "hia_machine_x64": "18c19c5424406c246ce7ca979a83d91581b839e1",
    "hia_windows_x64_scalar": "497b84801a391bba4622e8f2b31a8b67fcf82826",
    "hia_agent_assembly": "e197a77670b72a37b5e2ec34b8f8b7f76f8c06fa",
    "hia_machine_aarch64_direct": "c3f8df2e0f7df6db230168b8d39f316290951e29",
    "hia_program_runtime": "fc63fc236a4cbf56e4445c6b7e14ffc5e08feae4",
    "hia_program": "1b6d74cd96378ee5a5c229cf9aef22a9df2113f8",
}
WIN = {"rax":"rax", "rdi":"rcx", "rsi":"rdx", "rcx":"r9", "rdx":"r8"}
X64, ARM64 = 0x8664, 0xaa64


def digest(raw):
    return sha256(raw).hexdigest()


def checked(name, tag):
    raw = (PLANS / name).read_bytes()
    assert digest(raw) == tag, name
    return raw


def source(root):
    for name, tag in BLOBS.items():
        data = (root / "hepta" / (name + ".py")).read_bytes()
        assert sha1(b"blob %d\0" % len(data) + data).hexdigest() == tag, name
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program, canonicalize_assembly
    raw = checked("terminal.hepta", SOURCE)
    program = assemble_program(raw)
    again = assemble_program(canonicalize_assembly(raw)["source"])
    assert program.sha256 == again.sha256 == CORE and program.canonical_bytes == again.canonical_bytes
    fn, = program.as_dict()["functions"]
    assert fn["name"] == NAME and [p["type"] for p in fn["params"]] == ["u64"] * 2
    constants = {op["out"][0]["name"]: op["attrs"]["value"]
                 for op in fn["blocks"][0]["ops"] if op["op"] == "const"}
    return program, constants


def parse(key, constants):
    lines = checked(key+".plan", PLAN[key]).decode("ascii").splitlines()
    assert lines[2:4] == ["core "+CORE, "entry "+NAME]
    amd = key in ("x86", "small")
    assert lines[4:6] == (["bind parent_action rdi", "bind probability_bits rsi"] if amd
                          else ["bind parent_action x0", "bind probability_bits x1"])
    ops = []
    for line in lines[7 if amd else 6:]:
        args = line.partition(" => ")[0].split()
        ops.append(tuple(constants[x[1:]] if x.startswith("@") else int(x) if x.isdigit()
                         else WIN.get(x,x) if amd else x for x in args))
    assert ops[-1] == ("ret",)
    return X64 if amd else ARM64, ops


def emit(machine, ops):
    from hepta.hia_machine_x64 import Code
    from hepta.hia_machine_aarch64_direct import A64Code
    c = Code() if machine == X64 else A64Code()
    for op, *args in ops:
        if op == "ret":
            c.ret()
        elif op == "cmp":
            c.cmp(*args)
        elif machine == X64:
            d, s = args
            if op in ("mov32", "mov64"):
                c.move_immediate = "movabs" if op == "mov64" else "mov32_if_exact"
                c.mov_imm(d, s)
            elif op == "cmp.i8":
                c.alu_immediate = "imm8_if_exact"
                c.alu_imm("cmp", d, s)
            else:
                assert op in ("cmov.e","cmov.a","cmov.b")
                c.cmov(op[5:], d, s)
        elif op == "movz":
            d, value, shift = args
            assert shift in (0,48) and not value & ~(65535 << shift)
            c._word(0xd2800000 | (shift//16 << 21) | ((value >> shift) << 5) | c._reg(d))
        elif op == "cmp.i":
            reg, imm = args
            assert 0 <= imm < 4096
            c._word(0xf100001f | (imm << 10) | (c._reg(reg) << 5))
            c.flags = "subtract"
        else:
            d, left, right = args
            cond = c._condition({"csel.eq":"e", "csel.lo":"b", "csel.hi":"a", "csinc.ls":"be"}[op])
            n = 31 if left == "xzr" else c._reg(left)
            base = 0x9a800400 if op.startswith("csinc") else 0x9a800000
            c._word(base | (c._reg(right) << 16) | (cond << 12) | (n << 5) | c._reg(d))
    code, reloc = c.finalize()
    assert not reloc
    return code


def coff(machine, text):
    if machine == X64:
        from hepta.hia_windows_x64_scalar import _coff
        return _coff(text, NAME)
    assert machine == ARM64 and len(text)%4 == 0
    label = NAME.encode()+b"\0"
    return (struct.pack("<HHIIIHH", ARM64,1,0,60+len(text),1,0,0)
            + struct.pack("<8sIIIIIIHHI", b".text",0,0,len(text),60,0,0,0,0,0x60500020)
            + text + struct.pack("<IIIhHBBI", 0,4,0,1,32,2,0,4+len(label)) + label)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hepta", type=Path)
    parser.add_argument("--out", type=Path, help="write a new directory only after verification")
    parser.add_argument("--workload", type=Path, help="pinned Runtime WORKLOAD.json")
    parser.add_argument("--lld-link", type=Path, help="optional trusted lld-link or rust-lld")
    args = parser.parse_args()
    sys.path.insert(0, str(HERE))
    import review
    sys.pycache_prefix = os.devnull
    os.environ.clear()
    os.environ.update(PATH="/usr/bin:/bin", LC_ALL="C", HOME="/dev/null")
    program, constants = source(args.hepta.resolve(strict=True))
    tables, samples = review.vectors(args.workload)
    from hepta.hia_program import execute_program
    for x,y,want in samples:
        out = execute_program(program, NAME, [x,y], max_steps=200, max_heap_bytes=0)
        assert out["status"] == "returned" and out["result"] == want
    result = dict(core=CORE, source=SOURCE, remap=WIN, official_vm=len(samples),
                  target_execution=False, windows_loader=False, plans={})
    files = {}
    reference = json.loads((HERE/"reference.json").read_text())
    for key in PLAN:
        machine, ops = parse(key, constants)
        body = emit(machine, ops)
        obj = coff(machine, body)
        assert body.hex() == reference[key] and obj == coff(machine, emit(machine,ops))
        record = review.inspect(key, machine, obj, NAME, body, ops, tables)
        files[key+".obj"] = obj
        if args.lld_link:
            from link import linked
            record["link"], dll = linked(args.lld_link, machine, obj, NAME, body)
            files[key+".dll"] = dll
        result["plans"][key] = dict(record, plan_sha256=PLAN[key], target=hex(machine),
                                     code_bytes=len(body), text_sha256=digest(body),
                                     coff_bytes=len(obj), coff_sha256=digest(obj))
    if args.out:
        args.out.mkdir()
        for name, raw in files.items():
            with (args.out/name).open("xb") as f:
                f.write(raw)
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    if not (__debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.no_site):
        raise SystemExit("use python3 -I -B -S build.py HEPTA")
    main()
