"""Prepare a fixed, unchecked selected-SSA reflection input; never run Lean.

The original Core/profile exporter is called unchanged. Its output is bound to
separate named-SSA data, a positional certificate and the reviewed Lean fragment.
This program has no subprocess, LLVM, native or proof-checker entry point.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
from pathlib import Path
import re
import stat
import sys

PINS = json.loads(r'''{
  "base_commit": "2f338f92064e5b67f2d3b77f15ab4469ab4a67b1",
  "base_tree": "9c9c34ea948af14fa1ab79b5ea017403cf28fae8",
  "source_map": {
    "bytes": 937917,
    "sha256": "a9f81917260c9b961f354fd2a61ee686f039b2c127dcf6bdf6b69d71ba7c64a3",
    "git_blob": "1f2588fae7193a8cf7a04144b11416c6cbbd435a"
  },
  "required_source_rows": [
    {
      "path": "formal/HiaSelectedCore.lean",
      "bytes": 1968,
      "sha256": "6e3ead9a3b3dc54a9a0aaa1748b4efc3274bbe8a24387fdc5702cb2ef7059b4d",
      "git_blob": "2f8db797ea34f0341c764c94545aee8c35d7413b"
    },
    {
      "path": "formal/toolchain-lock.json",
      "bytes": 517,
      "sha256": "af6824b79535fcf144ff823444649ef218b8af84a211cb2e9fa3082629003036",
      "git_blob": "86c50142561c3ab67dfa69ae051c09bc54649ebb"
    },
    {
      "path": "formal/proof-dependencies.txt",
      "bytes": 22994,
      "sha256": "77616e1c541092ffc3f6c32b02cf37746bef0466732c381e99e28de1b23310fa",
      "git_blob": "80d85e9b40a4ca2117ee1ef87bf19c04d476cd3b"
    },
    {
      "path": "tools/qualify_hia_selected_formal.py",
      "bytes": 20613,
      "sha256": "f0fa4994e631cb912cbce2d2785650ea989992883e8afcffbd381553f16a704f",
      "git_blob": "9b8a54ad45d0c19a5aac7cc6455331504fab6df4"
    },
    {
      "path": "hepta/hia_program.py",
      "bytes": 46366,
      "sha256": "0def9c55955ed61ece92eaad9ef6f244e812c7b92f3e877227db7173f8045288",
      "git_blob": "9c8005d31fd651a73da9a1e2d3eda63752efdbb2"
    },
    {
      "path": "hepta/hia_capability_flow.py",
      "bytes": 3064,
      "sha256": "305b5f747761f72c57dd5ff726ef6ef1350242cbdd5524931b7548eb5d7a5587",
      "git_blob": "145fa7b3a79531f9db65527d60677cc5831ddb25"
    },
    {
      "path": "hepta/hia_opcodes.py",
      "bytes": 20723,
      "sha256": "05d09dad1057b9a929389ac80de1fddf533652e63160434ace41818c22f0289b",
      "git_blob": "eb2d086258503e6e4e9b5aa16ccb059eebe1d4b3"
    },
    {
      "path": "hepta/hia_schema.py",
      "bytes": 5652,
      "sha256": "b6bd0864fbe2a90e8f2f705da1d81c8b1afae001d8608f54f8f1fca477cdf253",
      "git_blob": "28a7de9d1317a720f09e066427631b957bfdf16b"
    },
    {
      "path": "hepta/hia_program_runtime.py",
      "bytes": 29957,
      "sha256": "ce39be78627f253447f1d4e4b3272ba6689c594c31b22e3be204b1fcfea2ca56",
      "git_blob": "dd24880949eef55aa7516ddafe9e023c09ec48d6"
    },
    {
      "path": "hepta/hia_bounded_memory.py",
      "bytes": 2744,
      "sha256": "3413e3f7dfb77b7672eba6b99b1a2320cb6bd61c3842f37976ee4507ed1a4a3d",
      "git_blob": "35deffb3582a10ab46728d6300f7244e0d616687"
    },
    {
      "path": "tools/evidence_checks.py",
      "bytes": 3814,
      "sha256": "720a9f55e73e3af3467918efabf0db8b5ff85da8ab07c3efd115d8b1423bd3d7",
      "git_blob": "d1aa9de6214da6a1f14f801c7c588890444b6078"
    },
    {
      "path": "formal/HiaRegisterSafety.lean",
      "bytes": 4951,
      "sha256": "40f10041a8031f5f459d30229d42528b2f990d88c0035b5c6d31d76608f7b10a",
      "git_blob": "b76f2d94d9975dde2449a59d0829628ad1900435"
    },
    {
      "path": "formal/selected_u32_bias.core.hepta",
      "bytes": 1017,
      "sha256": "e06a4ecd471ce2381140b51e89a08d39eed9809cea9e84788b4a7dff57d0d377",
      "git_blob": "1e1e912cb6d4389771cf1881d96380a95edbd580"
    },
    {
      "path": "tools/qualify_hia_formal_inventory.py",
      "bytes": 13926,
      "sha256": "df33d10b4bba4ad1fc03026063d43092fb3bfc6ade7a6941f203d3eeb518e102",
      "git_blob": "d0311ac153686081a4b4591f11da2bfd07e3a619"
    },
    {
      "path": "tests/test_hia_selected_formal.py",
      "bytes": 5839,
      "sha256": "ff59e2917299009106662fa2c5ff1b4ef64bd5bd3500723bbd6820de89e6e246",
      "git_blob": "784cc2385558bc517ab732d1357e88ade8fe1906"
    }
  ],
  "fragment": {
    "bytes": 10082,
    "sha256": "715dc98923b712cd4c7f4c9967532aa4212859186dd2982c168b3bf47606b6b9",
    "git_blob": "e4fd1a4db19c3c261107a0d60c558a1b48383c0a"
  },
  "positive_theorems": [
    "HiaSelectedCore.run_append",
    "HiaSelectedCore.read_defined",
    "HiaSelectedCore.evaluate_total",
    "HiaSelectedCore.executeOne_total",
    "HiaSelectedCore.run_total",
    "HiaSelectedCore.execute_total",
    "HiaSelectedCore.read_append_existing",
    "HiaSelectedCore.dead_literal_preserves",
    "HiaSelectedSsaReflection.selected_certificate_checked",
    "HiaSelectedSsaReflection.selected_register_well_formed",
    "HiaSelectedSsaReflection.selected_register_correct",
    "HiaSelectedSsaReflection.selected_ssa_correct",
    "HiaSelectedSsaReflection.selected_semantics_agree",
    "HiaSelectedSsaReflection.selected_reflection",
    "HiaSelectedSsaReflection.selected_register_total",
    "HiaSelectedSsaReflection.wrong_operand_order_rejected",
    "HiaSelectedSsaReflection.wrong_output_slot_rejected",
    "HiaSelectedSsaReflection.wrong_return_register_rejected",
    "HiaSelectedSsaReflection.wrong_literal_rejected",
    "HiaSelectedSsaReflection.wrong_output_slot_program_unchanged",
    "HiaSelectedSsaReflection.wrong_output_slot_still_meets_specification",
    "HiaSelectedSsaReflection.wrong_return_register_still_meets_specification"
  ]
}''')

NAMESPACE = "HiaSelectedSsaReflection"
SELECTED = "formal/selected_u32_bias.core.hepta"
FRAGMENT = "HiaSelectedSsaReflection.lean"
BEGIN = "-- BEGIN FIXED SELECTED DATA\n"
END = "-- END FIXED SELECTED DATA"
MAX_INPUT_BYTES = 1 << 20
MAX_OUTPUT_BYTES = 1 << 20
CONTROL_CERTIFICATES = (
    ("wrong-operand-order", "wrongOperandOrder", "wrong_operand_order_accepted"),
    ("wrong-output-slot", "wrongOutputSlot", "wrong_output_slot_accepted"),
    ("wrong-return-register", "wrongReturnRegister", "wrong_return_register_accepted"),
    ("wrong-literal", "wrongLiteral", "wrong_literal_accepted"),
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode("ascii")
                                    + b"\0" + raw).hexdigest()}


def wire(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True,
                      allow_nan=False, indent=2).encode("ascii") + b"\n"


def identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def read_regular(path, cap):
    require(path.is_absolute() and path.resolve(strict=True) == path,
            "input path must be canonical")
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW
                         | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        before = os.fstat(descriptor)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and not before.st_mode & 0o022 and 0 <= before.st_size <= cap,
                "input file conditions differ")
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            raw = stream.read(cap + 1)
        require(len(raw) == before.st_size
                and identity(os.fstat(descriptor)) == identity(before)
                and identity(path.stat(follow_symlinks=False)) == identity(before),
                "input changed during read")
        return raw
    finally:
        os.close(descriptor)


def read_pinned(path, expected):
    raw = read_regular(path, MAX_INPUT_BYTES)
    require(pin(raw) == expected, "fixed input bytes differ")
    return raw


def source_snapshot(root):
    result = {}
    for row in PINS["required_source_rows"]:
        expected = {key: row[key] for key in ("bytes", "sha256", "git_blob")}
        result[row["path"]] = read_pinned(root / row["path"], expected)
    return result


def lean_name(value):
    # This exact selected input needs no escape or Unicode translation.
    require(type(value) is str and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value),
            "selected name requires a separate reviewed rendering")
    return '"' + value + '"'


def natural(value, maximum=130):
    require(type(value) is int and 0 <= value <= maximum,
            "mapping index or literal outside the selected rendering")
    return str(value)


def natural_list(values):
    require(type(values) is list and len(values) <= 2,
            "mapping operand vector differs")
    return "[" + ", ".join(natural(value) for value in values) + "]"


def rendered_emission(text):
    require(type(text) is str, "exported operation must be text")
    binary = re.fullmatch(r"\.(add|sub) ([0-9]+) ([0-9]+)", text)
    literal = re.fullmatch(r"\.literal \(BitVec\.ofNat 32 ([0-9]+)\)", text)
    if binary:
        result = "." + binary[1] + " " + natural(int(binary[2])) + " " + natural(int(binary[3]))
    elif literal:
        result = ".literal (BitVec.ofNat 32 " + natural(int(literal[1]), 2**32 - 1) + ")"
    else:
        raise ValueError("exported operation outside the selected rendering")
    require(result == text, "exported operation is not canonical")
    return result


def declarations(core, mapping):
    require(len(core["functions"]) == 1, "selected function count differs")
    function = core["functions"][0]
    block = function["blocks"][0]
    require(function["name"] == mapping["function"]
            and function["params"] == block["params"],
            "selected entry argument binding differs")
    parameters = [value["name"] for value in function["params"]]
    require(len(parameters) == 2 and len(mapping["instructions"]) == len(block["ops"]),
            "selected argument or instruction count differs")
    source_lines = []
    certificate_lines = []
    for operation, row in zip(block["ops"], mapping["instructions"], strict=True):
        require(wire(row["hia_operation"]) == wire(operation),
                "export mapping carries a different actual SSA operation")
        output = lean_name(operation["out"][0]["name"])
        if operation["op"] == "const":
            source = ".literal (BitVec.ofNat 32 " + natural(operation["attrs"]["value"], 2**32 - 1) + ")"
        else:
            require(operation["op"] in ("int.add.wrap", "int.sub.wrap"),
                    "selected opcode rendering differs")
            require(len(operation["args"]) == 2, "selected operand arity differs")
            tag = "add" if operation["op"] == "int.add.wrap" else "sub"
            source = "." + tag + " " + " ".join(lean_name(name) for name in operation["args"])
        source_lines.append("      { output := " + output + ", operation := " + source + " }")
        certificate_lines.append(
            "      { operationIndex := " + natural(row["operation_index"])
            + ", operandRegisters := " + natural_list(row["operand_registers"]) + ",\n"
            "        resultRegister := " + natural(row["result_register"])
            + ", emitted := " + rendered_emission(row["lean_operation"]) + " }")
    return (
        "def selectedSsa : SsaProgram :=\n"
        "  { parameters := [" + ", ".join(lean_name(name) for name in parameters) + "],\n"
        "    code := [\n" + ",\n".join(source_lines) + "\n    ],\n"
        "    result := " + lean_name(block["term"]["values"][0]) + " }\n\n"
        "def selectedCertificate : Certificate :=\n"
        "  { inputRegisters := " + natural_list(mapping["input_registers"]) + ",\n"
        "    rows := [\n" + ",\n".join(certificate_lines) + "\n    ],\n"
        "    resultRegister := " + natural(mapping["result_register"]) + " }\n")


def check_fragment(fragment):
    require(pin(fragment.encode("utf-8")) == PINS["fragment"],
            "reviewed fragment bytes differ")
    require(fragment.count(BEGIN) == 1 and fragment.count(END) == 1,
            "selected data markers differ")
    require(re.search(r"\b(?:sorry|admit|axiom|native_decide|unsafe|opaque|constant|"
                      r"initialize|builtin_initialize|run_elab|run_cmd|run_tac|run_meta|"
                      r"elab|macro|syntax|set_option|partial)\b|#|@\[\s*", fragment) is None,
            "unreviewed declaration or proof escape")
    names = re.findall(r"(?m)^theorem (\w+)", fragment)
    require([NAMESPACE + "." + name for name in names] == PINS["positive_theorems"][8:],
            "fragment theorem inventory differs")
    return fragment.split(BEGIN, 1)[1].split(END, 1)[0]


def input_files(sources, fragment, core, mapping):
    actual_data = declarations(core, mapping)
    require(actual_data == check_fragment(fragment),
            "actual Core/export mapping differs from the fixed Lean data")
    model = sources["formal/HiaSelectedCore.lean"].decode("utf-8")
    safety = sources["formal/HiaRegisterSafety.lean"].decode("utf-8")
    combined = model + "\n" + safety + "\n" + fragment + "\n"
    prints = "".join("#print axioms " + name + "\n" for name in PINS["positive_theorems"])
    files = {"positive.lean": (combined + prints).encode("utf-8")}
    controls = []
    for filename, certificate, assertion in CONTROL_CERTIFICATES:
        target = NAMESPACE + "." + assertion
        tail = (
            "\nnamespace " + NAMESPACE + "\n"
            "theorem " + assertion + " :\n"
            "    checkCertificate selectedSsa " + certificate + " = true := by\n"
            "  decide\n"
            "end " + NAMESPACE + "\n")
        files[filename + ".lean"] = (combined + tail + prints
                                    + "#print axioms " + target + "\n").encode("utf-8")
        controls.append({"file": filename + ".lean", "intended_rejected_theorem": target,
                         "expected_returncode": 1, "actual_returncode": None})
    require(sum(map(len, files.values())) <= MAX_OUTPUT_BYTES,
            "combined proof input byte bound")
    return files, controls


def write_new(path, raw):
    require(len(raw) <= MAX_OUTPUT_BYTES, "prepared file byte bound")
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                         | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def prepare(root, map_path, output, plan_path, approved_plan_sha256):
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode,
            "use an isolated bytecode-free Python process")
    root = root.resolve(strict=True)
    component = Path(__file__).resolve(strict=True).parent
    plan_raw = read_regular(plan_path, 16 << 10)
    require(hashlib.sha256(plan_raw).hexdigest() == approved_plan_sha256,
            "externally reviewed plan hash differs")
    plan = json.loads(plan_raw)
    expected = {
        "schema": "hia.audit.selected-ssa-reflection-preparation.v1",
        "enabled": True, "base_commit": PINS["base_commit"],
        "base_tree": PINS["base_tree"], "source_map": PINS["source_map"],
        "fragment": PINS["fragment"], "kernel_execution": False,
        "native_execution": False, "product_qualification": False,
    }
    require(wire(plan) == wire(expected), "closed preparation plan differs")
    map_raw = read_pinned(map_path, PINS["source_map"])
    inventory = json.loads(map_raw)
    require(inventory["file_count"] == 3394 and len(inventory["files"]) == 3394,
            "fixed source map count differs")
    rows = {row["path"]: row for row in inventory["files"]}
    require(len(rows) == 3394, "fixed source map paths not unique")
    for row in PINS["required_source_rows"]:
        require(all(rows[row["path"]][key] == row[key] for key in row),
                "required source map row differs")
    sources = source_snapshot(root)
    fragment_raw = read_pinned(component / FRAGMENT, PINS["fragment"])
    fragment = fragment_raw.decode("utf-8", errors="strict")
    require(not any(name == "hepta" or name.startswith("hepta.")
                    or name == "tools" or name.startswith("tools.") for name in sys.modules),
            "fresh product import namespace required")
    sys.path.insert(0, str(root))
    formal = importlib.import_module("tools.qualify_hia_selected_formal")
    require(Path(formal.__file__).resolve(strict=True)
            == root / "tools/qualify_hia_selected_formal.py",
            "selected exporter import path differs")
    # No qualify(), _run_lean(), execute_program() or optional native route.
    # This call preserves verify_core, explicit-Core and selected-profile guards.
    checked, original_register_export, mapping = formal.export_program(sources[SELECTED])
    core = checked.as_dict()
    files, controls = input_files(sources, fragment, core, mapping)
    files["source.core.hepta"] = sources[SELECTED]
    files["canonical.core.hepta"] = checked.canonical_bytes
    files["original-register-export.lean"] = original_register_export.encode("utf-8")
    files["instruction-map.json"] = wire(mapping)
    require(source_snapshot(root) == sources
            and read_pinned(component / FRAGMENT, PINS["fragment"]) == fragment_raw,
            "sources changed during preparation")
    require(output.is_absolute() and output.parent.resolve(strict=True) == output.parent
            and not os.path.lexists(output), "new canonical output directory required")
    output.mkdir(mode=0o700)
    for name, raw in files.items():
        write_new(output / name, raw)
    receipt = {
        "schema": "hia.audit.selected-ssa-reflection-prepared-inputs.v1",
        "status": "PREPARED_NOT_KERNEL_CHECKED",
        "base_source_reference": {"commit": PINS["base_commit"], "tree": PINS["base_tree"],
                                  "source_map": PINS["source_map"]},
        "source_identity_scope": "Exact required files; not a whole-checkout or Git HEAD observation",
        "source_files": {name: pin(raw) for name, raw in sources.items()},
        "fragment": PINS["fragment"], "plan": pin(plan_raw),
        "actual_core_sha256": checked.sha256,
        "files": {name: pin(raw) for name, raw in files.items()},
        "positive_theorems": PINS["positive_theorems"], "negative_controls": controls,
        "actual_kernel": None, "kernel_returncode": None, "kernel_checked": False,
        "python_exporter_refinement_proved": False, "python_verifier_soundness_proved": False,
        "generic_reflection_checker_soundness_proved": False,
        "llvm_or_native_refinement_proved": False, "whole_language_soundness_proved": False,
        "existing_formal_qualification_counts_changed": False,
    }
    require(source_snapshot(root) == sources, "sources changed while writing inputs")
    write_new(output / "prepared-inputs.json", wire(receipt))
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--source-map", required=True, type=Path)
    parser.add_argument("--output-directory", required=True, type=Path)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--approved-plan-sha256", required=True)
    args = parser.parse_args()
    try:
        receipt = prepare(args.source_root, args.source_map, args.output_directory,
                          args.plan, args.approved_plan_sha256)
    except Exception as error:
        print(json.dumps({"status": "PREPARATION_REJECTED",
                          "error_type": type(error).__name__, "kernel_checked": False}))
        return 1
    print(json.dumps({"status": receipt["status"], "kernel_checked": False,
                      "positive_theorems": len(receipt["positive_theorems"]),
                      "negative_controls": len(receipt["negative_controls"])}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
