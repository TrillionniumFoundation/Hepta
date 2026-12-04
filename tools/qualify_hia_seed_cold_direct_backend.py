"""Qualify the direct-register profile through every retained native control.

The entire preceding compiler and SHA qualifier is reconstructed exactly.
Only the explicit compiler role and fast-image profile change. The added
numeric-slot cases keep third select operands dirty across aliasing results,
register pressure and all five admitted scalar widths.
"""
from hashlib import sha256
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
PREDECESSOR = "tools/qualify_hia_seed_cold_sha_backend.py"
PREDECESSOR_SHA256 = "370b692a5c6afba912ec9c79068e609227367a328b3ac70356b3a2a22e59b5ee"
SELECT_CONTROLS = r'''
# Additional independent numeric-slot controls; all previous cases remain.
for direct_truth in (0, 1):
 for direct_spills in (0, 8, 16, 24):
  for direct_width in (1, 8, 16, 32, 64):
   for direct_result in (6, 7, 10):
    packet=Wire(64);packet.label("entry",function=True)
    direct_rng=random.Random(0xD13EC7+direct_spills*17+direct_width)
    direct_a,direct_b,direct_c=[direct_rng.getrandbits(64)for _ in range(3)]
    for slot,value in ((3,direct_truth),(4,direct_a),(5,direct_b),(9,direct_c)):
     packet.constant(slot,value)
    packet.op(1,6,5,9,0,64,0,9)
    packet.op(14,7,4,9,0,64,0,9)
    direct_expected=[]
    for direct_i in range(direct_spills):
     direct_value=direct_rng.getrandbits(64)
     packet.constant(12+direct_i,direct_value)
     packet.op(1,12+direct_i,12+direct_i,9,0,64,0,9)
     direct_expected.append((direct_value+direct_c)&MASK)
    packet.op(27,direct_result,3,7,6,direct_width,0,{1:0,8:6,16:7,32:8,64:9}[direct_width])
    direct_chosen=(direct_a^direct_c)if direct_truth else((direct_b+direct_c)&MASK)
    direct_chosen &= (1<<direct_width)-1
    packet.snapshot([direct_result]+list(range(12,12+direct_spills)),40)
    packet.constant(40,0xD13EC7);packet.returned(40)
    cases.append(("direct-select-dirty-third-operand",
                  (packet.pack(),struct.pack("<"+"Q"*(1+direct_spills),direct_chosen,*direct_expected),0xD13EC7)))
'''
EDITS = (
    ('b1=seeds.flat("seed_cold_sha_backend","v1")',
     'b1=seeds.flat("seed_cold_direct_backend","v1")'),
    ('"*-seed_cold_sha_backend-project.stdout.bin"',
     '"*-seed_cold_direct_backend-project.stdout.bin"'),
    ('fast=seeds.flat("cold_sha256_nonalias_rolling","cold-sha")',
     'fast=seeds.flat("cold_sha256_nonalias_rolling","cold-direct")'),
    ('groups=Counter();started=time.monotonic();records=',
     SELECT_CONTROLS + '\ngroups=Counter();started=time.monotonic();records='),
)


def qualified_source():
    original = (ROOT / PREDECESSOR).read_bytes()
    if len(original) != 8873 or sha256(original).hexdigest() != PREDECESSOR_SHA256:
        raise ValueError("complete predecessor qualifier differs")
    result = original.decode()
    for before, after in EDITS:
        if result.count(before) != 1:
            raise ValueError("qualification successor anchor differs")
        result = result.replace(before, after)
    restored = result
    for before, after in reversed(EDITS):
        if restored.count(after) != 1:
            raise ValueError("qualification inverse anchor differs")
        restored = restored.replace(after, before)
    if restored.encode() != original:
        raise ValueError("complete predecessor qualifier inverse differs")
    return original, result


def main():
    original, program = qualified_source()
    namespace = {"__name__": "_hia_cold_direct_complete_qualifier",
                 "__file__": str(Path(__file__).resolve())}
    exec(compile(program, __file__ + "::complete_predecessor_successor", "exec"), namespace)
    if (ROOT / PREDECESSOR).read_bytes() != original:
        raise ValueError("predecessor changed during native qualification")
    # Retain the initially rejected malformed type/width relation as explicit
    # native refusals, with whole source/output/workspace equality.
    import struct
    refusals = []
    for group, (packet, _, _) in namespace["cases"]:
        if group != "direct-select-dirty-third-operand":
            continue
        start = struct.unpack_from("<Q", packet, 64)[0]
        positions = [at for at in range(start, len(packet) - 63, 64)
                     if struct.unpack_from("<Q", packet, at)[0] == 27]
        if len(positions) != 1:
            raise ValueError("independent select fixture has ambiguous opcode")
        bad = bytearray(packet)
        at = positions[0]
        kind = struct.unpack_from("<Q", bad, at + 56)[0]
        struct.pack_into("<Q", bad, at + 56, 9 if kind == 0 else 0)
        packet = bytes(bad)
        results = [namespace["call"](native, packet, bytes([165]) * (1 << 20),
                                     bytes([109]) * (1 << 20))
                   for native in (namespace["original"], namespace["first"], namespace["second"])]
        if not (results[0] == results[1] == results[2]
                and results[0][0] == 4294967295
                and results[0][2] == bytes([165]) * (1 << 20)):
            raise ValueError("malformed select type/width refusal differs")
        refusals.append({"packet_sha256": sha256(packet).hexdigest(),
                         "result": results[0][0], "complete_buffers_equal": True})
    if len(refusals) != 120:
        raise ValueError("complete select type/width refusal domain differs")
    (namespace["out"] / "select-admission-refusals.json").write_text(
        json.dumps(refusals, indent=2) + chr(10))
    report = namespace["report"]
    if report["original_cases"] != 475 or report["additional_scalar_cases"] != 216:
        raise ValueError("complete original and added numeric domains differ")
    report.update(
        scope="direct-register private compiler profile; full original numeric and SHA controls; no whole cold claim",
        complete_predecessor_qualifier={"path": PREDECESSOR, "bytes": len(original),
                                       "sha256": PREDECESSOR_SHA256},
        original_scalar_cases_retained=96,
        additional_select_cases=120,
        additional_select_type_refusals=120,
        exact_predecessor_inverse=True,
    )
    (namespace["out"] / "qualification.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    print("DIRECT_REGISTER_COMPLETE_NATIVE_CONTROLS_PASS", json.dumps(report), flush=True)


if __name__ == "__main__":
    main()
