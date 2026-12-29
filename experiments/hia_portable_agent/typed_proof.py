"""Check supplied unsigned fold products. No code generation or execution authority.

Only the exact typed u32/u64 ABI and plan family is admitted. The byte locks
anchor the producer observations. Independent readers establish where code is
located and the solver checks instruction semantics against the actual Core.
"""
from __future__ import annotations

from hashlib import sha256
from itertools import product
import json
from struct import error as StructError, iter_unpack, pack, unpack_from

import z3 as z

from hepta.hia_program import VerifiedProgram, verify_program
from hepta.hia_machine_elf import _reference_write_elf_object
from hepta.hia_safe_core_leaf_elf import bind_scalar_leaf_artifact
from hepta.hia_arm64_object_format import bind_arm64_scalar_object

INDEX_SHA256 = "2f97712215efd0eb04cff412e900541aea829b4f6d9793dc19b7bd10901629bc"
PROFILE = "hepta.hia.portable.typed-supplied-products.v1"
APPLE = {"macos": 1, "ios": 2, "simulator": 7}
WINDOWS = {"winX64": 0x8664, "winArm": 0xaa64}
KEYS = frozenset(("x86", "xlink", "arm", "jni", *APPLE, *WINDOWS,
                  *(k + "Lib" for k in (*APPLE, *WINDOWS))))
PLANS = tuple(sorted("a" + "".join(s+c for s, c in zip(signs, "bcdef"))
                     for i in range(1, 6) for signs in product("+-", repeat=i)))


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(blob):
    return sha256(blob).hexdigest()


def profile(core, width, plan):
    """Recheck shape, types and exact left fold. Names need not be a..f."""
    need(type(core) is VerifiedProgram and core.structured_bytes is None and
         type(core.canonical_bytes) is bytes, "immutable primitive Core required")
    checked = verify_program(core)
    need(checked.canonical_bytes == core.canonical_bytes and
         checked.sha256 == digest(core.canonical_bytes), "Core identity")
    doc = checked.as_dict()
    need(doc["schema"] == "hepta.hia.program.v8" and doc.get("exports") == ["combine"]
         and len(doc["functions"]) == 1, "one explicit v8 combine")
    fn, = doc["functions"]
    need(type(width) is int and width in (32, 64) and type(plan) is str and plan in PLANS,
         "supported width and plan required")
    typ = "u" + str(width)
    params = fn["params"]
    count = (len(plan)+1)//2
    need(fn["name"] == "combine" and fn["effects"] == [] and fn["returns"] == [typ]
         and len(fn["blocks"]) == 1 and len(params) == count
         and all(p["type"] == typ for p in params), "typed ABI mismatch")
    block, = fn["blocks"]
    need(block["params"] == params and block["id"] == fn["entry"] and
         len(block["ops"]) == count-1, "straight-line entry")
    last = params[0]["name"]
    for i, op in enumerate(block["ops"], 1):
        kind = "int.add.wrap" if plan[2*i-1] == "+" else "int.sub.wrap"
        need(op["op"] == kind and op["attrs"] == {} and
             op["args"] == [last, params[i]["name"]] and
             len(op["out"]) == 1 and op["out"][0]["type"] == typ,
             "ordered fold does not match Core")
        last = op["out"][0]["name"]
    need(block["term"]["op"] == "ret" and block["term"]["values"] == [last],
         "fold must return the last result")
    return fn


def locked(index, plan, width):
    need(type(index) is bytes and len(index) <= 1 << 20 and
         digest(index) == INDEX_SHA256, "incorrect typed product index")
    rows = json.loads(index)
    need(len(rows) == 124, "index coverage")
    slot = 2 * PLANS.index(plan) + int(width == 64)
    p, w, expected = rows[slot]
    need((p, w) == (plan, width) and set(expected) == KEYS, "index plan or width")
    return expected


def x_object(text):
    return _reference_write_elf_object(text, [{"name":"combine", "offset":0,
                                              "size":len(text), "global":True}], [])


def x_text(blob, shared, expected):
    # Inspect the exact supplied bytes. A standalone DSO also needs the
    # corresponding ET_REL identity and the existing zero-import loader binder.
    at, section = (4096, 5) if shared else (64, 1)
    table, = unpack_from("<Q", blob, 40)
    n, = unpack_from("<Q", blob, table+64*section+32)
    need(5 <= n <= 19 and at+n <= len(blob), "x86 function size")
    text = blob[at:at+n]
    witness = x_object(text)
    if shared:
        result = bind_scalar_leaf_artifact(witness, blob, "combine")
        need(result["text"] == text and result["text_vaddr"] == 4096 and
             result["entry"] == 0 and result["calls"] == {}, "linked x86 function")
        need([len(witness), digest(witness)] == expected["x86"], "linked object's identity")
    else:
        need(witness == blob, "x86 object layout")
    return text


def _member_header(name, mode, size):
    return f"{name:<16}0           0     0     {mode:<8}{size:<10}".encode("ascii") + bytes((96,10))


def apple_text(blob, target, archive):
    if archive:
        obj = blob[184:-6]
        toc = b"__.SYMDEF" + bytes(3) + pack("<IIII", 8, 0, 112, 9) + b"_combine" + bytes(8)
        prefix = b"!<arch>\n" + _member_header("#1/12", 0, 44) + toc
        prefix += _member_header("#1/12", 100644, len(obj)+18) + b"combine.o" + bytes(3)
        need(blob == prefix + obj + b"\n"*6, "Darwin ranlib or member")
    else:
        obj = blob
    need(354 <= len(obj) <= 370 and unpack_from("<I", obj, 192) == (target,) and
         unpack_from("<I", obj, 196) == ((13 if target == 1 else 16) << 16,),
         "wrong Apple device, simulator or minimum OS")
    # The original repository reader only admits macOS. Validate the exact
    # platform record above and all remaining fields below without retargeting.
    n, = unpack_from("<Q", obj, 144)
    need(n in (8,12,16,20,24), "Mach-O function extent")
    sym = (320+n+7)&~7
    head = pack("<8I", 0xfeedfacf,0x0100000c,0,1,4,280,0,0)
    head += pack("<II16sQQQQiiII", 25,152,b"",0,n,320,n,7,7,1,0)
    head += pack("<16s16sQQIIIIIIII", b"__text",b"__TEXT",0,n,320,4,sym,0,0x80000400,0,0,0)
    head += pack("<6I", 50,24,target,(13 if target==1 else 16)<<16,0,0)
    head += pack("<6I", 2,24,sym,1,sym+16,10)
    head += pack("<20I", 11,80,0,0,0,1,1,0,*([0]*12))
    code = obj[320:320+n]
    tail = pack("<IBBHQ", 1,15,1,0,0) + b"\0_combine\0"
    need(obj == (head.ljust(320, b"\0")+code).ljust(sym,b"\0")+tail,
         "one complete _combine Mach-O symbol, no relocations")
    return obj, code


def windows_text(blob, machine, archive):
    if archive:
        size, = unpack_from("<I", blob, 226+36)
        obj = blob[226:226+82+size]
        prefix = b"!<arch>\n" + _member_header("/", 0, 16)
        prefix += pack(">II8s", 1,166,b"combine")
        prefix += _member_header("/", 0, 22) + pack("<IIIH8s", 1,166,1,1,b"combine")
        prefix += _member_header("combine.obj/", 644, len(obj))
        need(blob == prefix + obj + b"\n"*(len(obj)&1), "Windows indexed library or member")
    else:
        obj = blob
    n = len(obj)-82
    need(5 <= n <= 24, "COFF function size")
    head = pack("<HHIIIHH", machine,1,0,60+n,1,0,0)
    head += pack("<8sIIIIIIHHI", b".text",0,0,n,60,0,0,0,0,0x60500020)
    tail = pack("<8sIhHBBI", b"combine",0,1,0x20,2,0,4)
    code = obj[60:60+n]
    need(obj == head + code + tail, "one complete COFF symbol, no relocations")
    return obj, code


# Adapted from experiments/hia_a64_jni/read_jni.py for the 8–24 byte typed leaf.
NAMES = b"\0.dynsym\0.gnu.hash\0.hash\0.dynstr\0.text\0.dynamic\0.relro_padding\0.shstrtab\0"
STRINGS = b"\0Java_org_hepta_hia_HiaCombine_combine\0libhiacombine.so\0"


def jni_text(image):
    need(1480<=len(image)<=1496,"shared image size")
    f = lambda fmt,at:unpack_from("<"+fmt,image,at)
    table = len(image)-9*64
    need(f("16sHHIQQQIHHHHHH",0)==(b"\x7fELF\2\1\1"+bytes(9),3,183,1,0,64,table,0,64,56,7,64,9,8),
         "ELF64 little endian AArch64 ET_DYN")
    sections = [f("IIQQQQIIQQ",table+64*i) for i in range(9)]
    total,dyn = sections[5][5],sections[6][4]
    need(40<=total<=56 and total%4==0 and dyn==(624+total+7)&-8 and table==dyn+240,"layout bounds")
    need(sections==[
        (0,)*10,(1,11,2,456,456,48,4,1,8,24),(9,0x6ffffff6,2,504,504,32,1,0,8,0),
        (19,5,2,536,536,24,1,0,4,4),(25,3,2,560,560,56,0,0,1,0),
        (33,1,6,17008,624,total,0,0,16,0),(39,6,3,32768+dyn,dyn,160,4,0,8,16),
        (48,8,3,32928+dyn,dyn+160,16224-dyn,0,0,1,0),(63,3,0,0,dyn+160,73,0,0,1,0)],
         "exact nine sections")
    writable = 32768+dyn
    programs = [f("IIQQQQQQ",64+56*i) for i in range(7)]
    need(programs==[
        (6,4,64,64,64,392,392,8),(1,4,0,0,0,616,616,16384),
        (1,5,624,17008,17008,total,total,16384),
        (1,6,dyn,writable,writable,160,16384-dyn,16384),
        (2,6,dyn,writable,writable,160,160,8),
        (0x6474e552,4,dyn,writable,writable,160,16384-dyn,1),
        (0x6474e551,6,0,0,0,0,0,0)],"separate R, RX, RW loads, RELRO and NX stack")
    for page in (4096,16384):
        occupied = set()
        for _,_,off,va,_,_,size,_ in programs[1:4]:
            mapping = set(range(va//page,(va+size+page-1)//page))
            need(va%page==off%page and mapping.isdisjoint(occupied),"page alignment and separation")
            occupied.update(mapping)
    need(image[456:480]==bytes(24) and f("IBBHQQ",480)==(1,18,0,5,17008,28),"single dynamic export")
    need(f("IIIIQII",504)==(1,1,1,26,0x402000000000000,1,0xc6f848fb)
         and f("6I",536)==(2,2,0,1,0,0),"GNU and SysV tables for fixed symbol")
    need(image[560:616]==STRINGS and image[dyn+160:table]==NAMES.ljust(80,b"\0"),"string tables")
    need(not any(image[616:624]+image[652:656]+image[624+total:dyn]),"padding")
    need(list(iter_unpack("<QQ",image[dyn:dyn+160]))==[(14,39),(30,8),(0x6ffffffb,1),(6,456),
         (11,24),(5,560),(10,56),(0x6ffffef5,504),(4,536),(0,0)],"SONAME and NOW, no external dependencies")
    return image[624:652],image[656:624+total]


def norm(value, width):
    return z.ZeroExt(64-width, z.Extract(width-1, 0, value)) if width < 64 else value


def core_result(fn, width, args):
    """Evaluate the actual checked SSA, without consulting a packet or a plan."""
    block, = fn["blocks"]
    need(len(args) == len(fn["params"]), "Core argument extent")
    values = {p["name"]: z.Extract(width-1, 0, args[i]) for i, p in enumerate(fn["params"])}
    for op in block["ops"]:
        x, y = (values[a] for a in op["args"])
        values[op["out"][0]["name"]] = x+y if op["op"] == "int.add.wrap" else x-y
    value = values[block["term"]["values"][0]]
    return z.ZeroExt(32, value) if width == 32 else value


def arm_result(text, width, args):
    """Recognize only ADD/SUB X0,X0,Xi or W0,W0,Wi and RET X30."""
    n = len(args)
    need(len(text) == 4*n and text[-4:] == pack("<I", 0xd65f03c0), "ARM64 extent or RET")
    accumulator = args[0]
    for i, (word,) in enumerate(iter_unpack("<I", text[:-4]), 1):
        src = (word >> 16) & 31
        bits = 64 if word >> 31 else 32
        need((word & 0x3fe0ffff) == 0x0b000000 and bits == width and src == i,
             "ARM64 operand, register or width")
        rhs = args[src]
        result = accumulator-rhs if word & 0x40000000 else accumulator+rhs
        accumulator = norm(result, bits)
    return accumulator


def jni_registers(wrapper, width, regs):
    """X0/X1 hold environment/class pointers, never consumed by these integer moves."""
    need(type(wrapper) is bytes and len(wrapper) == 28 and len(regs) == 8,
         "JNI requires six fixed moves and X0 through X7")
    words = unpack_from("<7I", wrapper)
    state = list(regs)
    for i, word in enumerate(words[:6]):
        bits = 64 if word >> 31 else 32
        src = (word >> 16) & 31
        need((word & 0x7fe0ffff) == (0x2a0003e0 | i) and bits == width and src == i+2,
             "JNI argument move")
        state[i] = norm(state[src], bits)
    branch = words[6]
    need(branch >> 26 == 5 and 648 + 4*(branch & 0x03ffffff) == 656,
         "JNI tail transfer must reach the function and preserve X30")
    return state


def x_result(text, width, args, windows):
    """Consume every MOV, ADD/SUB and terminal RET. Return explicit stack reads."""
    order = (1,2,8,9) if windows else (7,6,2,1,8,9)
    at, stack = 0, []
    for i in range(len(args)):
        need(at+2 < len(text), "short x64 body")
        rex = 0
        if text[at] & 0xf0 == 0x40:
            rex = text[at]
            need(rex in (0x44,0x48,0x4c), "x64 REX bits")
            at += 1
        bits = 64 if rex & 8 else 32
        need(bits == width, "x64 operand width")
        opcode, modrm = text[at:at+2]
        at += 2
        if i < len(order):
            src = ((modrm >> 3) & 7) + (8 if rex & 4 else 0)
            need(modrm & 0xc7 == 0xc0 and src == order[i] and
                 (opcode == 0x89 if i == 0 else opcode in (0x01,0x29)),
                 "MOV/ADD/SUB register order or destination")
            rhs = args[order.index(src)]
        else:
            need(windows and not (rex & 4) and opcode in (3,43) and modrm == 0x44 and
                 at+2 < len(text) and text[at] == 0x24, "stack operand")
            distance = text[at+1]
            at += 2
            need(distance == 8*(i+1) and distance in (40,48), "argument stack slot")
            stack.append((distance, bits//8))
            # Each incoming stack word is arbitrary. The decoder fixes the
            # address displacement, memory width and little-endian low bits.
            rhs = norm(args[distance//8-1], bits)
        if i == 0:
            accumulator = norm(rhs, bits)
        else:
            value = accumulator-rhs if opcode in (0x29,0x2b) else accumulator+rhs
            accumulator = norm(value, bits)
    need(text[at:] == b"\xc3", "terminal x64 RET")
    return accumulator, stack


def obligation(name, bad, regs):
    # Hash the exact formula submitted to a fresh solver. The assertion
    # describes a violation, so SAT fails the gate.
    script = ["(set-logic QF_BV)"]
    script.extend(f"(declare-fun {reg.decl().name()} () (_ BitVec 64))" for reg in regs)
    script.extend(["(assert " + bad.sexpr() + ")", "(check-sat)", ""])
    smt = "\n".join(script)
    solver = z.SolverFor("QF_BV")
    solver.set(timeout=5000)
    solver.from_string(smt)
    result = solver.check()
    if result == z.sat:
        model = solver.model()
        witness = [model.eval(reg, model_completion=True).as_long() for reg in regs]
        raise ValueError(f"counterexample {name} {witness}")
    need(result == z.unsat, "unknown proof status: " + name)
    return dict(name=name, result="unsat", smt2_sha256=digest(smt.encode("ascii")))


def prove_body(fn, width, abi, text, wrapper=None):
    n = len(fn["params"])
    need(2 <= n <= 6 and width in (32,64), "typed signature extent")
    # The bridge unconditionally moves X2..X7, even for arities below six.
    # All incoming registers are arbitrary. Only the declared arguments
    # participate in the Core reference and upper-bit substitution.
    regs = tuple(z.BitVec("arg"+str(i),64) for i in range(8 if abi == "jni" else n))
    source = regs[2:2+n] if abi == "jni" else regs
    stack = []
    if abi == "jni":
        actual = arm_result(text, width, jni_registers(wrapper, width, regs)[:n])
    elif abi == "arm64":
        actual = arm_result(text, width, regs)
    else:
        need(abi in ("sysv", "win64"), "known calling convention")
        actual, stack = x_result(text, width, regs, abi == "win64")
    expected = core_result(fn, width, source)
    queries = [obligation("full_return_matches_core", actual != expected, regs)]
    if width == 32:
        dirty = tuple(z.BitVec("upper"+str(i),64) for i in range(n))
        other = z.substitute(actual, *((a, z.Concat(z.Extract(63,32,h), z.Extract(31,0,a)))
                                       for a,h in zip(source,dirty,strict=True)))
        queries.append(obligation("independent_upper_bits", actual != other, regs+dirty))
        queries.append(obligation("zero_extended_return", z.Extract(63,32,actual) != 0, regs))
    if stack:
        sp = z.BitVec("entry_sp", 64)
        last = 8*(n+1)-1
        pre = z.And(sp & 15 == 8, z.ULE(sp, (1<<64)-1-last))
        bad = [z.Or(z.ULT(sp+off,sp+40), z.UGT(sp+off+length-1,sp+last),
                    z.ULT(sp+off+length-1,sp+off)) for off,length in stack]
        queries.append(obligation("stack_reads_inside_argument_slots",
                                  z.And(pre, z.Or(*bad)), (sp,)))
    return dict(text_sha256=digest(text), text_bytes=len(text),
                wrapper_sha256=digest(wrapper) if wrapper is not None else None,
                stack_reads=[list(pair) for pair in stack], queries=queries)


def unpack_product(key, blob, expected):
    """Return the calling convention, the exact leaf text and any JNI wrapper."""
    if key in ("x86", "xlink"):
        return "sysv", x_text(blob, key == "xlink", expected), None
    if key == "arm":
        # This shared object-format reader uses the historical Android label
        # for Linux-style ELF64 ET_REL. No Android execution follows from it.
        bound = bind_arm64_scalar_object(blob, "combine", "aarch64-linux-android")
        return "arm64", bound.text, None
    if key == "jni":
        wrapper, code = jni_text(blob)
        return "jni", code, wrapper
    member = key.removesuffix("Lib")
    archive = member != key
    if member in APPLE:
        obj, code = apple_text(blob, APPLE[member], archive)
    else:
        obj, code = windows_text(blob, WINDOWS[member], archive)
    need([len(obj),digest(obj)] == expected[member], "member identity")
    return "win64" if member == "winX64" else "arm64", code, None


def verify_products(core, width, plan, products, index):
    """Validate a nonempty subset. The caller must also enforce the selected target set."""
    fn = profile(core, width, plan)
    expected = locked(index, plan, width)
    need(type(products) is dict and 1 <= len(products) <= len(KEYS)
         and all(type(k) is str and k in KEYS for k in products), "unknown product or empty set")
    supplied = dict(products)
    need(all(type(blob) is bytes and [len(blob),digest(blob)] == expected[k]
             for k,blob in supplied.items()), "product size or SHA-256 differs from typed observation")
    evidence, bodies = {}, {}
    try:
        for key in sorted(supplied):
            blob = supplied[key]
            abi, code, wrapper = unpack_product(key, blob, expected)
            if abi in bodies:
                need(bodies[abi] == (code,wrapper), "different code for the same calling convention")
            else:
                bodies[abi] = code,wrapper
            evidence[key] = dict(abi=abi, sha256=digest(blob), bytes=len(blob))
    except (IndexError, KeyError, OverflowError, StructError) as error:
        raise ValueError("unexpected container field") from error
    if "arm64" in bodies and "jni" in bodies:
        need(bodies["arm64"][0] == bodies["jni"][0], "JNI changed the ARM64 leaf")
    proofs = {abi:prove_body(fn,width,abi,*pair) for abi,pair in sorted(bodies.items())}
    result = dict(schema=PROFILE, core_sha256=digest(core.canonical_bytes), plan=plan,
                  export="combine", parameter_types=[p["type"] for p in fn["params"]],
                  result_type=fn["returns"][0], width=width, index_sha256=INDEX_SHA256,
                  products=evidence, proofs=proofs, solver="Z3 "+z.get_version_string(),
                  assumptions=[
                      "ABI-conforming caller, readable argument slots and a valid return address",
                      "The checked text is loaded unchanged and receives the declared argument widths",
                      "JNI values preserve their declared bits and use the matching Java signature"],
                  scope="Supplied function bodies and included JNI bridge, not a loader or process proof",
                  machine_code_executed=False, deployment_authorized=False)
    result["receipt_sha256"] = digest(json.dumps(result, sort_keys=True, ensure_ascii=True,
                                               separators=(",",":")).encode("ascii"))
    return result
