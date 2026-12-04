"""Read the retained d01 formal CI artifact without executing a native image.

This diagnostic reconstructs original journal bytes and compares the two
recorded contract documents. It does not qualify an archive, build, or release.
"""
import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import struct
import zipfile


HEAD = "d01dbd7f25d0f25fc8b2594c7138f4ef4bf6b248"
ARCHIVE_BYTES = 25006467
ARCHIVE_SHA256 = "218f452f871482c23c3126f122d1712e3efd3cf7c50a9d324406f7bfe0022945"
PREFIX = "hia-formal-cold.native-cold/"
SOURCES = {
    "tools/hia_cold_qualification_journal.py":
        (1275, "0c5bf0d5e50c622c07fce0a8cf1e9c7234501b02e6695e7d162a54ec224ad6c5"),
    "tools/qualify_hia_cold_qualification_codec_lz.py":
        (15956, "d5efd66650d918b44b3592f060aa3bca553a86be9c5ac9b0d738ae88eecbc273"),
    "tools/generate_hia_cold_toolchain_build.py":
        (38085, "a84584cab2d91946cdaa2ee3bb9df807e67b89fbe6a584036bdcc2cbfd557cdb"),
    "tools/generate_hia_cold_master_archive.py":
        (21211, "0e1c7d4becd82716689417959aea0e9e0c5795035c8bb20e569598a765f8c333"),
    "examples/hia_bootstrap/worker_evaluate_full_capsule.hepta":
        (125383, "1a0a35e0875c55a489de5a75a16cffd8f74c4407430c4d7b24a22528db2c90d1"),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate original JSON field")
        result[key] = value
    return result


def source_functions(source):
    captured = {}
    for name, (size, digest) in SOURCES.items():
        raw = (source / name).read_bytes()
        require(len(raw) == size and sha256(raw).hexdigest() == digest,
                "source pin differs: " + name)
        captured[name] = raw
    codec_name = "tools/qualify_hia_cold_qualification_codec_lz.py"
    codec = ast.parse(captured[codec_name])
    nodes = [node for node in codec.body
             if isinstance(node, ast.FunctionDef) and node.name == "decode"]
    require(len(nodes) == 1 and not any(isinstance(node, (ast.Import, ast.ImportFrom))
            for node in ast.walk(nodes[0])), "exact pure decoder definition required")
    constants = {}
    for node in codec.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id in {"OLD", "NEW", "MAX_RAW", "MAX_ENCODED"}):
            constants[node.targets[0].id] = ast.literal_eval(node.value)
    require(constants == {"OLD": b"HIAQAZ01", "NEW": b"HIAQAZ02",
                          "MAX_RAW": 65504, "MAX_ENCODED": 65536}, "codec bounds differ")
    namespace = {"struct": struct, **constants}
    # Only this exact pure function definition is compiled. The module's native
    # image loader, ctypes classes, qualification driver, and main are not imported.
    exec(compile(ast.Module(body=nodes, type_ignores=[]), codec_name, "exec"), namespace)
    journal_name = "tools/hia_cold_qualification_journal.py"
    journal = ast.parse(captured[journal_name])
    definitions = [node for node in journal.body
                   if isinstance(node, ast.FunctionDef) and node.name == "journal_records"]
    require(len(definitions) == 1, "exact original journal reader required")
    reader_namespace = {"struct": struct}
    exec(compile(ast.Module(body=definitions, type_ignores=[]), journal_name, "exec"),
         reader_namespace)
    return namespace["decode"], reader_namespace["journal_records"], captured


def reconstruct(raw, decode):
    logical = bytearray()
    at = chunks = references = 0
    originals = {}
    while at < len(raw):
        require(len(raw) - at >= 32, "partial chunk header")
        magic, size, payload, mode = struct.unpack_from("<8s3Q", raw, at)
        end = at + 32 + payload
        require(end <= len(raw) and len(logical) + size <= 100000000,
                "chunk extent or diagnostic bound")
        if magic == b"HIAQAZ03":
            require(payload == 8 and mode == 3 and 1 <= size <= 65504,
                    "original reference header")
            target, = struct.unpack_from("<Q", raw, at + 32)
            require(target in originals and target < at and at - target >= 64,
                    "reference must name a prior original physical boundary")
            prior, prior_size = originals[target]
            require(len(prior) >= 64 and target + len(prior) <= at and prior_size == size,
                    "reference original extent or raw-size mismatch")
            part = decode(prior)
            references += 1
        else:
            part = decode(raw[at:end])
            originals[at] = (raw[at:end], size)
        require(len(part) == size, "reconstructed chunk extent")
        logical.extend(part)
        at = end
        chunks += 1
    require(at == len(raw), "original physical EOF")
    return bytes(logical), chunks, references


def inspect(archive, source):
    raw_archive = archive.read_bytes()
    require(pin(raw_archive) == {"bytes": ARCHIVE_BYTES, "sha256": ARCHIVE_SHA256},
            "original Actions artifact differs")
    decode, journal_records, sources = source_functions(source)
    with zipfile.ZipFile(archive) as zipped:
        members = zipped.infolist()
        require(len(members) == 108 and len({i.filename for i in members}) == len(members),
                "complete distinct original artifact members required")
        inventory = []
        for item in members:
            digest = sha256()
            length = 0
            with zipped.open(item) as stream:
                while part := stream.read(1 << 20):
                    length += len(part)
                    digest.update(part)
            require(length == item.file_size, "complete ZIP member EOF")
            inventory.append({"name": item.filename, "bytes": length,
                              "sha256": digest.hexdigest(), "crc32": item.CRC})
        require(sum(i["bytes"] for i in inventory) == 68198267,
                "original complete member extent")
        observer = json.loads(zipped.read(PREFIX[:-1] + ".observer/build.json"),
                              object_pairs_hook=unique_object)
        require(observer["source_head"] == HEAD and observer["passed"] is False,
                "original failed build identity")
        call = observer["calls"]
        require(len(call) == 1 and call[0]["label"] == "native-owner"
                and call[0]["returncode"] == 74 and call[0]["terminal"] is True,
                "original native-owner terminal differs")
        stages = []
        for number in range(6):
            receipt = zipped.read(PREFIX + f"toolchain/build-evidence/s{number}/driver.receipt")
            words = struct.unpack("<8s7Q", receipt)
            journal = zipped.read(PREFIX + f"toolchain/build-evidence/s{number}/evidence.hiaqj")
            require(words[0] == b"HIAQOK01" and words[3] == len(journal)
                    and receipt[32:] == sha256(journal).digest(), "original complete stage receipt")
            stages.append({"stage": number, "receipt": pin(receipt), "journal": pin(journal),
                           "executed_nodes": words[1]})
        physical = zipped.read(PREFIX + "toolchain/build-evidence/s6/evidence.hiaqj")
        logical, chunks, references = reconstruct(physical, decode)
        require(logical.startswith(b"HIAQJL01"), "logical reader must not import a native codec")
        rows = journal_records(logical)
        require(len(rows) == 36 and all(row["failure"] == 0 for row in rows),
                "original retained partial stage differs")
        require(rows[29]["op"] == 14 and rows[29]["id"] == 22
                and rows[35]["op"] == 1 and rows[35]["id"] == 19
                and rows[35]["payload"] == b"source-9", "recorded contract node identities")
        actual_raw, frozen_raw = rows[29]["result"], rows[35]["result"]
        actual = json.loads(actual_raw, object_pairs_hook=unique_object)
        frozen = json.loads(frozen_raw, object_pairs_hook=unique_object)
        actual_files = actual["source_identity"].pop("files")
        frozen_files = frozen["source_identity"].pop("files")
        require(actual == frozen and len(actual_files) == len(frozen_files) == 1897
                and set(actual_files) == set(frozen_files), "contract metadata or authority differs")
        changes = {name: {"actual_captured": actual_files[name],
                          "retained_contract": frozen_files[name]}
                   for name in sorted(actual_files) if actual_files[name] != frozen_files[name]}
        worker = "examples/hia_bootstrap/worker_evaluate_full_capsule.hepta"
        require(set(changes) == {worker}
                and changes[worker]["actual_captured"] == pin(sources[worker])["sha256"],
                "recorded change does not match the actual published source")
    return {"schema": "hepta.hia.d01-original-formal-first-cause.v1",
            "source_head": HEAD, "run_id": 47239617017, "job_id": 144727529278,
            "artifact_id": 15791440609, "artifact": pin(raw_archive),
            "complete_zip_members": inventory, "complete_member_crc_reads": True,
            "published_sources": {name: pin(raw) for name, raw in sources.items()},
            "original_observer": observer, "complete_stage_receipts": stages,
            "last_stage": {"physical": pin(physical), "logical": pin(logical),
                           "chunks": chunks, "reference_chunks": references,
                           "retained_nodes": len(rows), "last_retained_node": rows[-1]["index"],
                           "trusted_success_receipt_present": False},
            "contracts": {"native_produced": pin(actual_raw), "frozen": pin(frozen_raw),
                          "source_files_each": 1897, "all_other_metadata_equal": True,
                          "changed_inputs": changes},
            "interpretation": "The published stage_binding next compares the recorded native-produced contract with the frozen contract. Those complete recorded bytes disagree only at the modified Worker source digest. The partial journal is not a successful stage.",
            "repair_route": "Normal hia_native_cold_preseed and hia_native_cold_prepare, review and freeze every generated source, then a fresh original-budget qualification.",
            "native_images_executed_by_this_diagnostic": False,
            "native_archive_admission_reproduced": False,
            "whole_cold_or_release_qualified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = inspect(args.artifact, args.source)
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps({"output": str(args.output), **pin(args.output.read_bytes()),
                      "native_owner_exit": 74,
                      "changed_sources": list(result["contracts"]["changed_inputs"]),
                      "whole_cold_or_release_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
