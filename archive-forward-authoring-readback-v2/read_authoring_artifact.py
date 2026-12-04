"""Read a complete authoring ZIP as data and verify its exact source relation."""
import argparse
import ast
import base64
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
import re
import traceback
import zipfile
import zlib

BASE = "11e847f5c7038b6c62ba50dba5f6ad87d6fd09c9"
BASE_TREE = "59f4552d0794d6c2a206624d8858bc62b90de410"
AUTHOR = "4e81d8601efec121a6f4b861a58f5768cb357a69"
OVERLAYS = "15f695dd8a8dcb200b492b37342eb4d73c1eb250"
OWNER = "6f600ab75894859b9840c0311cc8891a67b6c53a"
ARCHIVE = "examples/hia_bootstrap/cold_master_archive.hepta"
CONTRACT = "docs/HIA_SELFHOST_CORE_SUPPORT.json"
OVERLAY_BLOBS = {
    "tools/generate_hia_cold_master_archive.py": "fc7dc6a44062715d68fad6de38d9f5b36d5459c3",
    "tests/test_hia_cold_archive_forward_read.py": "7fc1d624bce23926f120f78fd0956351b38963e2",
    "tools/hia_native_cold_prepare.py": "7dda23ae8fcf0b851824c547a359d4e3db29d2c9",
    "tests/test_hia_cold_codec_loops.py": "84a3e5d7cb41a148acfea934e9b39aa6168ed949",
}
EXTRAS = (
    "examples/hia_bootstrap/cold_build_plans/build-plan.json",
    "examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json",
)
STAGES = (("archive-source", 60), ("archive-source-repeat", 60),
          ("archive-source-controls", 60), ("native-preseed", 180),
          ("native-source-prepare", 180))


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def pin_file(path):
    size = path.stat().st_size
    sha = hashlib.sha256()
    git = hashlib.sha1(b"blob " + str(size).encode() + b"\0")
    count = 0
    with path.open("rb") as stream:
        for raw in iter(lambda: stream.read(65536), b""):
            sha.update(raw)
            git.update(raw)
            count += len(raw)
    assert count == size
    return {"bytes": count, "sha256": sha.hexdigest(), "git_blob": git.hexdigest()}


def save(path, value):
    raw = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
    assert path.read_bytes() == raw


def merkle(rows):
    root = {}
    names = set()
    for row in rows:
        path = PurePosixPath(row["path"])
        assert not path.is_absolute() and ".." not in path.parts
        assert row["path"] not in names and row["mode"] in ("100644", "100755")
        names.add(row["path"])
        node = root
        for part in path.parts[:-1]:
            node = node.setdefault(part, {})
            assert isinstance(node, dict)
        assert path.name not in node
        node[path.name] = (row["mode"], row["git_blob"])

    def finish(node):
        entries = []
        for name, value in node.items():
            directory = isinstance(value, dict)
            mode, oid = ("40000", finish(value)) if directory else value
            entries.append(((name + ("/" if directory else "")).encode(),
                            mode.encode() + b" " + name.encode() + b"\0" + bytes.fromhex(oid)))
        raw = b"".join(value for _, value in sorted(entries))
        return hashlib.sha1(b"tree " + str(len(raw)).encode() + b"\0" + raw).hexdigest()

    return finish(root)


def changed_leaves(before, after, path=()):
    if type(before) is not type(after):
        return [list(path)]
    if isinstance(before, dict):
        assert set(before) == set(after), path
        return [leaf for key in before for leaf in changed_leaves(before[key], after[key], path + (key,))]
    if isinstance(before, list):
        assert len(before) == len(after), path
        return [leaf for index, old in enumerate(before)
                for leaf in changed_leaves(old, after[index], path + (str(index),))]
    return [] if before == after else [list(path)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", type=Path)
    parser.add_argument("official_sha256")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(mode=0o700)
    members = args.output / "members"
    members.mkdir(mode=0o700)
    result = {"schema": "hepta.archive-forward.independent-authoring-readback.v2",
              "passed": False, "artifact_execution": False, "native_execution": False,
              "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
              "installed_package_qualified": False}
    try:
        result["zip"] = pin_file(args.zip)
        assert result["zip"]["sha256"] == args.official_sha256.removeprefix("sha256:")
        inventory = []
        with zipfile.ZipFile(args.zip) as archive:
            names = set()
            for info in archive.infolist():
                relative = PurePosixPath(info.filename)
                assert not relative.is_absolute() and ".." not in relative.parts
                assert info.filename not in names and "\\" not in info.filename
                names.add(info.filename)
                assert not stat.S_ISLNK(info.external_attr >> 16)
                if info.is_dir():
                    continue
                target = members / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                size = 0
                crc = 0
                with archive.open(info) as source, target.open("xb") as output:
                    for raw in iter(lambda: source.read(65536), b""):
                        size += len(raw)
                        crc = zlib.crc32(raw, crc)
                        output.write(raw)
                assert size == info.file_size and crc == info.CRC
                identity = pin_file(target)
                assert identity["bytes"] == info.file_size
                inventory.append({"path": info.filename, "original_crc32": f"{info.CRC:08x}",
                                  "compressed_bytes": info.compress_size, **identity})
        save(args.output / "member-inventory.json", inventory)
        result["members"] = len(inventory)
        result["decoded_bytes"] = sum(row["bytes"] for row in inventory)
        result["all_members_full_CRC_SHA_verified"] = True
        candidates = []
        for row in inventory:
            if PurePosixPath(row["path"]).name == "report.json":
                value = json.loads((members / row["path"]).read_bytes())
                if value.get("schema") == "hepta.archive-forward.actual-native-source-authoring.v1":
                    candidates.append((members / row["path"]).parent)
        assert len(candidates) == 1
        root = candidates[0]

        def raw(name):
            return (root / name).read_bytes()

        def data(name):
            return json.loads(raw(name))

        report = data("report.json")
        result["original_author_report"] = report
        assert report["base_commit"] == BASE and report["base_tree"] == BASE_TREE
        assert report["author_script"]["git_blob"] == AUTHOR and report["overlays"]["git_blob"] == OVERLAYS
        assert report["passed"] is True and report["authoring_only"] is True
        for name in ("whole_cold_qualified", "whole_native_delivery_qualified", "installed_package_qualified",
                     "target_or_successor_compiler_used"):
            assert report[name] is False
        before, after = data("source-before.json"), data("source-after.json")
        assert pin(raw("source-before.json")) == report["source_before"]
        assert pin(raw("source-after.json")) == report["source_after"]
        assert len(before) == report["before_files"] == 8597
        assert len(after) == report["after_files"] == 8598
        assert sum(row["bytes"] for row in before) == report["before_bytes"]
        assert sum(row["bytes"] for row in after) == report["after_bytes"]
        assert merkle(before) == BASE_TREE
        result["source_before_tree"] = merkle(before)
        result["source_after_tree"] = merkle(after)
        old_by = {row["path"]: row for row in before}
        new_by = {row["path"]: row for row in after}
        assert set(old_by) <= set(new_by)
        packet = data("candidate-source-changes.json")
        assert pin(raw("candidate-source-changes.json")) == report["changes_packet"]
        assert packet["base_commit"] == BASE and packet["base_tree"] == BASE_TREE
        assert packet["before_inventory"] == report["source_before"]
        assert packet["after_inventory"] == report["source_after"]
        allowed = set(OVERLAY_BLOBS) | {ARCHIVE, CONTRACT}
        assert {row["path"] for row in packet["changed"]} == allowed
        assert len(packet["changed"]) == len(allowed) == 6
        assert {name for name in new_by if old_by.get(name) != new_by[name]} == allowed
        source_bytes = {}
        for row in packet["changed"]:
            name = row["path"]
            assert row["before"] == old_by.get(name) and row["after"] == new_by[name]
            assert row["mode"] == new_by[name]["mode"]
            new = base64.b64decode(row["after_base64"], validate=True)
            assert pin(new) == {key: new_by[name][key] for key in pin(new)}
            if name in OVERLAY_BLOBS:
                assert pin(new)["git_blob"] == OVERLAY_BLOBS[name]
            old = None
            if row["before"] is not None:
                old = base64.b64decode(row["before_base64"], validate=True)
                assert pin(old) == {key: old_by[name][key] for key in pin(old)}
            else:
                assert row["before_base64"] is None
            source_bytes[name] = (old, new)
        old_contract, new_contract = (json.loads(value) for value in source_bytes[CONTRACT])
        expected_leaf = ["source_identity", "files", ARCHIVE]
        assert changed_leaves(old_contract, new_contract) == [expected_leaf]
        assert report["contract_changed_leaves"] == [expected_leaf]
        assert old_contract["source_identity"]["files"][ARCHIVE] == old_by[ARCHIVE]["sha256"]
        assert new_contract["source_identity"]["files"][ARCHIVE] == new_by[ARCHIVE]["sha256"]
        result["exact_six_source_changes"] = [{key: row[key] for key in ("path", "mode", "before", "after")}
                                                for row in packet["changed"]]
        result["contract_changed_leaves"] = [expected_leaf]
        expected_tests = set()
        for path, class_name in (("tests/test_hia_cold_archive_forward_read.py", "ArchiveForwardReadTests"),
                                 ("tests/test_hia_cold_codec_loops.py", "ColdCodecLoopScopeTests")):
            tree = ast.parse(source_bytes[path][1])
            classes = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == class_name]
            assert len(classes) == 1
            module = path.removesuffix(".py").replace("/", ".")
            expected_tests.update(module + "." + class_name + "." + node.name for node in classes[0].body
                                  if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"))
        assert len(expected_tests) == 23
        control_stream = raw("archive-source-controls.stderr")
        test_rows = [{"method": match.group(1), "test_id": match.group(2), "outcome": match.group(3)}
                     for match in re.finditer(r"^(test_\S+) \(([^\n]+)\) \.\.\. (ok|ERROR|FAIL|skipped.*)$",
                                              control_stream.decode(), re.M)]
        assert len(test_rows) == 23 and {row["test_id"] for row in test_rows} == expected_tests
        assert all(row["outcome"] == "ok" for row in test_rows)
        result["original_source_control_results"] = test_rows
        result["original_source_control_full_stderr"] = pin(control_stream)
        original_owner = Path(__file__).with_name("original_python_owner.py").read_bytes()
        assert pin(original_owner)["git_blob"] == OWNER
        assert old_by["tools/hia_selfhost_process_owner.py"]["git_blob"] == OWNER
        result["original_owner_source"] = pin(original_owner)
        assert [(row["label"], row["result"]["qualification_seconds"]) for row in report["stages"]] == list(STAGES)
        stage_results = []
        for stage, (label, seconds) in zip(report["stages"], STAGES):
            assert data(label + ".stage.json") == stage
            owner_raw = raw(label + ".owner.json")
            owner = json.loads(owner_raw)
            request_raw = raw(label + ".owner.json.request.json")
            request = json.loads(request_raw)
            assert owner["request_sha256"] == hashlib.sha256(request_raw).hexdigest()
            assert owner["implementation_sha256"] == pin(original_owner)["sha256"] == request["implementation_sha256"]
            assert request["qualification_seconds"] == owner["qualification_seconds"] == seconds
            assert request["cleanup_seconds"] == owner["cleanup_seconds"] == 3
            assert request["deadline_ns"] == request["started_ns"] + seconds * 1_000_000_000
            assert stage["result"] == {**owner, "supervisor_returncode": 0,
                                        "receipt_sha256": hashlib.sha256(owner_raw).hexdigest()}
            assert owner["status"] == "OWNED_PROCESS_COMPLETED" and owner["returncode"] == 0
            assert owner["qualification_started"] and owner["subreaper_enabled"]
            assert owner["exit_observed_before_deadline"] and not owner["timed_out"]
            assert not owner["event_overflow"] and owner["interrupted_signals"] == []
            cleanup = owner["cleanup"]
            assert cleanup["complete"] and cleanup["attempted"] and cleanup["leader_reaped"] and cleanup["observed_echild"]
            assert not cleanup["deadline_exceeded"] and cleanup["errors"] == [] and cleanup["remaining_direct_children"] == []
            assert 0 <= cleanup["elapsed_ns"] <= 3_000_000_000
            exits = [event for event in owner["events"] if event["kind"] == "qualification_exit_observed"]
            assert len(exits) == 1 and exits[0]["pid"] == owner["qualification_pid"]
            exit_ns = exits[0]["monotonic_ns"]
            # The original owner compares its observation clock before calling
            # event(), which takes a second clock sample. Preserve that exact
            # distinction instead of redefining its deadline with the event.
            assert request["started_ns"] <= exit_ns
            identities = {(child["pid"], child["start_ticks"]) for child in owner["direct_and_adopted_children"]}
            reaped = [(event["pid"], event["start_ticks"]) for event in owner["events"] if event["kind"] == "owned_child_reaped"]
            assert len(reaped) == len(set(reaped)) and set(reaped) == identities
            assert any(pid == owner["qualification_pid"] for pid, _ in identities)
            stage_results.append({"label": label, "qualification_seconds": seconds,
                                  "request_to_exit_event_ns": exit_ns - request["started_ns"],
                                  "exit_event_before_deadline": exit_ns < request["deadline_ns"],
                                  "cleanup_elapsed_ns": cleanup["elapsed_ns"],
                                  "wrapper_elapsed_ns": stage["wrapper_elapsed_ns"],
                                  "receipt": pin(owner_raw), "request": pin(request_raw),
                                  "all_observed_PID_starttime_identities_reaped": True})
        result["actual_original_stages"] = stage_results
        prepared = data("preparation/report.json")
        assert prepared == report["preparation"] and prepared["passed"]
        assert prepared["source_count"] == 1897 and prepared["phase_count"] == 60 and prepared["qualification_nodes"] == 479882
        native_names = set(new_contract["source_identity"]["files"]) | {CONTRACT}
        assert len(native_names) == 1897 and "tools/hia_native_cold_prepare.py" not in native_names
        assert sum(new_by[name]["bytes"] for name in native_names) == prepared["source_bytes"]
        after_pins = data("preparation/after-source-pins.json")
        assert set(after_pins) == native_names | set(EXTRAS)
        for name in native_names:
            assert after_pins[name] == {key: new_by[name][key] for key in ("bytes", "sha256")}
        relocations = {row["from"]: row for row in report["development_metadata_relocations"]}
        assert set(relocations) == set(prepared["development_plan_artifacts"]) == set(EXTRAS)
        plans = []
        for name in EXTRAS:
            retained = raw("preparation/development-plans/" + name)
            relocated = raw("development-metadata/" + name)
            assert retained == relocated
            assert {key: pin(retained)[key] for key in ("bytes", "sha256")} == after_pins[name]
            assert {key: prepared["development_plan_artifacts"][name][key] for key in ("bytes", "sha256")} == after_pins[name]
            assert {key: relocations[name][key] for key in pin(retained)} == pin(retained)
            json.loads(retained)
            plans.append({"path": name, **pin(retained), "both_original_new_run_copies_equal": True})
        result["development_plan_originals"] = plans
        result["native_source_count"] = len(native_names)
        result["native_source_bytes"] = prepared["source_bytes"]
        result["passed"] = True
    except BaseException:
        result["readback_error"] = traceback.format_exc()
        raise
    finally:
        save(args.output / "readback.json", result)
        print(json.dumps({"passed": result["passed"], "readback": pin((args.output / "readback.json").read_bytes()),
                          "members": result.get("members"), "decoded_bytes": result.get("decoded_bytes")}, sort_keys=True))


if __name__ == "__main__":
    main()
