# Copyright 2026 TrillionniumFoundation. SPDX-License-Identifier: Apache-2.0
"""Recheck saved direct HIA outputs against rebuilt v9 inputs and decoded A64 semantics."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
from struct import pack
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a64proof as proof
import rebuild
import reference

ROSTER = "f16d4829b756b2e3bd4df84ae3fe671daf03670d283e46ce2dc753fdea820ea9"


def digest(data):
    return sha256(data).hexdigest()


def controls(samples):
    """The negative path calls the validator directly, without an image digest gate."""
    rejected = {}

    def reject(label, wire, image, reason):
        try:
            proof.verify(wire, image)
        except ValueError as exc:
            proof.need(str(exc).startswith(reason), f"wrong rejection of {label}: {exc}")
            rejected[label] = str(exc)
            return
        raise ValueError("accepted mutation " + label)

    def replace(label, sample, index, replacement, reason="A64 counterexample"):
        wire, image = samples[sample]
        pc = proof.ENTRY + 4 * index
        changed = image[:pc] + pack("<I", replacement) + image[pc+4:]
        proof.need(changed != image and len(changed) == len(image), "bad control")
        reject(label, wire, changed, reason)

    replace("wrong_machine", "identity", -60, 0, "ELF or harness")
    replace("size", "identity", -40, 400, "ELF segment")
    replace("entry_call", "identity", -16, 0x94000011, "ELF or harness")
    replace("unknown_opcode", "identity", 3, 0xffffffff, "unsupported")
    replace("short_frame", "identity", 0, 0xd101c3ff, "frame allocation")
    replace("lr_save", "identity", 1, 0xf90037fe, "frame allocation")
    replace("lr_restore", "identity", 4, 0xf94037fe, "link or stack")
    replace("sp_restore", "identity", 5, 0x9101c3ff, "link or stack")
    replace("wrong_ret_reg", "identity", 6, 0xd65f0000, "unsupported")
    replace("overwrite_lr", "identity", 2, 0xb9007be0, "incorrect local store")
    replace("uninitialized", "identity", 3, 0xb94007e0, "register or uninitialized")
    replace("result_slot", "add_97", 9, 0xb90007e0, "incorrect local store")
    replace("multiply", "square", 5, 0x0b010000)
    replace("arithmetic", "add_97", 7, 0x4b010000)
    replace("mask", "add_97", 8, 0x53003c00)
    replace("literal", "add_97", 3, 0x52800c40)
    replace("bool_and", "inside", 19, 0x2a010000)
    replace("bool_not", "swap255", 11, 0x2a2003e0)
    replace("bool_or", "bool_const", 9, 0x0a010000)
    replace("selection", "inside", 32, 0x1a820020)
    # HI agrees with NE on a comparison with zero. Require canonical NE too.
    replace("equivalent_select", "inside", 32, 0x1a828020, "noncanonical")
    replace("xor", "ternary_edges", 7, 0x2a010000)
    replace("wrong_return_value", "add_97", 10, 0xb94007e0)
    replace("call_into_body", "asymmetric", 4, 0x94000017)
    replace("call_back", "asymmetric", 4, 0x97ffffff)
    replace("branch_to_other_block", "asymmetric", 9, 0x14000009)
    replace("branch_into_body", "asymmetric", 12, 0x14000007)
    replace("branch_back", "asymmetric", 12, 0x17ffffff)
    replace("conditional_inverted", "asymmetric", 7, 0x35000060)
    replace("conditional_destination", "asymmetric", 7, 0x34000080)
    replace("wrong_edge_argument", "asymmetric", 10, 0xb94003e0)
    replace("jump_argument", "ternary_edges", 27, 0xb94007e0)
    for i, name in enumerate(("lt", "le", "eq", "ne", "gt", "ge")):
        sample = f"edge_{i:02}"
        image = samples[sample][1]
        term = next(t for t in proof.decode(image) if t.op == "csinc")
        word = int.from_bytes(image[term.pc:term.pc+4], "little")
        replace("compare_" + name, sample, (term.pc-proof.ENTRY)//4, word ^ 0x1000)

    wire, image = samples["identity"]
    for label, data, reason in (("truncated", image[:-4], "truncated"),
                                ("trailing_ret", image + image[-4:], "unconsumed")):
        data = data[:96] + len(data).to_bytes(8, "little") * 2 + data[112:]
        reject(label, wire, data, reason)
    reject("changed_wire", samples["add_98"][0], samples["add_97"][1], "A64 counterexample")
    return rejected


def replay(directory):
    # Rebuild only the checked Core and normalized wire. Never run the supplied
    # images, the HIA emitter or the reference emitter in this process.
    need = proof.need
    need(directory == directory.resolve(strict=True) and directory.is_dir(), "canonical input directory")
    roster = json.loads(rebuild.g.checked_file(rebuild.HERE/"rebuild.json", ROSTER))
    need(roster["emitter_sha256"] == rebuild.BACKEND and roster["core_sha256"] == rebuild.CORE
         and roster["source_sha256"] == rebuild.SOURCE, "different emitter")
    emitter = rebuild.g.checked_file(rebuild.HERE/"emit.hepta", rebuild.SOURCE)
    need(rebuild.assemble_program(emitter).sha256 == rebuild.CORE, "different emitter Core")
    q, model, _, _ = rebuild.g.setup(rebuild.ROOT)
    cases = rebuild.examples(q)
    need(len(cases) == 62 and cases.keys() == roster["cases"].keys(), "wrong corpus")
    names = {name + ext for name in cases for ext in (".wire", ".elf", ".out")}
    need(names == {p.name for p in directory.iterdir()}, "wrong file inventory")
    reports, samples = {}, {}
    totals = Counter()
    for name, source in sorted(cases.items()):
        approved = roster["cases"][name]
        program = rebuild.assemble_program(source)
        wire = rebuild._read(directory/(name+".wire"), 1728).raw
        image = rebuild._read(directory/(name+".elf"), 65536).raw
        outputs = rebuild._read(directory/(name+".out"), 256).raw
        need(len(outputs) == 256 and digest(outputs) == approved["outputs"], "changed output evidence")
        need(digest(source) == approved["source"] and program.sha256 == approved["core"], "changed input")
        need(wire == reference.encode(program) and digest(wire) == approved["wire"], "different wire")
        checked = proof.verify(wire, image)
        need(checked["elf"] == approved["image"] and len(image) == approved["bytes"], "different ELF")
        need(checked["records"] == approved["records"] and
             checked["counts"].get("21", 0) + 1 == approved["calls"], "call or row count")
        need(128 * model.bounds(program)["max_call_depth"] == checked["entry_stack_bound"], "depth")
        totals.update(checked["counts"])
        reports[name] = {k: checked[k] for k in ("elf", "words", "obligations", "entry_stack_bound", "max_slots")}
        samples[name] = (wire, image)
    counts = {int(key): n for key, n in totals.items()}
    need(set(counts) == set(range(1, 25)), "incomplete operation coverage")
    negatives = controls(samples)
    return dict(schema="hia.direct-byte.a64-validation.v1", roster_sha256=ROSTER,
                driver_sha256=digest(Path(__file__).read_bytes()),
                verifier_sha256=digest(Path(proof.__file__).read_bytes()),
                normalization_sha256=digest(Path(reference.__file__).read_bytes()),
                backend_sha256=rebuild.BACKEND, z3=checked["z3"], cases=reports,
                counts={name: counts[number] for name, number in reference.OPS.items()},
                images=len(reports), words=sum(s["words"] for s in reports.values()),
                instance_obligations=sum(s["obligations"] for s in reports.values()),
                shared_frame_lemmas=checked["shared_frame_lemmas"],
                solver_counterexamples=sum(v.startswith("A64 counterexample") for v in negatives.values()),
                negative_controls=negatives, caller_proved=False, target_native_execution=False,
                release_authority=False, source_normalizer_proved=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--images", type=Path, required=True, help="untouched output of rebuild.py --output")
    args = parser.parse_args()
    print(json.dumps(replay(Path(os.path.abspath(args.images))), sort_keys=True, indent=2))
