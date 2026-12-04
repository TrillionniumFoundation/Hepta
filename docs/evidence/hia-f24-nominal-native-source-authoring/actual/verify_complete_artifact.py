"""Independent data-only reader for the complete F24 source-authoring artifact."""
import base64
import hashlib
import json
from pathlib import Path, PurePosixPath
import struct
import zipfile

ROOT = Path(__file__).resolve().parent
ARTIFACT = ROOT / "complete-artifact"
REMOTE = "/home/qian-qi/HeptaRuntimeTasks/hia-f24-nominal-publication-a0c846c577cc-v1/source-authoring-v1/evidence"
BASE_TREE = "3bec677c931562458f2351f4bb98c9ef02bd0c32"
AFTER_TREE = "2de877afbc69f2f5dd81028499aec3d63f68014c"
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
    info = parse((ARTIFACT / "file-info.json").read_bytes())
    complete = bytearray()
    transport = []
    for number in range(112):
        stored_raw = (ARTIFACT / "raw-chunks" / (f"{number:04d}.json")).read_bytes()
        # The local apply_patch carrier adds exactly one final LF to the original
        # tool text. Remove that storage framing, preserving the original text.
        assert stored_raw.endswith(b"\n")
        raw = stored_raw[:-1]
        record = parse(raw)
        data = base64.b64decode(record["data_base64"], validate=True)
        assert record["offset"] == len(complete)
        assert record["next_offset"] == len(complete) + len(data)
        assert record["version"] == info["version"]
        assert hashlib.sha256(data).hexdigest() == record["chunk_sha256"]
        complete.extend(data)
        text = raw.decode()
        assert text.count(record["data_base64"]) == 1
        prefix, suffix = text.split(record["data_base64"])
        transport.append({"sequence": number, "offset": record["offset"], "bytes": len(data),
                          "chunk_sha256": record["chunk_sha256"], "version": record["version"],
                          "original_response": pin(raw), "raw_prefix": prefix, "raw_suffix": suffix,
                          "reconstruction": "raw_prefix + base64(zip[offset:offset+bytes]) + raw_suffix"})
    assert record["eof"]
    assert len(complete) == info["size"] == 7327838
    assert pin(complete)["sha256"] == info["sha256"] == "082d86035f9a058c0a9be37aed30a6b45d54a3b9b4fcf7afa68d53d819dbe21e"
    archive_path = ARTIFACT / "complete-evidence.zip"
    with archive_path.open("xb") as stream:
        stream.write(complete)
    members = []
    data = {}
    with zipfile.ZipFile(archive_path) as archive:
        assert len(archive.namelist()) == len(set(archive.namelist())) == 263
        for entry in archive.infolist():
            path = PurePosixPath(entry.filename)
            assert not path.is_absolute() and ".." not in path.parts and not entry.is_dir()
            raw = archive.read(entry)  # zipfile verifies each full member CRC.
            data[entry.filename] = raw
            target = ARTIFACT / "files" / entry.filename
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(raw)
            members.append({"path": entry.filename, "crc32": entry.CRC,
                            "mode": (entry.external_attr >> 16) & 0o7777, **pin(raw)})
    assert sum(r["bytes"] for r in members) == 45881266
    actual = {r["path"]: r for r in members}
    index = parse(data["evidence-index.json"])
    assert index["index_excludes_only_itself"] and index["file_count"] == 262
    assert index["bytes"] == 45810099
    assert set(actual) == {r["path"] for r in index["files"]} | {"evidence-index.json"}
    for row in index["files"]:
        assert {k: actual[row["path"]][k] for k in ("bytes", "sha256", "git_blob", "mode")} == {
            k: row[k] for k in ("bytes", "sha256", "git_blob", "mode")}
    report = parse(data["report.json"])
    assert report["passed"] is True and report["authoring_only"] is True
    for key in ("whole_cold_qualified", "whole_native_delivery_qualified", "installed_package_qualified", "target_or_successor_compiler_used"):
        assert report[key] is False
    assert pin(data["inputs/native_source_author.py"])["git_blob"] == "b1136b88d2966884d48cbfb4ff4a121671ba01da"
    assert data["inputs/payload.json"] == (ROOT / "review-final/payload.json").read_bytes()
    assert data["inputs/payload-carrier.json"] == (ROOT / "review-final/payload-carrier.json").read_bytes()
    payload = parse(data["inputs/payload.json"])
    expected = {r["path"]: r for r in payload["overlays"]}
    expected[CONTRACT] = payload["expected_contract_comparison_only"]
    before = parse(data["source-before.json"])
    after = parse(data["source-after.json"])
    assert len(before) == 8599 and len(after) == 8600
    assert sum(r["bytes"] for r in before) == 563683947
    assert sum(r["bytes"] for r in after) == 563788399
    assert git_tree(before) == BASE_TREE and git_tree(after) == AFTER_TREE
    source_tree = parse((ROOT / "reference-f23-full-tree.json").read_bytes())
    git_base = {r["path"]: r for r in source_tree if r["type"] == "blob"}
    assert set(git_base) == {r["path"] for r in before}
    for row in before:
        assert (row["mode"], row["git_blob"], row["bytes"]) == (
            git_base[row["path"]]["mode"], git_base[row["path"]]["sha"], git_base[row["path"]]["size"])
    before_map, after_map = ({r["path"]: r for r in rows} for rows in (before, after))
    changed_names = {name for name, row in after_map.items() if row != before_map.get(name)}
    assert changed_names == set(expected) and len(changed_names) == 9
    packet = parse(data["candidate-source-changes.json"])
    assert {r["path"] for r in packet["changed"]} == changed_names
    for row in packet["changed"]:
        name = row["path"]
        current = base64.b64decode(row["after_base64"], validate=True)
        assert current == expected[name]["content"].encode()
        assert pin(current) == expected[name]["candidate"]
        assert row["after"] == after_map[name]
        if row["before_base64"] is None:
            assert name == "tests/test_hia_core_publication_policy.py" and name not in before_map
        else:
            original = base64.b64decode(row["before_base64"], validate=True)
            assert pin(original) == expected[name]["before"]
            assert row["before"] == before_map[name]
    assert report["reference_checkout_before"] == report["reference_checkout_after"] == {
        "head": "9bc700ad066756e89f02071f6796804fd7fb21d9", "tree": BASE_TREE, "status": ""}
    stages = []
    for stage, label, budget in zip(report["stages"], ("nominal-source-controls", "native-preseed", "native-source-prepare"), (60, 180, 180), strict=True):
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
        cleanup = result["cleanup"]
        assert cleanup["complete"] and cleanup["observed_echild"] and cleanup["leader_reaped"]
        assert not cleanup["deadline_exceeded"] and not cleanup["errors"] and not cleanup["remaining_direct_children"]
        assert cleanup["elapsed_ns"] <= 3_000_000_000
        assert result["implementation_sha256"] == "36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"
        assert request["command"] == stage["argv"]
        assert request["env"]["TMPDIR"] == REMOTE + "/host-tmp"
        assert parse(data[label + ".stage.json"]) == stage
        stages.append({"label": label, "wrapper_elapsed_ns": stage["wrapper_elapsed_ns"],
                       "receipt": receipt, "request_pin": pin(request_raw), "stdout": pin(data[label + ".stdout"]),
                       "stderr": pin(data[label + ".stderr"])})
    preseed = parse(data["preseed/report.json"])
    assert preseed["passed"] and preseed["target_or_successor_compiler_used"] is False
    def member_for_remote(path):
        return str(PurePosixPath(path).relative_to(PurePosixPath(REMOTE)))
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
    authority = parse((ROOT / "reference-inputs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes())["paths"]
    assert set(native_hashes) == set(authority)
    for name, digest in native_hashes.items():
        assert digest == (before_map if name == CONTRACT else after_map)[name]["sha256"]
    contract_raw = data["preparation/native-contract-producer.stdout"]
    assert contract_raw == expected[CONTRACT]["content"].encode()
    assert pin(contract_raw) == expected[CONTRACT]["candidate"] == report["actual_generated_contract"]
    contract = parse(contract_raw)
    assert contract["source_identity"]["files"] == {name: digest for name, digest in native_hashes.items() if name != CONTRACT}
    assert report["original_contract_preserved_until_native_prepare"]
    development = []
    for row in report["development_metadata_relocations"]:
        first, second = data[member_for_remote(row["to"])], data[member_for_remote(row["prepare_preserved_path"])]
        assert first == second and pin(first) == {k: row[k] for k in ("bytes", "sha256", "git_blob")}
        development.append({"path": row["from"], **pin(first), "both_actual_current_copies_full_bytes_equal": True})
    assert len(development) == 2
    transport_pin = output("transport-complete.json", {"schema": "hepta.f24-complete-binary-read-response-reconstruction.v1",
        "whole_zip": pin(complete), "responses": transport, "full_original_responses_losslessly_reconstructable": True})
    member_pin = output("all-members.json", {"passed": True, "count": len(members), "bytes": sum(r["bytes"] for r in members),
        "whole_zip_independently_hashed": True, "all_member_crc_sha_git_checked": True, "members": members})
    result = {"schema": "hepta.f24-native-source-authoring.independent-complete-data-reader.v1", "passed": True,
        "artifact_executed": False, "native_repeated": False, "whole_zip": pin(complete),
        "members": member_pin, "transport": transport_pin, "member_count": 263, "decoded_bytes": 45881266,
        "actual_author_report": pin(data["report.json"]), "actual_preparation_report": pin(data["preparation/report.json"]),
        "actual_all_source_before": pin(data["source-before.json"]), "actual_all_source_after": pin(data["source-after.json"]),
        "before_tree": BASE_TREE, "after_tree": AFTER_TREE, "before_files": 8599, "after_files": 8600,
        "before_bytes": 563683947, "after_bytes": 563788399, "changed_paths": sorted(changed_names),
        "owners": stages, "preseed_invocations": invocation_records, "prepare_calls": prepared["calls"],
        "native_contract": pin(contract_raw), "native_producer_input": pin(wire), "metadata": pin(metadata_raw),
        "native_inventory_count": len(native_hashes), "input_contract_digest_is_original_F23": True,
        "development_plans": development, "original_cold_requalified": False, "installed_requalified": False,
        "original_rc74_failure_relabelled": False, "source_authoring_qualified_only": True}
    result_pin = output("independent-result.json", result)
    print(json.dumps({"passed": True, "result": result_pin, "whole_zip": pin(complete), "members": 263,
                      "decoded_bytes": 45881266, "after_tree": AFTER_TREE, "native_repeated": False}, sort_keys=True))


if __name__ == "__main__":
    main()
