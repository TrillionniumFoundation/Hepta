"""Build VM-produced ELF comparison controls for the two u32 equality predicates."""
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "order_classes"))
from check_observation import ROOT, assemble_program, digest, read, require
from check_order import classify, sources
from hepta.hia_program_runtime import _Machine, _Owner, _View

TINY = {b"\x89\xf0\xc3": "db07409f6a4476f4ea5ad551be21f06b422938e95e61136bc412353a985b806e",
        b"\x89\xf8\xc3": "ba4ce9eb30cb112f66bd4c80f40eb2132af1f818c6d56f508abf0ca1c78dc1d8"}


def derive_writer(data):
    require(digest(data) == "d0477c382149604b40984d7603ffae7fa0320b2885bc39c0172197afeda0f4f1", "writer input")
    source = data.decode("ascii")
    prefix = source[:source.index("  p3:usize")].replace('eight:usize = const() {"value":8}',
                                                       'three:usize = const() {"value":3}')
    before = prefix.replace("compare.eq(len,eight)", "compare.eq(len,three)")
    after = source[source.index("fn f2("):].replace('  size:u8 = const() {"value":8}',
                                                   '  size:u8 = const() {"value":3}')
    body = """  head:u8 = buffer.load(code,p0)
  reg:u8 = buffer.load(code,p1)
  tail:u8 = buffer.load(code,p2)
  mov:u8 = const() {"value":137}
  from_y:u8 = const() {"value":240}
  from_x:u8 = const() {"value":248}
  ret_op:u8 = const() {"value":195}
  start_ok:bool = compare.eq(head,mov)
  is_y:bool = compare.eq(reg,from_y)
  is_x:bool = compare.eq(reg,from_x)
  end_ok:bool = compare.eq(tail,ret_op)
  either:bool = bool.or(is_y,is_x)
  ends:bool = bool.and(start_ok,end_ok)
  accepted:bool = bool.and(either,ends)
  ret(accepted)
end
"""
    result = (before + body + after.replace("text_start,eight,sixteen", "text_start,three,sixteen")).encode()
    require(digest(result) == "d8b1d46b57ea6eb1afc54672f20b3a65c8974196ccf14ab741602c5f5bb70287", "derived writer changed")
    return result


def apply(program, source, cap, status):
    vm = _Machine(program, 4096, 0, None, 16)
    src = _Owner(-1, bytearray(source))
    dst = _Owner(-2, bytearray(b"\xa5" * cap))
    tmp = _Owner(-3, bytearray())
    result, = vm.invoke(vm.functions["f0"], [_View(src, False), _View(dst, True), _View(tmp, True)])
    n = status if status <= cap else 0
    require(result == status and src.data == source and dst.data[n:] == b"\xa5" * (cap - n)
            and not vm.allocation_attempts, "effect or extent mismatch")
    return bytes(dst.data[:n])


def objects():
    result = read()
    large = (ROOT / "examples/hia_bootstrap/pair_select8.hepta").read_bytes()
    require(digest(large) == "17ac0ee70d478d609fd97901cd5a5d133b543978d5881dc201a112c652dcfc11", "encoder")
    writer = (HERE.parent / "elf_calculate8.hepta").read_bytes()
    small = (HERE / "equality3.hepta").read_bytes()
    require(digest(small) == "86f7b9951be5a7d0ada71f424acae432c2e7bbef00485b40bde3be7772b5fdbb", "tiny encoder")
    enc8, obj8, enc3, obj3 = map(assemble_program, (large, writer, small, derive_writer(writer)))
    candidates = dict(sources())
    for rel, order in product(range(6), range(2)):
        packet = bytes([rel, order])
        key, _, partition = classify(candidates[packet.hex()])
        require(key == packet.hex(), "wrong source")
        if rel >= 2:
            apply(enc3, packet, 8, 0xffffffff)
            continue
        apply(enc3, packet, 2, 0xfffffffe)
        code = apply(enc3, packet, 8, 3)
        require(partition[0] == partition[2] and code == (b"\x89\xf8\xc3" if partition[0] == "x"
                                                        else b"\x89\xf0\xc3"), "projection disagreement")
        apply(obj3, code, 663, 0xfffffffe)
        obj = apply(obj3, code, 672, 664)
        require(digest(obj) == TINY[code], "projection object")
        if key == "0100":
            result["leaf3"] = obj
            original = apply(enc8, packet, 8, 8)
            result["leaf8"] = apply(obj8, original, 672, 664)
            require(digest(result["leaf8"]) == "03c0040991af3389e4d05b56cc1eb86895b789f1affe430ab4e3c93035436f15",
                    "original object")
    for packet in (b"", b"\x00", b"\x00\x02", b"\xff\xff", bytes(3)):
        apply(enc3, packet, 8, 0xffffffff)
    for byte in range(256):
        for index in range(3):
            changed = bytearray(b"\x89\xf8\xc3")
            changed[index] = byte
            if bytes(changed) not in TINY:
                apply(obj3, bytes(changed), 672, 0xffffffff)
    return result
