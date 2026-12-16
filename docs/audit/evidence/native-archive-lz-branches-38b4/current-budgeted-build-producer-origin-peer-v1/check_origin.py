"""Static/data peer of fixed recovered compiler-producer relations; execute no project code."""
from pathlib import Path
import ast
import hashlib
import json
import re
import stat
import struct

HERE = Path(__file__).resolve().parent
PINS = {
    "INPUTS.json": "5f1f6a826dedd990c929bcd54dc089014feecf3b",
    "COMPONENT_ORIGIN.diff": "7dfdec80cd2322d4d8edbc9df9e5b1cebc845226",
    "observe_build.py": "46073b1f9073a779f0cd96dd41e9dc3e9fa23718",
    "old-observe_build.py": "5aa96dec60d6991965798e5015e9b0ace5418826",
    "component_phase.py": "9e2313d62a033815c7d9e7f2e3775a8a81e0fd15",
    "old-component_phase.py": "0f2ce076edb8f90e85eb952507cc060faebfbc5f",
    "observation_io.py": "e05f32426fd720e2141bb1f918d1bfe2aa29ed3e",
    "initial-RESULT.json": "5ac3b1e31cdbb35f46fbfe4617e8f8c3d3d45262",
    "div-assembly-RESULT.json": "45c6c2f4388a84504ffe228ad61a2c772b76c868",
    "div-continuation-RESULT.json": "89d1782b56a8f016284024a3ac6cd9d650342eed",
}


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def fixed(name):
    raw = (HERE / name).read_bytes()
    assert pin(raw)["git_blob"] == PINS[name], name
    return raw


def read_bound(path, row):
    path = Path(path)
    s = path.lstat()
    assert stat.S_ISREG(s.st_mode) and s.st_nlink == 1
    raw = path.read_bytes()
    assert path.lstat() == s and len(raw) == s.st_size
    assert pin(raw) == {k: row[k] for k in ("bytes", "sha256", "git_blob")}, str(path)
    if "mode" in row:
        assert stat.S_IMODE(s.st_mode) == row["mode"], str(path)
    return raw


def parse_diff(raw):
    lines, files, current, i = raw.decode().splitlines(keepends=True), [], None, 0
    while i < len(lines):
        if lines[i].startswith("--- "):
            assert lines[i+1].startswith("+++ ")
            current = {"old": lines[i][4:].strip(), "new": lines[i+1][4:].strip(), "hunks": []}
            files.append(current)
            i += 2
        elif lines[i].startswith("@@ "):
            m = re.match(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", lines[i])
            assert m and current is not None
            oldstart, oldcount, newstart, newcount = int(m[1]), int(m[2] or 1), int(m[3]), int(m[4] or 1)
            records, seenold, seennew = [], 0, 0
            i += 1
            while seenold < oldcount or seennew < newcount:
                line = lines[i]
                assert line[:1] in (" ", "-", "+")
                records.append(line)
                seenold += line[:1] in (" ", "-")
                seennew += line[:1] in (" ", "+")
                i += 1
            assert (seenold, seennew) == (oldcount, newcount)
            current["hunks"].append((oldstart, newstart, records))
        else:
            assert not lines[i].strip()
            i += 1
    assert len(files) == 2
    return files


def apply(source, hunks, reverse=False):
    lines, out, offset = source.decode().splitlines(keepends=True), [], 0
    for oldstart, newstart, records in hunks:
        at = (newstart if reverse else oldstart) - 1
        assert offset <= at
        out.extend(lines[offset:at])
        offset = at
        for record in records:
            op, line = record[:1], record[1:]
            if reverse and op != " ":
                op = "+" if op == "-" else "-"
            if op in (" ", "-"):
                assert offset < len(lines) and lines[offset] == line, (offset, line)
                offset += 1
            if op in (" ", "+"):
                out.append(line)
    out.extend(lines[offset:])
    return "".join(out).encode()


def functions(raw):
    lines = raw.splitlines(keepends=True)
    return {node.name: b"".join(lines[node.lineno-1:node.end_lineno])
            for node in ast.parse(raw).body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}


def main():
    originals = {name: fixed(name) for name in PINS}
    config = json.loads(originals["INPUTS.json"])
    diffs = parse_diff(originals["COMPONENT_ORIGIN.diff"])
    checks = []
    for delta, before, after in zip(diffs, ("old-component_phase.py", "old-observe_build.py"),
                                   ("component_phase.py", "observe_build.py")):
        assert apply(originals[before], delta["hunks"]) == originals[after]
        assert apply(originals[after], delta["hunks"], True) == originals[before]
        oldfuncs, newfuncs = functions(originals[before]), functions(originals[after])
        assert set(oldfuncs) == set(newfuncs)
        checks.append({"before": pin(originals[before]), "after": pin(originals[after]),
                       "full_forward_and_inverse_match": True,
                       "unchanged_functions": [n for n in oldfuncs if oldfuncs[n] == newfuncs[n]],
                       "changed_functions": [n for n in oldfuncs if oldfuncs[n] != newfuncs[n]]})
    assert checks[0]["changed_functions"] == []
    assert checks[1]["changed_functions"] == ["verify_producers", "main"]
    assert all(name in checks[1]["unchanged_functions"] for name in ("bound", "group_exists", "wait_group", "run_stage"))
    assert config["limits"] == {"prepare_seconds": 60, "native_call_seconds": 30, "inspect_seconds": 60,
        "term_seconds": 3, "kill_seconds": 3, "native_calls": 5, "module_count": 2,
        "json_bytes": 8388608, "json_nodes": 1048576, "json_depth": 128, "object_bytes": 1048576,
        "link_bytes": 8388608, "link_workspace_bytes": 16777216}
    source = Path(config["source_root"])
    assert len(config["source_files"]) == 111 and len(config["producer_files"]) == 57
    actual_paths = {str(p.relative_to(source)) for p in source.rglob("*") if p.is_file()}
    assert actual_paths == set(config["source_files"])
    source_bytes = {name: read_bound(source / name, row) for name, row in config["source_files"].items()}
    assert pin(source_bytes[config["actual_compiler_source"]]) == config["actual_compiler_source_pin"]
    files = {}
    for row in config["producer_files"]:
        assert row["path"] not in files
        assert row["public_commit"] == "9f7513a491766b1eff8784d01afc097e1f4a07e2"
        files[row["path"]] = read_bound(row["path"], row)
    groups = {}
    original_name = {"initial":"initial-RESULT.json", "div_assembly":"div-assembly-RESULT.json",
                     "div_continuation":"div-continuation-RESULT.json"}
    for row in config["producer_files"]:
        path = Path(row["path"])
        if path.name != "RESULT.json":
            continue
        group, report = row["group"], json.loads(files[row["path"]])
        assert files[row["path"]] == originals[original_name[group]]
        assert report["status"] == config["original_report_status"][group]
        calls = {c["label"]: c for c in report["calls"]}
        assert len(calls) == len(report["calls"])
        for label, call in calls.items():
            for suffix, key in (("stdin","input"),("stdout","stdout"),("stderr","stderr")):
                assert pin(files[str(path.parent / "calls" / (label + "." + suffix + ".bin"))]) == call[key]
        for key, image in report["images"].items():
            assert pin(files[str(path.parent / "images" / key)]) == image["pin"]
        groups[group] = (path.parent, report, calls)
    assert set(groups) == set(original_name)
    initial, assembly, continued = (groups[x] for x in ("initial", "div_assembly", "div_continuation"))
    def stream(group, label, suffix):
        return files[str(group[0] / "calls" / (label + "." + suffix + ".bin"))]
    for role in ("frontend", "object", "linker"):
        assert stream(initial, role+"-core", "stdin") == source_bytes["examples/hia_bootstrap/current_budgeted_word_"+role+".hepta"]
        assert stream(initial, role+"-project", "stdin") == b"["+stream(initial, role+"-core", "stdout")+b',"f0",1]'
        assert stream(initial, role+"-flat", "stdin") == stream(initial, role+"-project", "stdout")
    assert stream(continued,"seed-div-project","stdin") == b"["+stream(assembly,"seed-div-core","stdout")+b',"f0",1]'
    assert stream(continued,"seed-div-flat-v1","stdin") == stream(continued,"seed-div-project","stdout")
    seed_flat = stream(continued,"seed-div-flat-v1","stdout")
    assert stream(continued,"seed-div-transport","stdin") == b"HIAFLT01"+struct.pack("<Q",len(seed_flat))+seed_flat
    assert stream(continued,"seed-div-transport","stdout") == files[str(continued[0]/"images/div")]
    assert stream(continued,"linker-flat-div","stdin") == stream(initial,"linker-project","stdout")
    selected = []
    for role, value in config["roles"].items():
        group = continued if role == "linker" else initial
        label = "linker-flat-div" if role == "linker" else role+"-flat"
        key = "div" if role == "linker" else "backend"
        call = group[2][label]
        assert value["producer_report"] == str(group[0]/"RESULT.json")
        assert value["producer_label"] == label and call["image"] == key
        assert value["compiler_original"] == str(group[0]/"images"/key)
        assert value["image_original"] == str(group[0]/"calls"/(label+".stdout.bin"))
        assert call["returncode"] == 0 and call["timed_out"] is False
        assert call["root_reaped"] is True and call["group_present_after_cleanup"] is False
        assert call["stdout"] == value["image_pin"] == pin(files[value["image_original"]])
        assert pin(files[value["compiler_original"]]) == value["compiler_pin"]
        assert value["manifest"]["compiler_sha256"] == value["compiler_pin"]["sha256"]
        if role == "linker":
            origin = {"kind":"constructed_div_image","image_key":"div","construction_label":"seed-div-transport"}
            t = group[2]["seed-div-transport"]
            assert group[1]["constructed_div_image"] == t["stdout"] == value["compiler_pin"]
            assert t["returncode"] == 0 and t["timed_out"] is False
            assert t["root_reaped"] is True and t["group_present_after_cleanup"] is False
        else:
            origin = {"kind":"declared_report_image","image_key":"backend"}
            assert group[1]["images"]["backend"]["pin"] == value["compiler_pin"]
        assert value["compiler_origin"] == origin
        selected.append({"role":role,"actual_label":label,"actual_call_image":key,
                         "compiler_origin":origin,"actual_compiler":value["compiler_pin"],
                         "actual_output":value["image_pin"],"original_report":value["producer_report_pin"]})
    report = {"schema":"hepta.current-budgeted-build-producer-origin-static-peer.v1",
              "status":"STATIC_FIXED_ORIGIN_RELATIONS_PASS", "configuration":pin(originals["INPUTS.json"]),
              "outer":pin(originals["observe_build.py"]), "component":pin(originals["component_phase.py"]),
              "diff":pin(originals["COMPONENT_ORIGIN.diff"]), "io":pin(originals["observation_io.py"]),
              "source_files_read":111,"original_producer_files_read":57,
              "whole_current_compiler_source":config["actual_compiler_source_pin"],
              "full_forward_inverse_and_functions":checks,"selected_actual_relations":selected,
              "all_original_streams_match_actual_receipts":True,
              "actual_source_core_project_flat_dataflow_full_bytes":True,
              "original_failure_statuses_preserved":config["original_report_status"],
              "owner_and_finally_whole_function_unchanged":True,"all_limits_unchanged":config["limits"],
              "source_closure_is_full_repository":False,"component_manifest_proves_compiler_correctness":False,
              "product_executed_by_peer":False,"new_native_qualification_claimed":False,
              "installed_entry_fixture_requested":False,
              "scope":"Fixed 5f1f configuration and 46073 outer source/data relationship. Later tool-observation adaptation and actual build attempts are separate evidence."}
    raw=(json.dumps(report,sort_keys=True,indent=2)+"\n").encode()
    (HERE/"PRODUCER_ORIGIN_PEER.json").write_bytes(raw)
    print(json.dumps({"status":report["status"],"report":pin(raw),"source_files":111,"producer_files":57}))


if __name__ == "__main__":
    main()
