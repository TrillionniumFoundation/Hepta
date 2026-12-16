"""Pure stdlib readback; no project import, subprocess or product execution."""
from pathlib import Path
import ast
import hashlib
import json
import time
import zipfile

BASE = Path(__file__).resolve().parent
SOURCE = BASE / "source"
OUT = BASE / "normal-catalog-and-controls-001"


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def read(path):
    return json.loads(path.read_bytes())


def function(raw, name):
    text = raw.decode()
    node = next(n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef) and n.name == name)
    return ast.get_source_segment(text, node)


def main():
    start = time.monotonic_ns()
    spec = read(BASE / "OBSERVATION_INPUTS.json")
    result = read(OUT / "RESULT.json")
    maps = {n: read(OUT / (n + ".json")) for n in
            ("BEFORE", "AFTER_GENERATE", "AFTER_CHECK", "AFTER_CONTROLS", "FINAL")}
    before, after = maps["BEFORE"], maps["AFTER_GENERATE"]
    assert len(before) == len(after) == 227 and set(before) == set(after) == set(spec["source_pins"])
    assert all(row["pin"] == spec["source_pins"][name] for name, row in before.items())
    assert after == maps["AFTER_CHECK"] == maps["AFTER_CONTROLS"] == maps["FINAL"]
    changes = sorted(p for p in before if before[p]["pin"] != after[p]["pin"])
    assert changes == sorted(spec["expected_catalogs"])
    assert all(before[p] == after[p] for p in before if p not in changes)
    for p in changes:
        raw = (OUT / "generated" / p).read_bytes()
        assert pin(raw) == after[p]["pin"] == spec["expected_catalogs"][p]
        assert raw == (SOURCE / p).read_bytes()
    assert result["success"] is True and result["tests"] == 11 and result["skips"] == 0
    assert result["final_physical_match"] is True and result["native_calls"] == 0
    assert [c["label"] for c in result["calls"]] == ["generate", "check", "controls"]
    for label, limit, call in zip(("generate", "check", "controls"), (120, 120, 180), result["calls"], strict=True):
        folder = OUT / label
        assert read(folder / "RESULT.json") == call
        owner_raw = (folder / "OWNER.json").read_bytes()
        request_raw = (folder / "OWNER.json.request.json").read_bytes()
        owner, request = json.loads(owner_raw), json.loads(request_raw)
        assert owner["status"] == "OWNED_PROCESS_COMPLETED" and owner["returncode"] == 0
        assert call["owner"]["supervisor_returncode"] == 0 and owner["timed_out"] is False
        assert owner["cleanup"]["complete"] and owner["cleanup"]["leader_reaped"]
        assert owner["cleanup"]["observed_echild"] and owner["cleanup"]["remaining_direct_children"] == []
        assert call["owner"]["receipt_sha256"] == pin(owner_raw)["sha256"]
        assert owner["request_sha256"] == pin(request_raw)["sha256"]
        assert request["command"] == call["command"] and request["qualification_seconds"] == limit
        assert request["cleanup_seconds"] == call["cleanup_seconds"] == 3
        assert request["env"] == {"PATH": "", "LC_ALL": "C"}
        assert all(pin((folder / (stream + ".bin")).read_bytes()) == call[stream] for stream in ("stdout", "stderr"))
        assert owner["implementation_sha256"] == before["tools/hia_selfhost_process_owner.py"]["pin"]["sha256"]
    stderr = (OUT / "controls" / "stderr.bin").read_text()
    assert "Ran 11 tests in " in stderr and stderr.rstrip().endswith("OK") and "skipped=" not in stderr
    old_cli = (SOURCE / "tools/hia_current_core_pipeline.py").read_bytes()
    new_cli = (SOURCE / "tools/hia_private_header_core_pipeline.py").read_bytes()
    old_fn, new_fn = function(old_cli, "compile_current"), function(new_cli, "compile_current")
    edits = read(BASE / "COMPILE_EDITS.json")
    restored = new_fn + "\n"
    for old, new in reversed(edits):
        if new == "":
            needle = "    files, selected = Files(), None\n"
            assert restored.count(needle) == 1
            restored = restored.replace(needle, old + needle, 1)
        else:
            assert restored.count(new) == 1
            restored = restored.replace(new, old, 1)
    assert restored == old_fn + "\n"
    profile = (SOURCE / "tools/hia_private_header_core_pipeline_native_profile.py").read_bytes()
    assignments = {n.targets[0].id: ast.literal_eval(n.value) for n in ast.parse(profile).body
                   if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
                   and n.targets[0].id in {"PREPARE_EDITS", "WORKER_EDITS"}}
    wrappers = {}
    for kind, old, new in (
        ("PREPARE_EDITS", "tools/hia_current_core_pipeline_native_prepare.py",
         "tools/hia_private_header_core_pipeline_native_prepare.py"),
        ("WORKER_EDITS", "tools/generate_hia_current_core_pipeline_worker_sources.py",
         "tools/generate_hia_private_header_core_worker_sources.py")):
        original, selected = (SOURCE / old).read_bytes(), (SOURCE / new).read_bytes()
        inverse = selected
        for a, b, count in reversed(assignments[kind]):
            a, b = a.encode(), b.encode()
            assert inverse.count(b) == count
            inverse = inverse.replace(b, a, count)
        assert inverse == original
        wrappers[new] = {"whole_inverse_equal": True, "original": pin(original), "selected": pin(selected)}
    files = {}
    for path in sorted(OUT.rglob("*")):
        if path.is_file():
            files[path.relative_to(OUT).as_posix()] = pin(path.read_bytes())
    manifest_raw = (json.dumps(files, indent=2, sort_keys=True) + "\n").encode()
    (BASE / "ARTIFACT_MANIFEST.json").write_bytes(manifest_raw)
    archive = BASE / "ORIGINALS.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for name in files:
            z.writestr(name, (OUT / name).read_bytes())
    with zipfile.ZipFile(archive) as z:
        assert len(z.infolist()) == len(files) and z.testzip() is None
        assert {i.filename: pin(z.read(i.filename)) for i in z.infolist()} == files
    record = {
        "status": "SOURCE_DATA_ORIGINAL_READBACK_PASS",
        "source_candidate": spec["source"], "generated_source": read(BASE / "GENERATED_SOURCE.json"),
        "whole_repository_executed": False, "observed_source_files": len(before),
        "original_artifact_members": len(files), "expanded_bytes": sum(v["bytes"] for v in files.values()),
        "original_zip": pin(archive.read_bytes()), "manifest": pin(manifest_raw),
        "normal_call_count": 3, "test_methods": 11, "skips": 0,
        "source_byte_changes": changes, "other_physical_sources_unchanged": len(before) - len(changes),
        "check_controls_final_maps_equal": True,
        "whole_compile_current_inverse": True, "compile_current_edits": len(edits),
        "whole_normal_wrapper_inverse": wrappers, "native_calls_in_observed_commands": 0,
        "ndu_constructor_executed": False, "normal_11_executed": False,
        "cold_qualified": False, "installed_fixture": False,
        "component_production_generated": False, "elapsed_ns": time.monotonic_ns() - start,
    }
    (BASE / "READBACK.json").write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")
    print(json.dumps(record, sort_keys=True))


if __name__ == "__main__":
    main()
