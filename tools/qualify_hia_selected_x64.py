"""Connect selected named Core to the linked x86-64 arithmetic body in Lean.

The ELF binding, ABI, memory and wrapper checks are separate Safe Core SMT
obligations. No binary is loaded and no execution authority is granted.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools import qualify_hia_selected_main_translation as named
from tools.qualify_hia_selected_main_translation import pin, read, require, write_json
from hepta.hia_program import verify_program
from hepta.hia_program_native import compile_program_machine, emit_program_machine
from hepta.hia_safe_core import ARTIFACT_OBLIGATIONS, validate_safe_core_artifact
from hepta.hia_safe_core_elf import bind_final_artifact

SCHEMA = "hepta.hia.selected-x64-body.v1"
MODEL = "formal/selected/HiaSelectedX64.lean"
MODEL_SHA256 = "5759155d792538aea26801bb2cf75cc39ebb00e10a3a5b62981d6c7f13e301ce"
THEOREMS = tuple("HiaSelectedX64." + n for n in (
    "normalize", "add32", "sub32", "alu_refines", "dispatch_refines",
    "bytes_refine_named", "linked_body_decodes", "linked_body_refines"))
SOURCES = named.SOURCE_FILES + (MODEL, "tools/qualify_hia_selected_x64.py",
                                "hepta/hia_program_native.py", "hepta/hia_safe_core.py",
                                "hepta/hia_safe_core_elf.py")
LIMITS = (
    "Lean models the data result of the straight-line internal body through RET. "
    "Argument slots start with zero-extended u32 words and the frame is private.",
    "JSON projection, ELF extraction, the host, proof tools and the correspondence "
    "between modeled instruction groups and physical hardware remain trusted.",
    "The SysV wrapper, stack and memory checks belong to the independent Safe Core "
    "Python/Z3 model. No kernel proof of those checks or the full ISA is claimed.",
)


def proof_model():
    raw = read(ROOT / MODEL)
    require(sha256(raw).hexdigest() == MODEL_SHA256, "unreviewed x64 model")
    return raw.decode("utf-8")


def linked_body(obj, final, export, validation):
    """Use checked call and symbol coordinates, never a byte-pattern RET scan."""
    image = bind_final_artifact(obj, final, export)
    require(image["binding"] == validation["image_binding"], "SMT image binding differs")
    require(validation["ok"] is True and validation["complete"] is True and
            tuple((r["name"], r["result"]) for r in validation["obligations"]) ==
            ARTIFACT_OBLIGATIONS, "incomplete final-image obligations")
    text, entry = image["text"], image["entry"]
    abort, = (at for at, target in image["calls"].items() if target == "abort")
    internal, = (at for at, target in image["calls"].items() if target == 0)
    require(0 < abort and abort + 7 == entry and entry < internal and
            text[abort + 5:entry] == b"\x0f\x0b", "expected body, abort/UD2 and wrapper")
    return text[:abort]


def certificate(source_certificate, model, body):
    require(type(body) is bytes and 0 < len(body) <= 1024, "invalid body extent or type")
    # Only decimal byte literals from an immutable capture enter the Lean text.
    suffix = """
namespace HiaSelectedX64
open HiaSelectedCore HiaNamedSelectedCore HiaNamedSelectedBinding

def linkedBody : Bytes := """ + str(list(body)) + """

set_option maxRecDepth 8192 in
set_option maxHeartbeats 2000000 in
theorem linked_body_decodes :
    decode selectedProgram.code.length linkedBody =
      some (selectedProgram.code.map lower, selectedProgram.result) := by
  rfl

theorem linked_body_refines (x y : Word) :
    ∃ v, executeNamed actualNamedSource x y = some v ∧
      executeBytes selectedProgram.code.length linkedBody x y = some (wide v) :=
  bytes_refine_named actualNamedSource selectedProgram linkedBody
    bound_export_accepted linked_body_decodes x y
end HiaSelectedX64
"""
    prints = "".join("#print axioms " + name + "\n" for name in THEOREMS)
    return source_certificate + b"\n" + (model + suffix + prints).encode("utf-8")


def build_subject(raw, folder, models):
    files = named.prepare_export(raw, models)
    checked = verify_program(raw)
    require(files["canonical.core.json"] == checked.canonical_bytes, "Core binding differs")
    machine = emit_program_machine(checked)
    obj = machine.object_bytes
    image = folder / "candidate.so"
    compile_program_machine(machine, program=checked, output=image, linker="ld")
    final = read(image)
    validation = validate_safe_core_artifact(checked, obj, final, query_directory=folder / "queries")
    require(validation["core_sha256"] == checked.sha256, "SMT Core binding differs")
    export = checked.as_dict()["functions"][0]["name"]
    body = linked_body(obj, final, export, validation)
    files["named.lean"] = files.pop("input.lean")
    files.update({"candidate.o": obj, "candidate.so": final, "body.bin": body,
                  "validation.json": named.encoded(validation)})
    return files


def check_mismatch(executable, folder, names, original):
    """A changed valid body paired with the original source must fail at decode."""
    result = named.run_lean(executable, folder)
    require(result["returncode"] == 1 and not result["timeout"] and
            result["within_stream_bound"] and "exception" not in result,
            "unexpected mismatch process outcome")
    log = (read(folder / "stdout") + read(folder / "stderr")).decode("utf-8")
    text = read(folder / "input.lean").decode("utf-8")
    at = text.index("  rfl\n", text.index("theorem linked_body_decodes :"))
    line = text[:at].count("\n") + 1
    diagnostic = f"{folder / 'input.lean'}:{line}:2: error: tactic 'rfl' failed"
    require(log.count("error:") == 1 and diagnostic in log, "failure outside byte binding")
    axioms = named.dependencies(log, names, original=original)
    return {"process": result, "axioms": axioms, "failed_at": "linked_body_decodes"}


def qualify(lean, output_directory, core_path=named.SELECTED):
    models, source_names = named.proof_sources()
    names = source_names + THEOREMS
    executable = Path(lean).resolve(strict=True)
    lock = named.read_json(ROOT / "formal/toolchain-lock.json")
    require(named.identity(executable)["sha256"] == lock["lean_binary_sha256"],
            "Lean differs from the locked binary")
    folder = Path(output_directory).absolute()
    folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    report = {"schema": SCHEMA, "ok": False, "subjects": {}, "limits": LIMITS,
              "native_execution_performed": False, "whole_language_soundness_proved": False,
              "execution_authorized": False, "kernel_checked_full_isa": False}
    try:
        support = named.support_paths()
        report["sources"] = named.snapshot(ROOT, SOURCES)
        report["support"] = named.snapshot(executable.parent.parent, support)
        require(not report["sources"]["errors"] and not report["support"]["errors"],
                "incomplete source or proof support observation")
        model = proof_model()
        raw = read(core_path)
        inputs = (("original", raw), ("changed_source", named.changed_source(raw)))
        prepared = {}
        for label, source in inputs:
            path = folder / label
            path.mkdir()
            files = build_subject(source, path, models)
            files["input.lean"] = certificate(files["named.lean"], model, files["body.bin"])
            for name, data in files.items():
                if name != "candidate.so":
                    (path / name).write_bytes(data)
            named.run_lean(executable, path)
            process = named.check_kernel(path, names, executable)
            require(all(read(path / name) == data for name, data in files.items()),
                    "retained proof inputs differ")
            report["subjects"][label] = {
                "files": {name: pin(data) for name, data in files.items()}, **process}
            prepared[label] = files

        matching = prepared["original"]
        changed = prepared["changed_source"]["body.bin"]
        require(matching["body.bin"] != changed, "positive bodies must differ")
        path = folder / "crossed"
        path.mkdir()
        control = certificate(matching["named.lean"], model, changed)
        (path / "input.lean").write_bytes(control)
        report["negative"] = check_mismatch(
            executable, path, names, report["subjects"]["original"]["axioms"])
        require(read(path / "input.lean") == control, "crossed control changed")
        require(report["sources"] == named.snapshot(ROOT, SOURCES) and
                report["support"] == named.snapshot(executable.parent.parent, support),
                "checker sources or support changed")
        report["ok"] = True
    except Exception as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        write_json(folder / "qualification.json", report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", required=True)
    parser.add_argument("--output-directory", required=True)
    parser.add_argument("--core", default=named.SELECTED)
    args = parser.parse_args()
    result = qualify(args.lean, args.output_directory, args.core)
    print(json.dumps({"schema": SCHEMA, "ok": result["ok"], "subjects": len(result["subjects"]),
                      "failed_control": result["negative"]["failed_at"]}))
