"""Read-only collection of two original successful producer batches.

This metadata operation never reissues an RPC, rebuilds an image/object or
runs a solver/target. The complete private process archive is distinct from
the small strict platform-consumer bundle; neither is an execution authority.
"""
import argparse
from pathlib import Path
import sys
import time
import traceback
import zipfile
from platform_producer_common import *


CAPTURED = {}


def remember(info):
    old = CAPTURED.get(info["path"])
    require(old is None or old == info, "original evidence custody changed between observations")
    CAPTURED[info["path"]] = info


def current_capture(ref, limit=MAX_RAW):
    raw, observed = exact_ref(ref, limit=limit)
    remember(observed)
    return raw


def terminal_capture(ref, expected_summary, output):
    raw = current_capture(ref, 2 << 20)
    value = document(raw)
    require(value.get("schema") == "hepta.audit.platform-parent-capture.v1"
            and value.get("actual_parent_exit_observed") is True
            and type(value.get("returncode")) is int and value["returncode"] == 0
            and value.get("timed_out") is False and value.get("output_complete") is True
            and value.get("transport_seconds") == 210
            and value.get("scope") == "fixed-reviewed-producer-command",
            "actual original parent capture is incomplete")
    stdout = current_capture(value["stdout"], 2 << 20)
    stderr = current_capture(value["stderr"], 2 << 20)
    printed = document(stdout)
    require(not stderr and printed.get("status") == "PASS"
            and printed.get("summary") == expected_summary,
            "actual original parent stdout/exit/summary binding")
    require(value["argv"][-2:] == ["--output", str(output)]
            or ["--output", str(output)] in [
                value["argv"][i:i + 2] for i in range(len(value["argv"]) - 1)],
            "parent capture output differs")
    return value


def collect(args):
    started = time.monotonic_ns()
    deadline = started + 90_000_000_000
    require(sys.dont_write_bytecode, "use -B")
    directory = Path(__file__).resolve().parent
    binding, _ = load_binding(args.binding, args.binding_sha256, directory, args.methods_sha256)
    preparation_ok(args.binding, args.binding_sha256, args.preparation_sha256)
    original, source, inputs = snapshot(binding["spec"], directory, args.methods_sha256, deadline)
    require(original == binding["snapshot"], "current source/inputs/method differ from original binding")
    raw_index, raw_index_info = read_file(args.batches, 2 << 20)
    require(digest(args.batches_sha256) and raw_index_info["sha256"] == args.batches_sha256,
            "original two-batch collection index")
    index = document(raw_index)
    require(type(index) is dict and set(index) == {"schema", "batches"}
            and index["schema"] == "hepta.audit.platform-original-batches.v1"
            and type(index["batches"]) is list and len(index["batches"]) == 2
            and [x["target"] for x in index["batches"]] == list(TARGETS),
            "ordered two original target captures")
    output = ordinary_absolute(str(args.output))
    require(not output.is_relative_to(Path(source["root"])) and not output.is_relative_to(directory),
            "collection output outside source/methods")
    output = new_directory(output)
    bundle = new_directory(output / "platform-subjects")
    summary = {"schema": "hepta.audit.six-owner-platform-collection.v1", "status": "FAIL",
               "producer_calls": 0, "target_calls": 0, "solver_calls": 0,
               "historical_continuous_custody_proved": False}
    try:
        manifest = {"schema": "hepta.hia.arm64-six-owner-platform-subjects.v1",
            "owner_profile": PROFILE,
            "producer_source": {"commit": COMMIT, "tree": TREE, "files": FILES,
                "bytes": SOURCE_BYTES,
                "manifest": save_relative(bundle, "source/full-source-map.json", source["map_raw"]),
                "source_snapshot_sha256": inputs["source_pins"]["source_snapshot_sha256"]},
            "owner_binding": inputs["owners"], "owner_manifests": {},
            "producer_anchors": [], "subjects": []}
        for role, body in inputs["manifest_bytes"].items():
            manifest["owner_manifests"][role] = save_relative(bundle, "owners/" + role + ".json", body)
        originals = []
        first_summary_ref = None
        from run_platform_producer import verify_streams
        for target, row in zip(TARGETS, index["batches"], strict=True):
            check_deadline(deadline)
            require(set(row) == {"target", "summary", "parent_capture"}, "closed original batch anchor")
            raw, summary_info = exact_ref(row["summary"], limit=4 << 20)
            remember(summary_info)
            value = document(raw)
            batch_root = private_directory(Path(row["summary"]["path"]).parent)
            require(Path(row["summary"]["path"]).name == "qualification-summary.json",
                    "original target summary path")
            capture = terminal_capture(row["parent_capture"], row["summary"], batch_root)
            require(value.get("schema") == "hepta.audit.six-owner-platform-producer.v1"
                    and value.get("status") == "PASS" and value["target"] == target
                    and value["binding_sha256"] == args.binding_sha256
                    and value["source_tree"] == TREE and value["source_files"] == FILES
                    and value["source_bytes"] == SOURCE_BYTES and value["objects"] == 11
                    and value["owner_binding"] == inputs["owners"]
                    and value["source_manifest_sha256"] == source["map_observation"]["sha256"]
                    and value["parent_publication_within_transport"] is True
                    and value["target_native_calls"] == value["solver_calls"] == 0,
                    "original successful target batch/current owners/source")
            if target == TARGETS[0]:
                require(value["prior"] is None, "Mac original prior")
                first_summary_ref = summary_info
            else:
                require(value["prior"] == first_summary_ref,
                        "Android must bind the exact original Mac summary/custody")
            owner_raw = current_capture(value["owned_result"], 4 << 20)
            owner_ok(document(owner_raw))
            require(sha256(owner_raw).hexdigest() == value["owned_result_sha256"],
                    "actual owner-return bytes differ")
            worker_raw = current_capture({key: value["worker_report"][key]
                                          for key in ("path", "bytes", "sha256")}, 8 << 20)
            worker = document(worker_raw)
            verify_streams(batch_root, worker)
            rows_raw = current_capture(value["subject_records"], 4 << 20)
            rows = document(rows_raw)
            require(rows == worker["subjects"] and len(rows) == 11
                    and sha256(rows_raw).hexdigest() == value["subject_records_sha256"],
                    "original complete subject rows")
            for item in rows:
                require(item["target"] == target, "target row mismatch")
                for key in reader(directory).ROW_FIELDS - {"name", "target"}:
                    descriptor = item[key]
                    original_path = child_path(batch_root / "subjects", descriptor["path"])
                    body, info = read_file(original_path, 8 << 20)
                    require(info["sha256"] == descriptor["sha256"] and len(body) == descriptor["bytes"],
                            "original retained subject bytes changed")
                    remember(info)
                    copied = save_relative(bundle, descriptor["path"], body)
                    require(copied == descriptor, "exported subject differs")
                manifest["subjects"].append(item)
            label = LABELS[TARGETS.index(target)]
            manifest["producer_anchors"].append({"target": target,
                "summary": save_relative(bundle, "anchors/" + label + "-summary.json", raw),
                "owner": save_relative(bundle, "anchors/" + label + "-owned.json", owner_raw),
                "installation": value["installation"], "profile_sha256": value["profile_sha256"]})
            originals.append({"summary": summary_info, "parent_capture": row["parent_capture"],
                              "actual_original_parent": capture})
        manifest_ref = save(bundle / "subjects.json", wire(manifest))
        from tools.qualify_hia_macos_arm64_scalar import fixtures, fixture_files
        validator = reader(directory)
        consumers = []
        for target in TARGETS:
            checked = validator.RetainedScalarSubjects(bundle / "subjects.json", manifest_ref["sha256"],
                target=target, consumer_source={name: item["sha256"] for name, item in source["map"].items()},
                workload=fixtures(), fixtures=fixture_files())
            consumers.append(checked.check())
        after, _, _ = snapshot(binding["spec"], directory, args.methods_sha256, deadline)
        require(after == original, "source/input/method custody changed during export")
        files = {}
        for path in sorted(bundle.rglob("*")):
            if path.is_dir():
                private_directory(path)
                continue
            data, info = read_file(path, 8 << 20)
            files[path.relative_to(bundle).as_posix()] = {"bytes": len(data), "sha256": info["sha256"]}
        require(len(files) <= 512 and sum(x["bytes"] for x in files.values()) <= 32 << 20,
                "bounded complete platform bundle")
        check_deadline(deadline)
        archive = output / "platform-subjects.zip"
        with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zipped:
            os.chmod(archive, 0o600)
            for name in files:
                body, _ = read_file(child_path(bundle, name), 8 << 20)
                zipped.writestr(name, body)
        archive_raw, archive_info = read_file(archive, 32 << 20)
        with zipfile.ZipFile(archive, "r") as zipped:
            require(len(zipped.infolist()) == len(files)
                    and {x.filename for x in zipped.infolist()} == set(files), "exact ZIP member set")
            for item in zipped.infolist():
                body = zipped.read(item)  # Full decompression and CRC.
                require(len(body) == files[item.filename]["bytes"]
                        and sha256(body).hexdigest() == files[item.filename]["sha256"],
                        "exported ZIP member bytes/CRC differ")
        for original_info in CAPTURED.values():
            check_deadline(deadline)
            _, current_info = read_file(original_info["path"])
            require(current_info == original_info, "original retained evidence changed during collection")
        current_archive, current_archive_info = read_file(archive, 32 << 20)
        require(current_archive == archive_raw and current_archive_info == archive_info,
                "ZIP custody changed during verification")
        check_deadline(deadline)
        summary.update(status="PASS", binding_sha256=args.binding_sha256,
            producer_commit=COMMIT, producer_tree=TREE, new_objects=22,
            original_target_results=originals, manifest=manifest_ref,
            zip={key: archive_info[key] for key in ("path", "bytes", "sha256")},
            files=files, consumer_checks=consumers, elapsed_seconds=(time.monotonic_ns()-started)/1e9,
            consumer_source_identity="producer package used for metadata checks only; device source remains separate",
            device_execution=False, publication_authority=False)
    except BaseException as exc:
        summary["error"] = {"type": type(exc).__name__, "message": str(exc),
                            "traceback": traceback.format_exc()}
    summary["within_metadata_deadline"] = time.monotonic_ns() < deadline
    if not summary["within_metadata_deadline"]:
        summary["status"] = "FAIL"
    ref = save_json(output / "collection-summary.json", summary)
    print(json.dumps({"status": summary["status"], "summary": ref}, sort_keys=True), flush=True)
    check_deadline(deadline)
    return 0 if summary["status"] == "PASS" else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binding", required=True, type=Path)
    parser.add_argument("--binding-sha256", required=True)
    parser.add_argument("--preparation-sha256", required=True)
    parser.add_argument("--methods-sha256", required=True)
    parser.add_argument("--batches", required=True, type=Path)
    parser.add_argument("--batches-sha256", required=True)
    parser.add_argument("--output", required=True, type=Path)
    return collect(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
