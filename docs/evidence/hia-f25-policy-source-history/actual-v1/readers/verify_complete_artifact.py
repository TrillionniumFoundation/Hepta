"""Independent data-only reader for the complete F25 source-authoring artifact."""
import ast
import re
import base64
import hashlib
import json
from pathlib import Path, PurePosixPath
import struct
import zipfile

ROOT = Path(__file__).resolve().parent
ARTIFACT = ROOT / "complete-artifact"
REMOTE = "/home/qian-qi/HeptaRuntimeTasks/hia-f25-cold-policy-history-a0c846c577cc-v1/source-authoring-v1/evidence"
BASE_TREE = "2de877afbc69f2f5dd81028499aec3d63f68014c"
AFTER_TREE = "298381dd3d654ec436f9527eabde6d0d75fcec6b"
CONTRACT = "docs/HIA_SELFHOST_CORE_SUPPORT.json"


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def pairs(values):
    result = {}
    for name, value in values:
        assert name not in result, name
        result[name] = value
    return result


def parse(raw):
    return json.loads(raw, object_pairs_hook=pairs)


def expected_bytes(entry):
    if entry["encoding"] == "utf-8":
        return entry["content"].encode()
    assert entry["encoding"] == "base64"
    return base64.b64decode(entry["content"], validate=True)


def output(name, value):
    raw = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
    path = ARTIFACT / name
    with path.open("xb") as stream:
        stream.write(raw)
    return pin(raw)


def git_tree(rows):
    directories = {}
    for row in rows:
        node = directories
        path = PurePosixPath(row["path"])
        assert not path.is_absolute() and ".." not in path.parts
        for part in path.parts[:-1]:
            node = node.setdefault(part, {})
        assert path.name not in node
        node[path.name] = row
    def encode(node):
        entries = []
        for name, child in node.items():
            if "git_blob" in child:
                entries.append((name.encode(), child["mode"].encode() + b" " + name.encode() + b"\0" + bytes.fromhex(child["git_blob"])))
            else:
                entries.append((name.encode() + b"/", b"40000 " + name.encode() + b"\0" + bytes.fromhex(encode(child))))
        body = b"".join(raw for _, raw in sorted(entries))
        return hashlib.sha1(b"tree " + str(len(body)).encode() + b"\0" + body).hexdigest()
    return encode(directories)


def main():
    archive_path = ARTIFACT / "complete-evidence.zip"
    complete = archive_path.read_bytes()
    assert pin(complete) == {"bytes": 8532235, "sha256": "9988af2f8e7f63a670724f2b2bbfe7ae33c4124995c640b904f1764fdafcbcf7", "git_blob": "de4cf9509350f9a619eb01a4f1f6ebf4e1f00ff8"}
    transport = parse((ARTIFACT / "transport-complete.json").read_bytes())
    assert transport["read_count"] == len(transport["responses"]) == 131
    cursor = 0
    for number, row in enumerate(transport["responses"]):
        raw = (ARTIFACT / "raw-chunks" / (f"{number:04d}.json")).read_bytes()
        assert pin(raw) == row["response"] and row["sequence"] == number
        record = parse(raw)
        body = base64.b64decode(record["data_base64"], validate=True)
        assert record["offset"] == cursor
        assert record["next_offset"] == cursor + len(body)
        assert body == complete[cursor:cursor + len(body)]
        assert hashlib.sha256(body).hexdigest() == record["chunk_sha256"]
        assert record["version"] == row["request"]["expected_version"]
        assert record["path"] == row["request"]["path"]
        cursor += len(body)
        assert record["eof"] == (cursor == len(complete))
    assert cursor == len(complete)
    members = []
    data = {}
    with zipfile.ZipFile(archive_path) as archive:
        assert len(archive.namelist()) == len(set(archive.namelist())) == 289
        for entry in archive.infolist():
            path = PurePosixPath(entry.filename)
            assert not path.is_absolute() and ".." not in path.parts and not entry.is_dir()
            raw = archive.read(entry)  # zipfile verifies each full member CRC.
            data[entry.filename] = raw
            assert raw == (ARTIFACT / "files" / entry.filename).read_bytes()
            members.append({"path": entry.filename, "crc32": entry.CRC,
                            "mode": (entry.external_attr >> 16) & 0o7777, **pin(raw)})
    assert sum(r["bytes"] for r in members) == 47775742
    actual = {r["path"]: r for r in members}
    index = parse(data["evidence-index.json"])
    assert index["index_excludes_only_itself"] and index["file_count"] == 288
    assert index["bytes"] == 47698016
    assert set(actual) == {r["path"] for r in index["files"]} | {"evidence-index.json"}
    for row in index["files"]:
        assert {k: actual[row["path"]][k] for k in ("bytes", "sha256", "git_blob", "mode")} == {
            k: row[k] for k in ("bytes", "sha256", "git_blob", "mode")}
    report = parse(data["report.json"])
    assert report["passed"] is True and report["authoring_only"] is True
    for key in ("whole_cold_qualified", "whole_native_delivery_qualified", "installed_package_qualified", "target_or_successor_compiler_used"):
        assert report[key] is False
    assert pin(data["inputs/native_source_author.py"])["git_blob"] == "dff464bea3d66955b933e84541322ab252c9d770"
    assert data["inputs/payload.json"] == (ROOT / "native-authoring-v1/payload.json").read_bytes()
    assert data["inputs/payload-carrier.json"] == (ROOT / "native-authoring-v1/payload-carrier.json").read_bytes()
    assert pin(data["inputs/payload.json"])["git_blob"] == "bd6918430abb80bf49a18dcd0d52a3268331deac"
    assert pin(data["inputs/payload-carrier.json"])["git_blob"] == "e50f98bee655a852f6591d1f6a89dd5ef7c74021"
    payload = parse(data["inputs/payload.json"])
    expected = {r["path"]: r for r in payload["overlays"]}
    expected[CONTRACT] = payload["expected_contract_comparison_only"]
    plan_name = "examples/hia_bootstrap/cold_build_plans/00-semantic-roots.hiacases"
    expected[plan_name] = payload["expected_plan_comparison_only"]
    assert not expected[CONTRACT]["write_to_source_permitted"]
    assert not expected[plan_name]["write_to_source_permitted"]
    before = parse(data["source-before.json"])
    after = parse(data["source-after.json"])
    assert len(before) == 8600 and len(after) == 8600
    assert sum(r["bytes"] for r in before) == 563788399
    assert sum(r["bytes"] for r in after) == 563857282
    assert git_tree(before) == BASE_TREE and git_tree(after) == AFTER_TREE
    prior = ROOT.parent / "nominal-publication-f24-authoring-v1/complete-artifact/files/source-after.json"
    assert data["source-before.json"] == prior.read_bytes()
    assert pin(data["source-before.json"])["git_blob"] == "fce1445cce95e87876be70f18aaa6e7ea23c6446"
    assert report["base_commit"] == payload["base_commit"] == "19770161b2589ff80457482f96f8006b3da81693"
    assert report["actual_complete_source_tree"] == AFTER_TREE
    before_map, after_map = ({r["path"]: r for r in rows} for rows in (before, after))
    changed_names = {name for name, row in after_map.items() if row != before_map.get(name)}
    assert changed_names == set(expected) and len(changed_names) == 4
    packet = parse(data["candidate-source-changes.json"])
    assert {r["path"] for r in packet["changed"]} == changed_names
    for row in packet["changed"]:
        name = row["path"]
        current = base64.b64decode(row["after_base64"], validate=True)
        assert current == expected_bytes(expected[name])
        assert pin(current) == expected[name]["candidate"]
        assert row["after"] == after_map[name]
        if row["before_base64"] is None:
            raise AssertionError("F25 does not add absent files")
        else:
            original = base64.b64decode(row["before_base64"], validate=True)
            assert pin(original) == expected[name]["before"]
            assert row["before"] == before_map[name]
    assert report["reference_checkout_before"] == report["reference_checkout_after"] == {
        "head": "9bc700ad066756e89f02071f6796804fd7fb21d9", "tree": "3bec677c931562458f2351f4bb98c9ef02bd0c32", "status": ""}
    preserved = payload["preserved_f24_nominal_paths"]
    assert len(preserved) == len(set(preserved)) == 8
    assert set(preserved) == set(report["f24_nominal_source_pins_preserved"])
    for name in preserved:
        assert before_map[name] == after_map[name] == report["f24_nominal_source_pins_preserved"][name]
    test_source = expected["tests/test_hia_cold_construction_front.py"]["content"]
    module = ast.parse(test_source)
    cls = next(n for n in module.body if isinstance(n, ast.ClassDef) and n.name == "ColdConstructionFrontTests")
    methods = sorted(n.name for n in cls.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_"))
    assert len(methods) == 10
    stderr = data["policy-history-source-controls.stderr"].decode()
    actual_methods = re.findall(r"^(test_\w+) \(tests\.test_hia_cold_construction_front\.ColdConstructionFrontTests\.\1\) \.\.\. ok$", stderr, re.MULTILINE)
    assert sorted(actual_methods) == methods and len(actual_methods) == len(set(actual_methods)) == 10
    assert "Ran 10 tests in " in stderr and stderr.endswith("\nOK\n")
    assert not data["policy-history-source-controls.stdout"]
    stages = []
    for stage, label, budget in zip(report["stages"], ("policy-history-source-controls", "native-preseed", "native-source-prepare"), (60, 180, 180), strict=True):
        assert stage["label"] == label
        owner_raw = data[label + ".owner.json"]
        request_raw = data[label + ".owner.json.request.json"]
        receipt, request = parse(owner_raw), parse(request_raw)
        result = stage["result"]
        assert all(result[key] == value for key, value in receipt.items())
        assert result["receipt_sha256"] == pin(owner_raw)["sha256"]
        assert result["request_sha256"] == pin(request_raw)["sha256"]
        assert result["status"] == "OWNED_PROCESS_COMPLETED" and result["returncode"] == result["supervisor_returncode"] == 0
        assert result["qualification_seconds"] == request["qualification_seconds"] == budget
        assert result["cleanup_seconds"] == request["cleanup_seconds"] == 3
        assert request["deadline_ns"] - request["started_ns"] == budget * 1_000_000_000
        assert result["exit_observed_before_deadline"] and not result["timed_out"]
        starts = [e for e in result["events"] if e["kind"] == "qualification_started"]
        exits = [e for e in result["events"] if e["kind"] == "qualification_exit_observed"]
        assert len(starts) == len(exits) == 1
        assert starts[0]["pid"] == exits[0]["pid"] == result["qualification_pid"]
        elapsed_ns = exits[0]["monotonic_ns"] - starts[0]["monotonic_ns"]
        assert 0 <= elapsed_ns <= budget * 1_000_000_000
        assert exits[0]["monotonic_ns"] < request["deadline_ns"]
        assert not result["historical_descendant_inventory_complete"]
        cleanup = result["cleanup"]
        assert cleanup["complete"] and cleanup["observed_echild"] and cleanup["leader_reaped"]
        assert not cleanup["deadline_exceeded"] and not cleanup["errors"] and not cleanup["remaining_direct_children"]
        assert cleanup["elapsed_ns"] <= 3_000_000_000
        assert result["implementation_sha256"] == "36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"
        assert request["command"] == stage["argv"]
        assert request["env"]["TMPDIR"] == REMOTE + "/host-tmp"
        assert parse(data[label + ".stage.json"]) == stage
        stages.append({"label": label, "wrapper_elapsed_ns": stage["wrapper_elapsed_ns"],
                       "qualification_elapsed_ns": elapsed_ns, "receipt": receipt, "request_pin": pin(request_raw), "stdout": pin(data[label + ".stdout"]),
                       "stderr": pin(data[label + ".stderr"])})
    preseed = parse(data["preseed/report.json"])
    assert preseed["passed"] and preseed["target_or_successor_compiler_used"] is False
    def member_for_remote(path):
        return str(PurePosixPath(path).relative_to(PurePosixPath(REMOTE)))
    published = parse(data["published-root-location-index.json"])
    assert published["location_only"] is True and published["qualification_claimed"] is False
    assert published["published_manifest"]["git_blob"] == "c73bd2c42d194b5c2f90da10678c98e9a6d83ade"
    originals = {x["name"]: x for x in published["bootstrap"]}
    assert len(originals) == len(preseed["historical_bootstrap_inputs"]) == len(preseed["initial_roots"]) == 7
    for row in preseed["historical_bootstrap_inputs"]:
        raw = data[member_for_remote(row["path"])]
        assert {k: pin(raw)[k] for k in ("bytes", "sha256")} == {k: originals[row["name"]][k] for k in ("bytes", "sha256")}
        assert pin(raw)["sha256"] == before_map["native/bootstrap/linux-x86_64/bin/" + row["name"]]["sha256"]
    for row in preseed["initial_roots"]:
        raw = data[member_for_remote(row["path"])]
        assert {k: pin(raw)[k] for k in ("bytes", "sha256")} == {k: row[k] for k in ("bytes", "sha256")}
        if row["name"] != "hia-cold-qualification-driver":
            assert pin(raw)["sha256"] == originals[row["name"]]["sha256"]
    assert originals["hia-seed-assembly"]["sha256"] == "671a968198e651e79e87a17a1ca3cf2fddcfaaf37572666479b9057ff670968c"
    assert len(preseed["invocations"]) == 53
    invocation_records = []
    for number, call in enumerate(preseed["invocations"]):
        prefix = PurePosixPath("preseed/calls") / (f"{number:03d}-" + call["label"])
        for role in ("stdin", "stdout", "stderr"):
            key = "input" if role == "stdin" else role
            raw = data[str(prefix.with_suffix("." + role + ".bin"))]
            assert {k: pin(raw)[k] for k in ("bytes", "sha256")} == call[key]
        assert {k: pin(data[member_for_remote(call["executable"])])[k] for k in ("bytes", "sha256")} == call["executable_pin"]
        assert call["returncode"] == 0
        invocation_records.append({"ordinal": number, "label": call["label"], "input_output_executable_full_pins_equal": True})
    prepared = parse(data["preparation/report.json"])
    assert prepared == report["preparation"] and prepared["passed"]
    assert (prepared["source_count"], prepared["phase_count"], prepared["qualification_nodes"]) == (1897, 60, 479882)
    labels = ["release-source-dependencies", "release-stage-recipes", "worker-native-authority", "native-contract-producer", "worker-native-authority-check", "source_release_cold_admit-check", "cold_report_admit-check", "release-stage-recipes-check", "release-contract-check"]
    assert [r["label"] for r in prepared["calls"]] == labels
    for call in prepared["calls"]:
        assert call["returncode"] == 0
        for role in ("stdout", "stderr"):
            assert {k: pin(data["preparation/" + call["label"] + "." + role])[k] for k in ("bytes", "sha256")} == call[role]
    wire = data["preparation/contract-producer-input.hiascg"]
    assert wire[:8] == b"HIASCG01"
    metadata_length, inventory_length, reserved = struct.unpack_from("<3Q", wire, 8)
    assert reserved == 0 and len(wire) == 32 + metadata_length + inventory_length
    metadata_raw = wire[32:32 + metadata_length]
    assert pin(metadata_raw)["git_blob"] == "8ac8cb06da978720e72bab5517159e95f23d7678"
    inventory = wire[32 + metadata_length:]
    assert inventory[:8] == b"HIASPI01" and struct.unpack_from("<Q", inventory, 8)[0] == 1897
    cursor, native_hashes = 16, {}
    for _ in range(1897):
        name_length, = struct.unpack_from("<Q", inventory, cursor)
        digest = inventory[cursor + 8:cursor + 40].hex()
        cursor += 40
        name = inventory[cursor:cursor + name_length].decode("ascii")
        cursor += name_length
        assert name not in native_hashes
        native_hashes[name] = digest
    assert cursor == len(inventory) and list(native_hashes) == sorted(native_hashes)
    authority_raw = (ROOT.parent / "nominal-publication-f24-authoring-v1/reference-inputs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes()
    authority_name = "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
    assert pin(authority_raw) == {k: before_map[authority_name][k] for k in ("bytes", "sha256", "git_blob")}
    assert before_map[authority_name] == after_map[authority_name]
    authority = parse(authority_raw)["paths"]
    assert set(native_hashes) == set(authority)
    for name, digest in native_hashes.items():
        assert digest == (before_map if name == CONTRACT else after_map)[name]["sha256"]
    contract_raw = data["preparation/native-contract-producer.stdout"]
    assert contract_raw == expected[CONTRACT]["content"].encode()
    assert pin(contract_raw) == expected[CONTRACT]["candidate"] == report["actual_generated_contract"]
    contract = parse(contract_raw)
    assert contract["source_identity"]["files"] == {name: digest for name, digest in native_hashes.items() if name != CONTRACT}
    assert report["original_contract_preserved_until_native_prepare"] and report["original_plan_preserved_until_native_prepare"]
    assert report["actual_generated_plan"] == expected[plan_name]["candidate"]
    assert report["contract_changed_leaves"] == [["source_identity", "files", plan_name]]
    assert payload["contract_changed_leaves"] == [plan_name]
    assert prepared["plan_regeneration_twice_exact"]
    assert prepared["source_bytes"] == 343429871
    assert report["source_before"] == pin(data["source-before.json"])
    assert report["source_after"] == pin(data["source-after.json"])
    assert report["changes_packet"] == pin(data["candidate-source-changes.json"])
    development = []
    for row in report["development_metadata_relocations"]:
        first, second = data[member_for_remote(row["to"])], data[member_for_remote(row["prepare_preserved_path"])]
        assert first == second and pin(first) == {k: row[k] for k in ("bytes", "sha256", "git_blob")}
        development.append({"path": row["from"], **pin(first), "both_actual_current_copies_full_bytes_equal": True})
    assert len(development) == 2
    transport_pin = pin((ARTIFACT / "transport-complete.json").read_bytes())
    member_pin = pin((ARTIFACT / "all-members.json").read_bytes())
    result = {"schema": "hepta.f25-native-source-authoring.independent-complete-data-reader.v1", "passed": True,
        "artifact_executed": False, "native_repeated": False, "whole_zip": pin(complete),
        "members": member_pin, "transport": transport_pin, "member_count": 289, "decoded_bytes": 47775742,
        "actual_author_report": pin(data["report.json"]), "actual_preparation_report": pin(data["preparation/report.json"]),
        "actual_all_source_before": pin(data["source-before.json"]), "actual_all_source_after": pin(data["source-after.json"]),
        "before_tree": BASE_TREE, "after_tree": AFTER_TREE, "before_files": 8600, "after_files": 8600,
        "before_bytes": 563788399, "after_bytes": 563857282, "changed_paths": sorted(changed_names),
        "owners": stages, "preseed_invocations": invocation_records, "prepare_calls": prepared["calls"],
        "native_contract": pin(contract_raw), "native_producer_input": pin(wire), "metadata": pin(metadata_raw),
        "native_inventory_count": len(native_hashes), "input_contract_digest_is_original_F24": True, "original_seven_bootstrap_root_images_preserved": True, "original_assembly_root_sha256": originals["hia-seed-assembly"]["sha256"], "source_control_methods": methods, "current_f24_nominal_eight_paths_preserved": preserved,
        "development_plans": development, "original_cold_requalified": False, "installed_requalified": False,
        "original_rc74_failure_relabelled": False, "source_authoring_qualified_only": True}
    result_pin = output("independent-result.json", result)
    print(json.dumps({"passed": True, "result": result_pin, "whole_zip": pin(complete), "members": 289,
                      "decoded_bytes": 47775742, "after_tree": AFTER_TREE, "native_repeated": False}, sort_keys=True))


if __name__ == "__main__":
    main()
