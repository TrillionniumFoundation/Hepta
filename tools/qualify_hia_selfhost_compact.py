"""Observe fresh compact-compiler fixed points without qualifying the old tree.

B0 uses the existing hosted seed boundary. B1/B2/B3 and the independently
source-mutated M1/M2/M3 execute actual preceding native compilers. The current
qualified compiler source stays untouched and must rebuild to its exact current
native image under the candidate. This is explicit component evidence only.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools import generate_hia_selfhost_compact as author
from tools import qualify_hia_selfhost as original

ORIGINAL_IMAGE = {"bytes": 646696,
                  "sha256": "cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03"}
EXTRA_INPUTS = ("tools/generate_hia_selfhost_compact.py", "tools/qualify_hia_selfhost_compact.py")


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def inputs():
    return {**original.source_manifest(),
            **{name: pin((ROOT / name).read_bytes())["sha256"] for name in EXTRA_INPUTS}}


def sample_observation(receipt, output_bytes, data):
    """The retained sample writes its low hash byte, preserving the suffix."""
    expected = original.hash_reference(data)
    written = bytes([expected & 255]) + b"\xa5" * 31
    return (receipt.get("status") == "returned" and receipt.get("abi_status") == 0
            and receipt.get("result_u64") == expected and receipt.get("core_u32") == expected
            and receipt.get("source_unchanged") is True
            and receipt.get("source_sha256") == pin(data)["sha256"]
            and receipt.get("input_sha256") == pin(data)["sha256"]
            and receipt.get("output_sha256") == pin(written)["sha256"]
            and receipt.get("forbidden_compiler_modules_loaded") == []
            and output_bytes == written)


def build_seed(output, source):
    """Construct B0 and record zero-result tail calls without a scalar assumption."""
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_native import emit_program_machine, compile_program_machine
    checked = assemble_program(source)
    machine = emit_program_machine(checked, foreign_buffer_exports=(("f0", original.CAPACITY),))
    path = Path(output) / "B0.so"
    receipt = compile_program_machine(machine, program=checked, output=path, linker="ld")
    document = checked.as_dict()
    receipt.update(source_sha256=pin(source)["sha256"], seed_only=True,
        source_structure={**author.structure(document),
            "backward_direct_calls": [
                {"caller": fn["name"], "callee": op["attrs"]["function"]}
                for fn in document["functions"] for block in fn["blocks"] for op in block["ops"]
                if op["op"] == "call" and int(op["attrs"]["function"][1:]) < int(fn["name"][1:])],
            "direct_tail_self_calls": [
                {"caller": fn["name"], "block": block["id"]}
                for fn in document["functions"] for block in fn["blocks"]
                if block["ops"] and block["ops"][-1]["op"] == "call"
                and block["ops"][-1]["attrs"]["function"] == fn["name"]
                and block["term"] == {"op": "ret", "values": [
                    out["name"] for out in block["ops"][-1]["out"]]}]},
        python={"path": str(Path(sys.executable).resolve()),
                "sha256": pin(Path(sys.executable).read_bytes())["sha256"],
                "version": sys.version, "isolated": bool(sys.flags.isolated),
                "no_site": bool(sys.flags.no_site)},
        scope="EXPLICIT_COMPACT_COMPILER_HOSTED_SEED", whole_cold_qualified=False,
        whole_native_delivery_qualified=False)
    receipt["loaded_seed_modules"] = {
        Path(module.__file__).resolve().relative_to(ROOT).as_posix():
            pin(Path(module.__file__).read_bytes())["sha256"]
        for name, module in tuple(sys.modules.items())
        if name == "hepta" or name.startswith("hepta.")}
    (Path(output) / "B0.receipt.json").write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    return path, receipt


def qualify(output):
    if not __debug__:
        raise ValueError("compact qualification requires enabled assertions")
    output = Path(output).absolute()
    if output.exists() or output.is_relative_to(ROOT):
        raise ValueError("use a new evidence directory outside the qualified source tree")
    captured = inputs()
    retained_source = (ROOT / author.SOURCE).read_bytes()
    candidate, source_report = author.source()
    changed = original.mutate_compiler(candidate)
    if pin(retained_source) != author.SOURCE_PIN or candidate == retained_source or changed == candidate:
        raise ValueError("candidate and retained compiler source domains differ")
    output.mkdir(mode=0o700)
    (output / "selfhost.hepta").write_bytes(candidate)
    (output / "modified-selfhost.hepta").write_bytes(changed)
    report = {"schema": "hepta.hia.compact-selfhost-component.v1", "passed": False,
        "scope": "EXPLICIT_COMPACT_COMPILER_COMPONENT", "source": source_report,
        "source_manifest": captured, "modified_source": pin(changed),
        "generations": [], "checks": {}, "python": sys.version,
        "capacity_increased": False, "original_source_modified": False,
        "historical_qualification_reused": False,
        "whole_cold_qualified": False, "whole_native_delivery_qualified": False}
    started = time.monotonic_ns()

    def save():
        pending = output / "report.pending.json"
        pending.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        pending.replace(output / "report.json")

    def unchanged():
        if ((ROOT / author.SOURCE).read_bytes() != retained_source or inputs() != captured
                or (output / "selfhost.hepta").read_bytes() != candidate
                or (output / "modified-selfhost.hepta").read_bytes() != changed):
            raise AssertionError("actual compact qualification source inputs changed")

    def stage(label, predecessor, source, *, first=False, fill=0):
        unchanged()
        image, receipt = original.compile_stage(output, label, predecessor, source,
            image_format="seed-shared" if first else "flat-x86-64", workspace_fill=fill)
        report["generations"].append({"label": label, "artifact": pin(image.read_bytes()),
                                      "native_compile_receipt": receipt})
        unchanged()
        save()
        print(json.dumps({"generation": label, **pin(image.read_bytes())}), flush=True)
        return image

    save()
    try:
        seed, receipt = build_seed(output, candidate)
        report["hosted_seed"] = receipt
        unchanged()
        first = stage("B1", seed, candidate, first=True)
        second = stage("B2", first, candidate)
        third = stage("B3", second, candidate, fill=0x5a)
        assert first.read_bytes() == second.read_bytes() == third.read_bytes()
        report["checks"]["B1_B2_B3_equal"] = True
        m1 = stage("M1", third, changed)
        m2 = stage("M2", m1, changed)
        m3 = stage("M3", m2, changed, fill=0xa5)
        assert m1.read_bytes() != m2.read_bytes() == m3.read_bytes() != third.read_bytes()
        report["checks"]["M1_differs_M2_M2_equals_M3_M3_differs_B3"] = True
        retained = stage("retained-current", third, retained_source)
        assert pin(retained.read_bytes()) == ORIGINAL_IMAGE
        report["checks"]["complete_current_compiler_rebuild_byte_identical"] = True
        sample = original.SAMPLE.read_bytes()
        old_leaf = stage("sample-current", retained, sample)
        new_leaf = stage("sample-compact", third, sample)
        assert old_leaf.read_bytes() == new_leaf.read_bytes()
        report["checks"]["current_sample_image_byte_identical"] = True
        for index, data in enumerate((b"", b"hello", bytes(range(256)))):
            receipt, output_bytes = original.invoke(output, "sample-run-" + str(index), new_leaf,
                data, capacity=32, output_initial=b"\xa5" * 32)
            assert sample_observation(receipt, output_bytes, data)
        report["checks"]["actual_sample_results_and_output_canaries"] = True
        unchanged()
        report.update(passed=True, source_inputs_unchanged=True, compiler=pin(third.read_bytes()))
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        report["elapsed_ns"] = time.monotonic_ns() - started
        save()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = qualify(args.output)
    print(json.dumps({"passed": report["passed"], "compiler": report["compiler"],
                      "checks": report["checks"]}, sort_keys=True))


if __name__ == "__main__":
    main()
