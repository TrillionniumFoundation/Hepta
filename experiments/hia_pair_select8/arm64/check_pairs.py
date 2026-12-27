"""Cross-check a fixed Core v9 corpus on Linux x86-64 and three AArch64 targets."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT)]

import unicorn
import z3
from hepta.hia_arm64_object_format import (Arm64ObjectUnsupported, bind_arm64_scalar_object,
                                           bind_ios_arm64_scalar_object)
from hepta.hia_machine_aarch64_elf import write_elf_object
from hepta.hia_machine_aarch64_macho import write_macho_object
from hepta.hia_pair8 import request_for
from tools import check_hia_arm64_scalar_cross as cross
from tools import qualify_hia_pair8_matrix as x64
from experiments.hia_arm64_scalar_emulation_4a83936.check_hia_arm64_emulation import elf_text, mach_text

from emulate12 import Leaf
from encoder12 import CORE_SHA256, RELATIONS, SOURCE_SHA256, encode
from pair12_model import MASK, compare, decode, require

TABLE = "237cc4c2539bfe7b6fef859e0ca2bffbaa466dce91856190cfed2ea1ba0bec79"
EDGE = (0, 1, 2, 0x7fffffff, 0x80000000, 0x80000001, 0xfffffffe, MASK)
UPPER = ((0, 0), (MASK, 0), (0, MASK), (0xa5a5a5a5, 0x5a5a5a5a))
NAME = "calculate"


def digest(raw):
    return sha256(raw).hexdigest()


def exact(raw, expected):
    decode(raw)
    require(raw == expected, "unexpected pair encoding")


def binding(obj, name, target):
    if target == "arm64-apple-ios16":
        return bind_ios_arm64_scalar_object(obj, name)
    return bind_arm64_scalar_object(obj, name, target)


def check_object(obj, code, target):
    result = binding(obj, NAME, target)
    exact(result.text, code)
    require(result.binding["object_sha256"] == digest(obj)
            and result.binding["text_sha256"] == digest(code), "object identity differs")
    for wrong in cross.TARGETS:
        if wrong == target:
            continue
        try:
            binding(obj, NAME, wrong)
        except Arm64ObjectUnsupported:
            continue
        raise ValueError("accepted a different target")
    offset = result.binding["text_file_offset"]
    # A semantically equivalent instruction might still carry the wrong encoding.
    for i in range(96):
        altered = bytearray(obj)
        altered[offset + i // 8] ^= 1 << (i % 8)
        try:
            exact(binding(bytes(altered), NAME, target).text, code)
        except ValueError:
            continue
        raise ValueError("accepted a changed code bit")


def check_target(tools, out, decoder, key, target, code, answers):
    _, platform, version, apple = cross.TARGETS[target]
    symbols = [{"name": NAME, "offset": 0, "size": 12, "global": True}]
    obj = (write_macho_object(code, symbols, [], platform=platform) if apple
           else write_elf_object(code, symbols, []))
    check_object(obj, code, target)
    prefix = out / (key + "-" + platform)
    source = prefix.with_suffix(".o")
    source.write_bytes(obj)
    linked = cross.link(tools, target, source, prefix.with_suffix(".lib"))
    listing = None
    for final, image in enumerate((obj, linked)):
        section, words = decoder.inspect(image, target, NAME)
        exact(section, code)
        second = (mach_text(image, NAME, final, apple, version) if apple
                  else elf_text(image, NAME, final))
        exact(second, code)
        require(len(words) == 3 and (listing is None or listing == words), "disassembly drift")
        listing = words
        machine = Leaf(section)
        for (a, b), expected in answers.items():
            for hi0, hi1 in UPPER:
                got = machine.run(a | hi0 << 32, b | hi1 << 32)
                require(got == expected, "Core/Unicorn mismatch")
    return {"object": digest(obj), "linked": digest(linked), "instructions": listing,
            "runs": len(answers) * len(UPPER) * 2}


def matrix(subjects, artifacts, codes):
    rows = []
    for source, key in product(subjects, repeat=2):
        expected = artifacts[source][0]
        candidate = artifacts[key][0]
        witness = compare(expected, codes[key])
        require((witness is None) == (subjects[source]["class"] == subjects[key]["class"]),
                "symbolic result differs from the independent classification")
        row = {"core": source, "arm": key, "different_output": "unsat" if witness is None else "sat"}
        if witness is not None:
            low = tuple(w & MASK for w in witness)
            first, second = x64.vm(expected, low), x64.vm(candidate, low)
            require(first != second == Leaf(codes[key]).run(*witness),
                    "SMT witness rejected by VM or emulator")
            row.update(abi=list(witness), source_result=first, arm_result=second)
        rows.append(row)
    require(len(rows) == 144 and sum("abi" in row for row in rows) == 104, "incomplete matrix")
    return rows


def source_hashes():
    names = (HERE / "check_pairs.py", HERE / "pair12_model.py", HERE / "encoder12.py",
             HERE / "emulate12.py", HERE / "pair_select12.hepta", HERE / "reference.json",
             ROOT / "experiments/hia_arm64_scalar_emulation_4a83936/check_hia_arm64_emulation.py",
             ROOT / "tools/check_hia_arm64_scalar_cross.py", ROOT / "tools/qualify_hia_pair8_matrix.py",
             ROOT / "hepta/hia_machine_aarch64_elf.py", ROOT / "hepta/hia_machine_aarch64_macho.py",
             ROOT / "hepta/hia_arm64_object_format.py", ROOT / "hepta/hia_pair8.py",
             ROOT / "hepta/hia_program_runtime.py", ROOT / "hepta/hia_agent_assembly.py")
    return {p.relative_to(ROOT).as_posix(): digest(p.read_bytes()) for p in names}


def run(args):
    sources = source_hashes()
    require(unicorn.__version__ == "2.1.4" and z3.get_version_string() == "4.15.4",
            "unexpected solver or emulator version")
    raw = (HERE / "reference.json").read_bytes()
    require(digest(raw) == TABLE, "reviewed Clang reference changed")
    reference = json.loads(raw)
    inputs = {name: (ROOT / name).read_bytes() for name in x64.PINS}
    require({k: digest(v) for k, v in inputs.items()} == x64.PINS, "unexpected x86 inputs")
    identity = x64._checker_source_identity()
    subjects, artifacts = x64.prepare(inputs)
    codes, by_target, solver = {}, {}, None
    with tempfile.TemporaryDirectory(prefix="hia-arm-pair-") as scratch:
        tools = Path(scratch)
        cross.stage_tools(tools, args.llvm, args.lld)
        decoder = cross.Decoder(tools)
        out = tools / "images"
        out.mkdir()
        for key, (core, build, _) in artifacts.items():
            checked, name, request = request_for(core)
            require(name == NAME and request.hex() == key and request == build.request
                    and checked.sha256 == subjects[key]["core_sha256"], "source drift")
            proof, current = x64.compare(key, key, subjects, artifacts, identity)
            require(solver is None or solver == current, "solver identity changed")
            solver = current
            require(proof["status"] == "smt_validated", "x86 final artifact was not verified")
            op, reverse = request
            text = encode(op, reverse)
            exact(text, bytes.fromhex(reference[f"{RELATIONS[op]}:{reverse}"]))
            codes[key] = text
            answers = {pair: x64.vm(checked, pair) for pair in product(EDGE, repeat=2)}
            require(all(x64.concrete(build.text_bytes, *pair) == v for pair, v in answers.items()),
                    "x86 and Core differ")
            results = {t: check_target(tools, out, decoder, key, t, text, answers)
                       for t in cross.TARGETS}
            by_target[key] = {"a64_text": text.hex(), "arm_targets": results, "x64": subjects[key]}
        for target, (_, platform, _, apple) in cross.TARGETS.items():
            if apple:
                other = "macos" if platform == "ios" else "ios"
                cross.link(tools, target, out / ("0000-" + other + ".o"),
                           out / ("bad-" + platform + ".lib"), mismatch=True)
        rows = matrix(subjects, artifacts, codes)
    require(source_hashes() == sources, "cross-check source changed")
    require(len(set(codes.values())) == 12 and identity == x64._checker_source_identity(),
            "incomplete code set or checker drift")
    require(all((ROOT / name).read_bytes() == v for name, v in inputs.items()), "inputs changed")
    calls = sum(t["runs"] for v in by_target.values() for t in v["arm_targets"].values())
    require(calls == 18432, "unexpected emulator execution count")
    return {"schema": "hia.experiment.pair12.v1", "status": "PASS", "subjects": by_target,
            "source_files": sources, "encoder_source": SOURCE_SHA256, "encoder_core": CORE_SHA256,
            "a64_reference": TABLE, "x64_inputs": x64.PINS, "cross_tools": cross.PINS,
            "unicorn": unicorn.__version__, "solver": solver, "matrix": rows,
            "edge_values": EDGE, "upper_pairs": UPPER, "arm_edge_executions": calls,
            "counterexamples_replayed": 104, "a64_equivalent_cells": 40,
            "x64_safe_core_images": len(subjects), "a64_objects": len(subjects) * 3,
            "bit_change_refusals": len(subjects) * 3 * 96, "object_target_refusals": len(subjects) * 6,
            "apple_link_refusals": 2, "native_target_executed": False, "deployment": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("llvm", "lld", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    options = parser.parse_args()
    require(not options.output.exists(), "fresh output required")
    result = run(options)
    with options.output.open("x") as stream:
        json.dump(result, stream, sort_keys=True, indent=2)
        stream.write("\n")
    print(result["status"], result["arm_edge_executions"])
