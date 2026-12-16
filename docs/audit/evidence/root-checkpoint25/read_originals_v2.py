"""Read immutable public evidence as data; do not import or execute project code.
Restored files have new local identities. Historical physical records are data,
never an inherited identity or a newly executed proof/target qualification.
"""
import base64
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import stat
import tarfile
import time
import zipfile

HERE = Path(__file__).resolve().parent
PIN_KEYS = ("bytes", "git_blob", "sha256")


def pins(data):
    return {"bytes": len(data),
            "git_blob": hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest(),
            "sha256": hashlib.sha256(data).hexdigest()}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def check(data, expected, label):
    actual = pins(data)
    for key in PIN_KEYS:
        if key in expected:
            require(actual[key] == expected[key], label + ": " + key)
    return actual


def physical(path):
    s = path.lstat()
    require(stat.S_ISREG(s.st_mode), "input must be regular")
    return [s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_uid, s.st_gid,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns]


def valid_path(name):
    p = PurePosixPath(name)
    return bool(name) and not p.is_absolute() and ".." not in p.parts and str(p) == name


def decode_archive(bundle, spec, formal):
    require(len(spec["parts"]) == len(bundle["parts"]), "complete parts")
    out = bytearray()
    for row, part in zip(spec["parts"], bundle["parts"], strict=True):
        require(row["path"] == part["path"] and row["offset"] == len(out), "part name/offset")
        encoded = part["content"].encode("ascii")
        check(encoded, row["transport" if formal else "encoded"], "encoded part")
        raw = base64.b64decode(encoded, validate=True)
        check(raw, row["data" if formal else "raw"], "decoded part")
        out.extend(raw)
    data = bytes(out)
    check(data, spec["archive"], "complete archive")
    return data


def native_read(bundle, previous):
    original = json.loads(bundle["readback_raw"])
    manifest_data = bundle["manifest_raw"].encode()
    manifest = json.loads(manifest_data)
    check(manifest_data, original["manifest"], "native manifest")
    data = decode_archive(bundle, original, False)
    expected = {r["path"]: r for r in manifest["files"]}
    require(len(expected) == len(manifest["files"]) == manifest["members"] == 491, "native count")
    contents = {}
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        members = archive.infolist()
        require(len(members) == len(expected), "native ZIP count")
        require(len({m.filename for m in members}) == len(members), "ZIP unique paths")
        require({m.filename for m in members} == set(expected), "exact ZIP set")
        for member in members:
            require(valid_path(member.filename) and not member.is_dir(), "native path")
            row = expected[member.filename]
            require(member.file_size == row["bytes"], "native declared size")
            require(stat.S_IMODE(member.external_attr >> 16) == row["mode"], "native archived mode")
            body = archive.read(member)
            check(body, row, member.filename)
            contents[member.filename] = body
    require(sum(map(len, contents.values())) == manifest["expanded_bytes"] == 54670895, "native bytes")
    prior = {r["path"]: r["content"].encode() for r in previous["files"]}
    cases = {}
    for case, wall, image_git in [
        ("inline8724", 17352105000, "5f6cadc2e92a69654e2e44bad285881c1f266dd8"),
        ("capacity8262", 12745455178, "d40493f233ca0655e70b67690fd2ceeafa8e7718")]:
        root = "root-originals-peer/" + case + "/"
        actual = json.loads(prior[root + "ACTUAL_FILES.json"])
        require(len(actual) == 118, "118 previously checked actual files")
        for path, expected_pin in actual.items():
            check(contents["actual/" + case + "/" + path], expected_pin, case + "/" + path)
        agent = "readers/packet-module-readback-v2/" + case + "/"
        for name in ("ACTUAL_FILES.json", "READBACK.json"):
            require(contents[agent + name] == prior[root + name], "Root original exact: " + name)
        result_body = contents["actual/" + case + "/RESULT.json"]
        result = json.loads(result_body)
        receipt = json.loads(prior[root + "READBACK.json"])
        require(result["success"] and result["wall_ns"] == wall, "finite result")
        require(result["completed_native_component_calls"] == result["native_calls_requested"] == 5, "five calls")
        require(len(result["phases"]) == 7, "seven phases")
        require(result["source_unchanged"] and result["frozen_inputs_unchanged"], "recorded input equality")
        require(result["hosted_whole_core_body_ssa_resource_admission"], "hosted admission retained")
        for key in ("cold_qualification_inherited", "normal_component_production_created",
                    "whole_compiler_qualified", "target_executed", "installed_entry_executed"):
            require(result[key] is False, "unearned qualification: " + key)
        require(receipt["image"]["git_blob"] == image_git, "actual image")
        cases[case] = {"original_result": pins(result_body), "original_wall_ns": wall,
                       "original_phases": 7, "original_component_calls": 5,
                       "previous_root_full_members_recovered_exactly": 118,
                       "previous_root_readback": pins(prior[root + "READBACK.json"]),
                       "image": receipt["image"]}
    return {"passed": True, "archive": pins(data), "manifest": pins(manifest_data),
            "members": 491, "expanded_bytes": 54670895,
            "all_members_crc_full_hashes_and_archived_mode": True,
            "previous_root_actual_files": 236, "cases": cases, "original_calls": 10,
            "new_native_calls": 0, "hosted_admission_retained": True, "cold_qualified": False,
            "normal_component_production": False, "image_executed": False}, data


def formal_read(bundle, previous):
    spec = json.loads(bundle["parts_raw"])
    manifest_data = bundle["manifest_raw"].encode()
    check(manifest_data, spec["manifest"], "formal manifest")
    manifest = json.loads(manifest_data)
    original = json.loads(bundle["readback_raw"])
    data = decode_archive(bundle, spec, True)
    expected = {r["path"]: r for r in manifest["files"]}
    require(len(expected) == len(manifest["files"]) == manifest["paths"] == 1028, "formal paths")
    by_git = {}
    for row in manifest["files"]:
        require(valid_path(row["path"]), "formal path")
        old = by_git.setdefault(row["git_blob"], row)
        require(all(old[k] == row[k] for k in PIN_KEYS), "consistent content metadata")
    require(len(by_git) == manifest["unique_contents"] == 240, "formal unique contents")
    objects = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        members = archive.getmembers()
        names = [m.name for m in members]
        require(len(names) == len(set(names)) == 241, "formal TAR members")
        require(set(names) == {"MANIFEST.json"} | {"objects/" + g for g in by_git}, "exact TAR set")
        for member in members:
            require(member.isfile() and member.mode == 0o444, "formal archived type/mode")
            stream = archive.extractfile(member)
            require(stream is not None, "member stream")
            body = stream.read()
            require(len(body) == member.size, "formal declared size")
            if member.name == "MANIFEST.json":
                require(body == manifest_data, "embedded manifest")
            else:
                git = member.name.removeprefix("objects/")
                check(body, by_git[git], member.name)
                objects[git] = body
    require(sum(map(len, objects.values())) == manifest["unique_bytes"], "formal unique bytes")
    require(sum(r["bytes"] for r in manifest["files"]) == manifest["expanded_bytes"] == 252273294,
            "formal expanded bytes")

    def body(path):
        return objects[expected[path]["git_blob"]]

    previous_manifest = json.loads(previous["manifest_raw"])
    previous_readback = json.loads(previous["readback_raw"])
    prior_paths = [r for r in previous_manifest["files"] if r["path"].startswith(("source/formal/", "attempts/"))]
    for row in prior_paths:
        current = expected[row["path"]]
        require(all(current[k] == row[k] for k in PIN_KEYS), "prior source or attempt: " + row["path"])
        require(current["physical"] == row["physical"], "prior recorded physical field changed")
    attempts = original["all_attempts"]
    require(len(attempts) == 35 and sum(not a["passed"] for a in attempts) == 16, "all original attempts")
    for old in previous_readback["all_attempts"]:
        require(old in attempts, "prior attempt outcome changed")
    for attempt in attempts:
        result_bytes = body("attempts/" + attempt["attempt"] + "/RESULT.json")
        check(result_bytes, attempt["result"], "original proof result")
        result = json.loads(result_bytes)
        require(result["passed"] == attempt["passed"], "original pass flag")
        require(result["owner"]["returncode"] == attempt["returncode"], "original return code")
        require(result["hia_or_machine_code_target_executed"] is False, "no target invocation")

    selected = original["selected_modules"]
    require(len(selected) == 17, "selected modules")
    prints = 0
    for name, entry in selected.items():
        prefix = "attempts/" + entry["attempt"] + "/"
        check(body("source/formal/" + name + ".lean"), entry["source"], name + " source")
        check(body(prefix + "work/" + name + ".lean"), entry["source"], name + " actual source")
        check(body(prefix + "work/" + name + ".olean"), entry["checked_module"], name + " actual olean")
        check(body("retained-checked-modules/" + name + ".olean"), entry["checked_module"], name + " retained olean")
        result = json.loads(body(prefix + "RESULT.json"))
        owner_bytes = body(prefix + "OWNER.json")
        check(owner_bytes, entry["owner"], name + " owner")
        owner = json.loads(owner_bytes)
        require(result["owner"]["receipt_sha256"] == pins(owner_bytes)["sha256"], "embedded owner hash")
        require(owner["qualification_seconds"] == 60 and owner["cleanup_seconds"] == 3, "original budgets")
        require(owner["returncode"] == 0 and not owner["timed_out"], "original proof success")
        require(owner["exit_observed_before_deadline"] and owner["cleanup"]["complete"]
                and owner["cleanup"]["observed_echild"] and not owner["cleanup"]["errors"], "cleanup")
        require(result["source_before"] == result["source_after"] and result["source_unchanged"], "original source record")
        require(result["checked_imports_before"] == result["checked_imports_after"]
                and result["checked_imports_unchanged"], "original import record")
        require(not result["excluded_axioms_present"], "excluded axioms")
        stdout = body(prefix + "stdout.txt")
        check(stdout, entry["stdout"], "complete stdout")
        parsed = []
        stdout_text = stdout.decode()
        print_pattern = re.compile(
            r"'([^']+)' (?:depends on axioms: \[([^\]]*)\]|does not depend on any axioms)",
            re.DOTALL)
        remainder = []
        end = 0
        for match in print_pattern.finditer(stdout_text):
            remainder.append(stdout_text[end:match.start()])
            axioms = [] if match[2] is None else [a.strip() for a in match[2].split(",") if a.strip()]
            parsed.append({"theorem": match[1], "axioms": axioms})
            end = match.end()
        remainder.append(stdout_text[end:])
        annotations = [line for line in "".join(remainder).splitlines() if line.strip()]
        expected_annotations = []
        locations = []
        if name == "HiaF127Prefix":
            locations = [(322, 52, "ready")]
        elif name == "HiaF127Return":
            locations = [(line, 5, "wordRead") for line in
                         (121, 165, 209, 253, 297, 341, 385, 473, 517, 561,
                          605, 649, 693, 737, 781, 825, 869, 913, 957)]
        for line, column, variable in locations:
            expected_annotations.extend([
                "/workspace/scratch/38b49c2e4241/platform-f127-formal-001/attempts/"
                + entry["attempt"] + "/work/" + name + ".lean:" + str(line) + ":" + str(column)
                + ": warning: unused variable \x60" + variable + "\x60",
                "note: this linter can be disabled with \x60set_option linter.unusedVariables false\x60"])
        require(annotations == expected_annotations, "unexpected non-theorem stdout")
        require(parsed == entry["printed_axioms"], "printed dependencies exact")
        for theorem in parsed:
            require(set(theorem["axioms"]) <= {"propext", "Classical.choice", "Quot.sound"}, "extra axiom")
        prints += len(parsed)
        if name in previous_readback["selected_modules"]:
            require(entry == previous_readback["selected_modules"][name], "prior selected proof changed")
    require(prints == 223, "theorem dependency count")
    for item in bundle["selected_public_files"]:
        require(item["content"].encode() == body(item["path"]), "full public body exact")
    return {"passed": True, "archive": pins(data), "manifest": pins(manifest_data),
            "original_paths": 1028, "unique_contents": 240, "expanded_bytes": 252273294,
            "all_original_content_full_hashes_and_archived_mode": True,
            "prior_source_and_attempt_paths_preserved": len(prior_paths),
            "original_attempts": 35, "original_failures": 16, "selected_modules": 17,
            "printed_dependency_records": prints, "new_lean_or_target_invocations": 0,
            "recorded_tool_input_count": original["checker_files"],
            "current_toolchain_physical_identity_reestablished": False,
            "historical_recorded_physical_fields_preserved_as_data": True,
            "scope": original["scope"]}, data


def main():
    started = time.monotonic_ns()
    files = [HERE / "native-packet/PUBLIC_INPUTS.json", HERE / "native-packet/PREVIOUS_ROOT_INPUTS.json",
             HERE / "formal-result/PUBLIC_INPUTS.json", HERE / "formal-result/PREVIOUS_INPUTS.json",
             Path(__file__).resolve()]
    before = {str(p): {"pin": pins(p.read_bytes()), "physical": physical(p)} for p in files}
    native_bundle, native_previous, formal_bundle, formal_previous = [json.loads(p.read_text()) for p in files[:4]]
    native, native_archive = native_read(native_bundle, native_previous)
    formal, formal_archive = formal_read(formal_bundle, formal_previous)
    after = {str(p): {"pin": pins(p.read_bytes()), "physical": physical(p)} for p in files}
    require(before == after, "current input bytes or identity changed")
    (HERE / "native-packet/ORIGINALS.zip").write_bytes(native_archive)
    (HERE / "formal-result/ORIGINALS.tar.gz").write_bytes(formal_archive)
    result = {"schema": "hepta.root.recovered-public-originals.v1", "passed": True,
              "elapsed_ns": time.monotonic_ns() - started, "native": native, "formal": formal,
              "current_inputs_before": before, "current_inputs_after": after,
              "old_tmp_physical_identity_inherited": False, "new_native_or_lean_execution": False,
              "precheck_note": "An exploratory listing assumed ZIP for both bundles; formal is gzip TAR. Its BadZipFile was a data-format error, not a product or proof result. Originals were not changed or executed."}
    output = HERE / "READBACK_V2.json"
    require(not output.exists(), "do not overwrite readback")
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"passed": True, "elapsed_ns": result["elapsed_ns"], "native_members": 491,
                      "formal_paths": 1028, "formal_modules": 17, "new_executions": 0,
                      "result": pins(output.read_bytes())}))


if __name__ == "__main__":
    main()

