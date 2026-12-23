"""Finite AArch64 layout plans through the real object producer and target ISA.

Original scalar/resource/borrowed callers run canonically and under explicit
reversed block/function orders at all four admitted alignments. Clang compiles
only the independent C caller. QEMU and actual Linux AArch64 execution remain
distinct, with the original 45-second tool and 30-second target limits. An
optional pinned native HIA plan owner must succeed without the Python policy.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))
from tools.qualify_hia_aarch64_main import Gate
from hepta.hia_aarch64_machine_plan import SCHEMA, TARGET, SCALAR_ABI, BORROWED_ABI

EMIT_PLANNED_CHILD = r"""
import builtins,json,os,pathlib,subprocess,sys
from hashlib import sha256
original=builtins.__import__
def limited(name,*args,**kwargs):
    if any(part in name for part in ("llvm","hia_program_native","hia_machine_x64")):
        raise AssertionError("unselected producer import: "+name)
    return original(name,*args,**kwargs)
builtins.__import__=limited
def no_process(*args,**kwargs):raise AssertionError("external object producer launched")
subprocess.Popen=no_process
folder=pathlib.Path(sys.argv[1]);foreign=tuple(tuple(x) for x in json.loads(sys.argv[2]))
plan_raw=(folder/"plan.json").read_bytes();plan=json.loads(plan_raw)
manifest_path,manifest_sha=sys.argv[3:5]
if any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") and v for k,v in os.environ.items()):
    raise AssertionError("unselected ambient native helper")
owner=None
if manifest_path and plan is not None:
    manifest=pathlib.Path(manifest_path);raw=manifest.read_bytes()
    if sha256(raw).hexdigest()!=manifest_sha:raise AssertionError("selected plan manifest changed")
    os.environ["HEPTA_HIA_MACHINE_PLAN_MANIFEST"]=manifest_path
    from hepta import hia_aarch64_machine_plan as plans
    def no_reference(*args,**kwargs):raise AssertionError("Python plan policy entered")
    plans._reference_validate_aarch64_plan=no_reference
    from hepta.hia_machine_plan import _selected_owner
    owner=_selected_owner()._observation_identity()
    if owner["manifest_sha256"]!=manifest_sha:raise AssertionError("native plan owner differs")
from hepta.hia_program import verify_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
raw=(folder/"core.json").read_bytes();checked=verify_program(raw)
image=emit_program_aarch64_direct(checked,machine_plan=plan,foreign_buffer_exports=foreign)
if any("llvm" in name for name in sys.modules):raise AssertionError("unselected LLVM import")
if (folder/"core.json").read_bytes()!=raw or (folder/"plan.json").read_bytes()!=plan_raw:
    raise AssertionError("original source or plan changed during emission")
if owner is not None and sha256(manifest.read_bytes()).hexdigest()!=manifest_sha:
    raise AssertionError("native owner manifest changed during emission")
(folder/"core.o").write_bytes(image.object_bytes)
record={"profile":image.profile,"target":image.target,"core_sha256":image.core_sha256,
 "input_sha256":image.input_sha256,"supplied_core_sha256":sha256(raw).hexdigest(),
 "object_sha256":image.sha256,"object_bytes":len(image.object_bytes),
 "text_sha256":sha256(image.text_bytes).hexdigest(),"text_bytes":len(image.text_bytes),
 "machine_plan_sha256":image.machine_plan_sha256,
 "implementation_sha256":image.implementation_sha256,"source_identity":dict(image.source_identity),
 "source_identity_scope":image.source_identity_scope,"exports":image.exports,
 "foreign_buffer_exports":foreign,"external_object_compiler_or_assembler":False,
 "native_plan_owner":owner,"reference_plan_policy_forbidden":owner is not None}
(folder/"object.json").write_text(json.dumps(record,sort_keys=True,indent=2)+"\n")
"""


class LayoutGate(Gate):
    def __init__(self, output, clang, linker, qemu, execution="qemu", *,
                 native_plan_manifest=None, native_plan_manifest_sha256=None):
        if bool(native_plan_manifest) != bool(native_plan_manifest_sha256):
            raise ValueError("native plan manifest and digest must be supplied together")
        if any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") and v
               for k, v in os.environ.items()):
            raise ValueError("layout gate requires explicit, not ambient, native plan selection")
        self.manifest = None
        self.manifest_sha256 = native_plan_manifest_sha256
        if native_plan_manifest:
            self.manifest = Path(native_plan_manifest).resolve(strict=True)
            raw = self.manifest.read_bytes()
            if len(raw) > 16384 or sha256(raw).hexdigest() != native_plan_manifest_sha256:
                raise ValueError("native plan manifest digest differs")
        super().__init__(output, clang, linker, qemu, execution=execution)
        self.report.update(
            schema="hepta.hia.aarch64-layout-plan-finite.v1",
            machine_plan_schema=SCHEMA, native_plan_owner_required=self.manifest is not None,
            native_plan_manifest_sha256=self.manifest_sha256,
            original_tool_seconds=45, original_target_seconds=30,
            choices=["block_order", "function_order", "function_alignment"],
            alignments=[4, 16, 32, 64], register_or_instruction_choice_qualified=False,
            qemu_is_not_physical_device_evidence=True, timing_profitability_claimed=False)
        self.save()

    def compile_execute(self, name, document, caller, expected_lines, foreign=()):
        from hepta.hia_program import verify_program
        from tools.hia_aarch64_main_fixtures import LINKER_SCRIPT
        checked = verify_program(document)
        canonical = checked.as_dict()
        declared = sorted(set(re.findall(
            r"\bextern\s+[^;]*?\b([A-Za-z_][A-Za-z_0-9]*)\s*\(", caller)))
        if not declared or caller.count("static int smoke(void) {") != 1:
            raise ValueError("original independent caller declarations differ")
        first_object = None
        for alignment in (None, 4, 16, 32, 64):
            variant = "canonical" if alignment is None else "reverse-align-" + str(alignment)
            label = name + "-" + variant
            folder = self.output / label
            folder.mkdir()
            plan = None if alignment is None else {
                "schema": SCHEMA, "core_sha256": checked.sha256, "target": TARGET,
                "abi": BORROWED_ABI if foreign else SCALAR_ABI,
                "function_order": [fn["name"] for fn in reversed(canonical["functions"])],
                "block_order": {fn["name"]: [b["id"] for b in reversed(fn["blocks"])]
                                for fn in canonical["functions"]},
                "function_alignment": alignment}
            boundary = 4 if alignment is None else alignment
            observations = []
            for i, symbol in enumerate(declared):
                observations += [
                    "    volatile hepta_size actual_entry_" + str(i) + " = (hepta_size)&" + symbol + ";",
                    "    if (actual_entry_" + str(i) + " % " + str(boundary) + ") return 44;"]
            observed_caller = caller.replace("static int smoke(void) {",
                "static int smoke(void) {\n" + "\n".join(observations), 1)
            (folder / "core.json").write_text(json.dumps(document, sort_keys=True, separators=(",", ":")) + "\n")
            (folder / "plan.json").write_text(json.dumps(plan, sort_keys=True, separators=(",", ":")) + "\n")
            (folder / "caller.c").write_text(observed_caller)
            (folder / "link.ld").write_text(LINKER_SCRIPT)
            if self.manifest and sha256(self.manifest.read_bytes()).hexdigest() != self.manifest_sha256:
                raise ValueError("native plan manifest changed before emission")
            self.run("emit-" + label, [sys.executable, "-B", "-c", EMIT_PLANNED_CHILD,
                str(folder), json.dumps(foreign), str(self.manifest) if self.manifest else "",
                self.manifest_sha256 or ""])
            metadata = json.loads((folder / "object.json").read_bytes())
            actual_object = (folder / "core.o").read_bytes()
            if sha256(actual_object).hexdigest() != metadata["object_sha256"]:
                raise ValueError("emitted object identity changed")
            expected_plan = None if plan is None else sha256(
                json.dumps(plan, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
            if (metadata["core_sha256"] != checked.sha256 or metadata["target"] != TARGET
                    or metadata["machine_plan_sha256"] != expected_plan
                    or not set(declared) <= set(metadata["exports"])):
                raise ValueError("actual Core, target, plan or caller ABI binding differs")
            if self.manifest and plan is not None:
                if (metadata["native_plan_owner"]["manifest_sha256"] != self.manifest_sha256
                        or metadata["reference_plan_policy_forbidden"] is not True):
                    raise ValueError("actual native plan owner was not consumed")
            if alignment is None:
                first_object = actual_object
            elif actual_object == first_object:
                raise ValueError("explicit reverse layout did not change the actual object")
            self.run("caller-" + label, [self.clang, "--target=" + TARGET, "-x", "c", "-std=c11",
                "-ffreestanding", "-nostdinc", "-fno-builtin", "-fno-stack-protector", "-fno-pie",
                "-fno-asynchronous-unwind-tables", "-fno-unwind-tables", "-O2", "-Wall", "-Wextra", "-Werror",
                "-c", str(folder / "caller.c"), "-o", str(folder / "caller.o")])
            self.run("link-" + label, [self.linker, "-m", "aarch64linux", "-static", "-z", "noexecstack",
                "-T", str(folder / "link.ld"), str(folder / "core.o"), str(folder / "caller.o"),
                "-o", str(folder / "program.elf")])
            final = folder / "program.elf"
            final_digest = sha256(final.read_bytes()).hexdigest()
            result = self.run(self.execution + "-" + label, self.target_command(final), timeout=30)
            if result.stderr or result.stdout.splitlines() != expected_lines:
                raise ValueError("actual AArch64 trace or resource counts differ: " + label)
            if (sha256(final.read_bytes()).hexdigest() != final_digest
                    or (folder / "core.o").read_bytes() != actual_object):
                raise ValueError("actual linked or original object bytes changed")
            self.report["scenarios"].append({
                "name": label, "source_scenario": name, "variant": variant, "passed": True,
                "execution": "qemu-aarch64 Linux user emulation" if self.execution == "qemu"
                             else "native Linux AArch64 runner; direct ELF invocation",
                "case_count": len(expected_lines) - 1, "object": metadata,
                "caller_sha256": sha256(observed_caller.encode()).hexdigest(),
                "original_caller_sha256": sha256(caller.encode()).hexdigest(),
                "runtime_entry_alignment_checked": declared, "runtime_entry_alignment": boundary,
                "final_elf_sha256": final_digest, "final_elf_stable_before_after": True,
                "observed_lines": result.stdout.splitlines()})
            self.save()

    def execute(self):
        self.report["tools"] = {}
        for label, path in (("clang", self.clang), ("linker", self.linker), ("qemu", self.qemu)):
            if path is None:
                continue
            version = self.run("version-" + label, [path, "--version"])
            self.report["tools"][label] = {
                "path": path, "sha256": sha256(Path(path).read_bytes()).hexdigest(),
                "version": version.stdout.splitlines()[0]}
        self.scenarios()
        self.borrowed()
        rows = self.report["scenarios"]
        expected = {"scalar-abi-single", "scalar-abi-multi", "scalar-arithmetic-and-ownership",
                    "recursive-chain-eight-slot", "returned-loans-eight-slot", "live-borrowed-bytes"}
        variants = {"canonical", "reverse-align-4", "reverse-align-16", "reverse-align-32", "reverse-align-64"}
        if len(rows) != 30 or {(r["source_scenario"], r["variant"]) for r in rows} != {
                (name, variant) for name in expected for variant in variants}:
            raise ValueError("complete original scenario/explicit-plan matrix differs")
        if self.manifest and sha256(self.manifest.read_bytes()).hexdigest() != self.manifest_sha256:
            raise ValueError("native plan manifest changed during qualification")
        self.report.update(
            passed=True, emulated_execution=self.execution == "qemu",
            native_runner_execution=self.execution == "native",
            case_count=sum(row["case_count"] for row in rows),
            canonical_objects=6, explicit_plan_objects=24,
            native_plan_owner_emissions=sum(row["object"]["native_plan_owner"] is not None for row in rows),
            qualifier_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
            original_fixture_sha256=sha256((ROOT / "tools/hia_aarch64_main_fixtures.py").read_bytes()).hexdigest())
        self.save()
        return self.report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    parser.add_argument("--clang", default="clang")
    parser.add_argument("--linker", default="ld.lld")
    parser.add_argument("--qemu", default="qemu-aarch64")
    parser.add_argument("--execution", choices=("qemu", "native"), default="qemu")
    parser.add_argument("--native-plan-manifest")
    parser.add_argument("--native-plan-manifest-sha256")
    args = parser.parse_args()
    gate = LayoutGate(args.output, args.clang, args.linker, args.qemu, execution=args.execution,
        native_plan_manifest=args.native_plan_manifest,
        native_plan_manifest_sha256=args.native_plan_manifest_sha256)
    try:
        report = gate.execute()
    except BaseException:
        gate.report["error"] = traceback.format_exc()
        gate.save()
        raise
    print(json.dumps({key: report[key] for key in (
        "passed", "case_count", "canonical_objects", "explicit_plan_objects",
        "native_plan_owner_emissions", "execution_mode", "native_runner_execution",
        "physical_device_execution", "timing_profitability_claimed")}))


if __name__ == "__main__":
    main()
