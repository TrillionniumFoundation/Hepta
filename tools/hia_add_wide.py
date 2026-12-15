"""AVX512BW two-vector plan for the exact add_bytes Core in hia_add_kernel.

An experimental optional plan. Its checked short path is the AVX2 overlap
plan. The only displacements in the long path denote the next 64 byte vector.
"""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_safe_core_leaf_elf import _bind_zero_import_scalar_artifact
from tools.hia_add_kernel import SOURCE, instructions
from tools.hia_add_kernel_check import EXPECTED, LAYOUT, decode, discharge, obligations


def available():
    features = {"avx2", "avx512f", "avx512bw"}
    cpu = [set(row.split()) for row in Path("/proc/cpuinfo").read_text().splitlines()
           if row.startswith("flags")]
    return bool(cpu) and all(features <= flags for flags in cpu)


def emit(source):
    fallback = instructions(source, "overlap")
    pair = bytearray()
    for op, base in ((0x6f, 7), (0xfc, 6), (0x7f, 2)):
        for lane in (0, 1):
            evex = 0x7d - lane*8 if op == 0xfc else 0xfe
            pair.extend((0x62, 0xf1, evex, 0x48, op, 4 + 72*lane, base))
            if lane:
                pair.append(1)  # EVEX compressed displacement of one zmm
    code = bytearray.fromhex("4881f980000000 7277 31c0 4c8d4980 eb33")
    code.extend(pair)
    code.extend(bytes.fromhex("480580000000 4c39c8 72c8 4c89c8"))
    code.extend(pair)
    code.extend(bytes.fromhex("4889c8 c5f877 c3"))
    if len(code) != 128:
        raise ValueError("unexpected long-path size")
    code.extend(fallback)
    return write_elf_object(bytes(code), [{"name": "add_bytes", "global": True,
                                            "offset": 0, "size": len(code)}], [])


def decode_wide(text):
    def require_at(address, expected):
        expected = bytes.fromhex(expected)
        if text[address:address+len(expected)] != expected:
            raise ValueError(f"unexpected wide instruction at {address}")

    def relative(address, opcode, destination):
        require_at(address, opcode)
        delta = text[address+1:address+2]
        if len(delta) != 1 or address+2+int.from_bytes(delta, "little", signed=True) != destination:
            raise ValueError("wide branch destination")

    require_at(0, "4881f980000000")
    relative(7, "72", 128)
    require_at(9, "31c0 4c8d4980")
    relative(15, "eb", 68)
    for start in (17, 76):
        require_at(start,    "62f1fe486f0407 62f1fe486f4c0701")
        require_at(start+15, "62f17d48fc0406 62f17548fc4c0601")
        require_at(start+30, "62f1fe487f0402 62f1fe487f4c0201")
    require_at(62, "480580000000 4c39c8")
    relative(71, "72", 17)
    require_at(73, "4c89c8")
    require_at(121, "4889c8 c5f877 c3")
    edges = decode(text[128:], "overlap")
    return [[7,128], [15,68], [71,17]] + [[i+128, j+128] for i,j in edges]


def steps():
    yield from obligations("overlap")
    for key, env, bad in obligations("avx2x4"):
        if key.endswith("-128"):
            yield key, env, bad
    for key, env, bad in obligations("overlap"):
        if key in ("overlap-loop", "overlap-result-32", "overlap-address-32"):
            yield "wide-"+key.replace("32","128"), env, bad.replace("32","128")
    yield "two-zmm-lanes", "(declare-const k Int)", """(and (<= 0 k) (< k 128)
        (not (and (<= 0 (div k 64)) (< (div k 64) 2)
                  (<= 0 (mod k 64)) (< (mod k 64) 64)
                  (= k (+ (* 64 (div k 64)) (mod k 64))))))"""
    yield "unsigned-last", "(declare-const n (_ BitVec 64))", """(and (bvuge n (_ bv128 64))
        (not (and (bvult (bvsub n (_ bv128 64)) n)
                  (= (bvadd (bvsub n (_ bv128 64)) (_ bv128 64)) n))))"""


def check(source, obj, library):
    if assemble_program(source).sha256 != EXPECTED:
        raise ValueError("unexpected HIA source")
    bound = _bind_zero_import_scalar_artifact(obj, library, "add_bytes", layout=LAYOUT)
    body = bound["text"]
    edges = decode_wide(body)
    version, lemmas = discharge(steps())
    return {"choice": "wide512", "core": EXPECTED, "size": len(body),
            "binding": bound["binding"], "solver": version, "step_checks": lemmas,
            "edges": edges, "production_authority": False,
            "assumptions": ["hand-modeled instructions, SysV and loader",
                            "AVX2 and AVX512F/BW enabled on every executing CPU and by OS",
                            "two immutable, valid equal-length inputs, valid disjoint output and stack",
                            "physical and virtual memory validity for the duration of the call"]}


def build(folder):
    folder.mkdir(mode=0o700)
    source = SOURCE.read_bytes()
    obj, image = folder/"wide512.o", folder/"wide512.so"
    obj.write_bytes(emit(source))
    subprocess.run(["ld", "-m", "elf_x86_64", "-shared", "-z", "defs", "-z", "noexecstack",
                    "-z", "relro", "-z", "now", "--hash-style=both", "--build-id=none",
                    "-o", image, obj], check=True)
    checked = check(source, obj.read_bytes(), image.read_bytes())
    (folder/"checks.json").write_text(json.dumps({"wide512":checked}, indent=2))
    (folder/"binaries.json").write_text(json.dumps({image.name:sha256(image.read_bytes()).hexdigest()}))
    return checked


if __name__ == "__main__":
    result = build(Path(sys.argv[1]))
    print(result["size"], len(result["step_checks"]), result["solver"])
