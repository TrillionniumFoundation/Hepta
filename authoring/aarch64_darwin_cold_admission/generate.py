"""Serialize the bounded HIA Darwin construction-receipt admission program.

Python is a development author and observer only. All admission decisions,
duration arithmetic, identity relations and both SHA-256 computations run in
the emitted HIA program.
"""
from pathlib import Path
import argparse
import ast
import copy
import hashlib
import json
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from authoring.aarch64_darwin_executable.generate import document
from hepta.hia_agent_assembly import render_assembly

LEAF_DEFINITION = {"bytes": 185815, "sha256": "b00b22eecf791d2c3d45926bb6cec4e9c5a6215307216af56ffc390a85939109"}
BINDINGS = {
    "compiler": {"bytes": 1007372, "sha256": "4c02977a5778e25c2c51d0aee2896de28c16ff9c6cee38b7b6ff1d0f10afb11d"},
    "source": {"bytes": 476671, "sha256": "8f90cb35bcf26c8fe11350ea10d81e3eeaaac6c9ff1449264cbfdc85386ed1d2"},
    "packer": {"bytes": 115724, "sha256": "b7cdb233bade7eff12ebc30c010fc3e4cb6f332300edf8025b3c5d69d0b7f2c5"},
    "flat": {"bytes": 975332, "sha256": "9b2efd51c4d7806110d228550d9e63837108f836efe822b86ba7531caf841339"},
    "wire": {"bytes": 975364, "sha256": "12174e2e555743e2e9933985fefa0bab3c1dbcc559013410dae6a1ef62db9ca5"},
}
FIXTURES = {
    "positive.request": {"bytes": 224, "sha256": "d49cf1310bd4fa2f346e8bde13b849a5c8ceea8035c399e5053568a189ce526f"},
    "positive.trace": {"bytes": 3968, "sha256": "cc3057d2bff23f969a1092ee9bf117b19d465a004323480bf347550311428b44"},
}

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()

def sha_source():
    raw = (ROOT / "authoring/aarch64_darwin_leaf_owner/definition.json").read_bytes()
    assert pin(raw) == LEAF_DEFINITION
    original_text = json.loads(raw)["sha_relation"]["derived_complete_source"]
    original = ast.parse(original_text)
    derived = copy.deepcopy(original)
    changes = []
    def walk(node, path):
        if isinstance(node, ast.Constant) and node.value in (3145728, 3146816):
            before = node.value
            node.value = {3145728: 0, 3146816: 1088}[before]
            changes.append({"path": path, "before": before, "after": node.value})
        for field, value in ast.iter_fields(node):
            if isinstance(value, ast.AST):
                walk(value, path + [field])
            elif isinstance(value, list):
                for i, item in enumerate(value):
                    if isinstance(item, ast.AST):
                        walk(item, path + [field, i])
    walk(derived, [])
    assert changes and {c["before"] for c in changes} == {3145728, 3146816}
    restored = copy.deepcopy(derived)
    for change in reversed(changes):
        node = restored
        for part in change["path"]:
            node = node[part] if isinstance(part, int) else getattr(node, part)
        assert node.value == change["after"]
        node.value = change["before"]
    assert ast.dump(restored, include_attributes=False) == ast.dump(original, include_attributes=False)
    text = ast.unparse(derived) + "\n"
    return text, {
        "predecessor_definition": LEAF_DEFINITION,
        "original_complete_source": original_text,
        "derived_complete_source": text,
        "constant_relocations": changes,
        "complete_original_ast_inverse_exact": True,
        "complete_hash_rounds_schedule_and_padding_retained": True,
        "scratch_offset": 0,
        "scratch_bytes": 1088,
        "request_digest_offset": 1088,
        "trace_digest_offset": 1120,
        "input_copy_offset": 2048,
        "input_copy_maximum_bytes": 3968,
        "entry_workspace_minimum": 8192,
    }

def source_program():
    template = (HERE / "admission.author.py").read_text()
    source = template
    for name, value in {
        "MAGIC_ADMISSION": b"HIDCAD01",
        "MAGIC_REQUEST": b"HIDCBU01",
        "MAGIC_SUMMARY": b"HIDCBR01",
        "MAGIC_BIRTH": b"HIDCEV01",
        "MAGIC_LEAF": b"HIDCOR01",
    }.items():
        assert re.search(r"\b" + name + r"\b", source)
        source = re.sub(r"\b" + name + r"\b", str(int.from_bytes(value, "little")), source)
    for name, bound in BINDINGS.items():
        words = struct.unpack("<4Q", bytes.fromhex(bound["sha256"]))
        source += "\ndef " + name + "_digest(s:readbuf, at:u64) -> u64:\n"
        source += "    if " + " or ".join(
            "uint(s, at + %d) != %d" % (i * 8, word) for i, word in enumerate(words)
        ) + ":\n        return 0\n    return 1\n"
    sha, relation = sha_source()
    source += "\n" + sha
    assert len({node.name for node in ast.parse(source).body}) == len(ast.parse(source).body)
    return source, relation

def generate():
    for name, wanted in FIXTURES.items():
        assert pin((HERE / "fixtures" / name).read_bytes()) == wanted
    cold_raw = (ROOT / "authoring/aarch64_darwin_cold_construction/definition.json").read_bytes()
    cold = json.loads(cold_raw)
    assert cold["bound_seed_compiler"] == BINDINGS["compiler"]
    assert cold["bound_compiler_source"] == BINDINGS["source"]
    assert cold["bound_profile3_packer"] == BINDINGS["packer"]
    assert cold["expected_fixedpoint_flat"] == BINDINGS["flat"]
    owner = (ROOT / "examples/hia_bootstrap/darwin_cold_construction_owner.hepta").read_bytes()
    assert pin(owner) == cold["native_source"]
    assert cold["stage_work_seconds"] == [20, 15, 20, 15, 20, 15]
    assert cold["whole_work_seconds"] == 180 and cold["cleanup_seconds"] == 3
    source, relation = source_program()
    value = document(source)
    value["module"] = "darwin_cold_construction_admit"
    assembly = render_assembly(value).encode()
    counts = {
        "functions": len(value["functions"]),
        "blocks": sum(len(f["blocks"]) for f in value["functions"]),
        "operations": sum(len(b["ops"]) for f in value["functions"] for b in f["blocks"]),
    }
    assert counts["functions"] <= 128 and counts["blocks"] <= 1536 and counts["operations"] <= 8192
    assert len(assembly) <= 1048576
    report = {
        "schema": "hepta.hia.darwin-construction-receipt-admission-source.v1",
        "author": pin((HERE / "admission.author.py").read_bytes()),
        "source": pin(assembly),
        "authored_complete_source": source,
        "counts": counts,
        "sha_relation": relation,
        "producer_source_head": "9095ba6b65ac784d676672b893ffa9ff1533d978",
        "producer_evidence_head": "32f8febf4011c81800552f0da5f33866e066294d",
        "producer_definition": pin(cold_raw),
        "producer_hia_source": pin(owner),
        "bound_profile": BINDINGS,
        "fixtures": FIXTURES,
        "input": {"bytes": 4224, "prior_trace_sha256_offset": 0, "request_offset": 32, "trace_offset": 256},
        "output": {"bytes": 128, "magic": "HIDCAD01", "request_sha256_offset": 64, "trace_sha256_offset": 96},
        "workspace_bytes": 8192,
        "scope": "Admission of a prior-digest-bound success receipt for this exact six-stage Darwin construction profile.",
        "caller_must_supply_trusted_prior_trace_digest": True,
        "receipt_data_proves_os_execution": False,
        "producer_after_summary_fsync_clock_recoverable_from_receipt": False,
        "native_admission_qualified": False,
        "current_compiler_is_explicit_seed": True,
        "target_independent_preseed_claimed": False,
        "full_darwin_cold_qualified": False,
        "installation_qualified": False,
        "arbitrary_descendant_adoption_claimed": False,
        "whole_native_delivery_qualified": False,
    }
    return assembly, report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    assembly, report = generate()
    expected = ROOT / "examples/hia_bootstrap/darwin_cold_construction_admit.hepta"
    definition = HERE / "definition.json"
    raw = canonical(report)
    if args.check:
        assert expected.read_bytes() == assembly
        assert definition.read_bytes() == raw
    else:
        if args.output is None:
            parser.error("--output is required when emitting new files")
        args.output.mkdir()
        with expected.open("xb") as stream:
            stream.write(assembly)
        with definition.open("xb") as stream:
            stream.write(raw)
        (args.output / "REPORT.json").write_bytes(raw)
    print(json.dumps({"status": "PASS", "source": pin(assembly), "counts": report["counts"]}, sort_keys=True), flush=True)

if __name__ == "__main__":
    main()
