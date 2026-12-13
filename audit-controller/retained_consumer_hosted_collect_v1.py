"""Collect the fixed consumer metadata originals; never upgrade a failed step."""
from __future__ import annotations
from copy import deepcopy
import hashlib, importlib.util, json, os, sys, traceback
from pathlib import Path
HERE = Path(__file__).resolve().parent
manifest_raw = (HERE / "method-manifest.json").read_bytes()
manifest_value = json.loads(manifest_raw)
context_path = HERE / "retained_consumer_hosted_common_v1.py"
context_raw = context_path.read_bytes()
pin = manifest_value["files"]["audit-controller/" + context_path.name]
if len(context_raw) != pin["bytes"] or hashlib.sha256(context_raw).hexdigest() != pin["sha256"]:
    raise SystemExit("reviewed metadata common module differs")
spec = importlib.util.spec_from_file_location("retained_hosted_common", context_path)
c = importlib.util.module_from_spec(spec); sys.modules[spec.name] = c; spec.loader.exec_module(c)
MAX_INLINE_BYTES = 16 << 20
MAX_MEMBERS = 128
CHUNK_BYTES = 3072

def emit(label, value):
    print(label + " " + json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False), flush=True)

def gen_identity(raw):
    value = c.identity(raw)
    return {"size": value["bytes"], "sha256": value["sha256"], "git_blob": value["git_blob"]}

def raw_json(path, maximum=16 << 20):
    raw, _ = c.read(path, maximum)
    return raw, c.parse(raw)

def validate_metadata(task, prepared_sha, plan, plan_raw, files, payload, base, authored, authority, environment, collection):
    c.require(not (task / "evidence/preparation/failure.json").exists(), "original preparation has failure")
    prepared_raw, prepared = raw_json(task / "evidence/prepared-source.json")
    c.require(c.identity(prepared_raw)["sha256"] == prepared_sha
        and prepared["schema"] == "hepta.audit.retained-bd2-hosted-materialized.v1"
        and prepared["status"] == "PREPARED_NOT_QUALIFIED" and prepared["environment"] == environment
        and prepared["consumer_parent"] == plan["consumer_parent"] and prepared["producer_source"] == plan["producer_source"]
        and prepared["authored_tree"] == c.AUTHORED_TREE and prepared["source_count"] == 3231
        and prepared["source_bytes"] == 84782050 and prepared["qualified"] is False,
        "actual same-run preparation identity differs")
    _, preparation = raw_json(task / "evidence/preparation/summary.json")
    c.require(preparation["status"] == "PREPARED" and preparation["prepared"] == c.reference(task / "evidence/prepared-source.json")
        and preparation["generation_binding"] == prepared["generation_binding"]
        and preparation["full_source_and_donor_unchanged"] is True
        and preparation["honest_private_git_identity"] is True and preparation["seconds"] <= 90,
        "original metadata preparation did not complete")
    repair_reference = prepared["python_mode_repair_receipt"]
    c.require(preparation["python_mode_repair_receipt"] == repair_reference
        and repair_reference["path"] == str(task / "evidence/preparation/python-mode-repair/receipt.json"),
        "original same-task Python mode receipt differs")
    repair = c.parse(c.original(repair_reference))
    c.require(repair["schema"] == "hepta.audit.fixed-owned-python-mode-repair.v1"
        and repair["status"] == "MODE_TIGHTENED_NOT_QUALIFIED" and repair["environment"] == environment
        and repair["chmod_attempted"] is True and repair["chmod_returned"] is True
        and repair["descriptor_closed"] is True and repair["exact_bytes_unchanged"] is True
        and repair["before"]["mode"] == (c.stat.S_IFREG | 0o777)
        and repair["after"]["mode"] == (c.stat.S_IFREG | 0o755)
        and repair["before"]["uid"] == environment["uid"] != 0
        and repair["before"]["nlink"] == 1 and repair["after"] == prepared["tools"]["python"]["stat"],
        "original exact0777-to0755 mode repair or actual tool binding differs")
    for key, name in (("before_bytes", "before.bin"), ("after_bytes", "after.bin"),
        ("before_record", "before.json"), ("after_record", "after.json")):
        c.require(repair[key]["path"] == str(task / "evidence/preparation/python-mode-repair" / name),
            "mode repair original escaped fixed task evidence")
        c.original(repair[key])
    before_python = c.original(repair["before_bytes"])
    c.require(before_python == c.original(repair["after_bytes"])
        and c.identity(before_python) == {key: prepared["tools"]["python"][key]
            for key in ("bytes", "sha256", "git_blob")},
        "mode repair original bytes differ from actual accepted Python")
    source = c.directory(Path(prepared["source"]))
    c.require(source == task / "Hepta" and prepared["source_HEAD_raw"] == c.HEAD_TEXT
        and prepared["source_HEAD_kind"] == "unborn_source_export", "source export identity is not published HEAD")
    c.same_git(source, prepared["source_raw_git"])
    c.require(c.original(prepared["source_raw_git"]["HEAD"]) == c.HEAD_TEXT.encode(), "source HEAD changed")
    for tool in prepared["tools"].values(): c.executable_unchanged(tool)
    c.require(Path(sys.executable).resolve() == Path(prepared["tools"]["python"]["path"]),
        "collector interpreter differs from actual generation")
    c.require(c.original(prepared["plan"]) == plan_raw, "prepared plan differs")
    for key, (_, size, sha, blob) in c.INPUTS.items():
        raw = c.original(prepared["inputs"][key])
        c.require(c.identity(raw) == {"bytes": size, "sha256": sha, "git_blob": blob},
            "original material identity changed")
    for name in ("metadata-plan.json", "method-manifest.json", "authored-input.json",
        "authored-source-inventory.json", "source-authority-paths.json", c.GENERATOR,
        "retained_consumer_hosted_common_v1.py", "retained_consumer_hosted_prepare_v1.py",
        "retained_consumer_hosted_collect_v1.py"):
        c.require(c.read(task / "materials" / name)[0] == files["audit-controller/" + name],
            "copied material changed")
    binding_raw = c.original(prepared["generation_binding"])
    binding = c.parse(binding_raw)
    generation = task / "evidence/official-generation"
    c.require(binding["source_root"] == str(source) and binding["output_directory"] == str(generation)
        and binding["enabled"] is True and binding["budgets"] == plan["metadata_limits"]["official_generation"]
        and binding["method_sha256"] == plan["inputs"]["generation_method"]["sha256"]
        and binding["consumer_parent"] == c.BASE and binding["consumer_parent_tree"] == c.BASE_TREE
        and binding["authored_tree"] == c.AUTHORED_TREE
        and binding["python"] == {"path": prepared["tools"]["python"]["path"],
            "uid": prepared["tools"]["python"]["uid"], "size": prepared["tools"]["python"]["bytes"],
            "sha256": prepared["tools"]["python"]["sha256"]},
        "actual generation binding differs")
    exit_raw, _ = c.read(task / "evidence/generation-entry.exit-code")
    stdout_raw, _ = c.read(task / "evidence/generation-entry.stdout")
    stderr_raw, _ = c.read(task / "evidence/generation-entry.stderr")
    c.require(exit_raw == b"0\n", "original generation process exit is not zero")
    summary_raw, summary = raw_json(generation / "generation-summary.json")
    c.require(c.parse(stdout_raw) == {"status": "PASS", "output": str(generation),
        "summary_sha256": c.identity(summary_raw)["sha256"]}, "actual generation stdout/summary differ")
    c.require(summary["status"] == "PASS" and summary["binding_sha256"] == c.identity(binding_raw)["sha256"]
        and summary["consumer_parent"] == c.BASE and summary["consumer_parent_tree"] == c.BASE_TREE
        and summary["authored_tree"] == c.AUTHORED_TREE and summary["whole_deadline_passed"] is True
        and 0 <= summary["whole_seconds"] <= 90 and summary["budgets"] == plan["metadata_limits"]["official_generation"]
        and summary["official_generator_invocations"] == 3 and summary["official_generation_rounds"] == 2
        and summary["source_difference_paths"] == [c.CONTRACT]
        and summary["official_generation_only"] is True
        and all(summary[key] is False for key in ("source_tests_executed", "native_images_executed",
            "solver_executed", "device_execution", "qualification_transfer")),
        "official metadata generation did not complete within its original bounds")
    c.require(len(summary["commands"]) == 3, "exact two rounds and check required")
    for i, row in enumerate(summary["commands"]):
        label = "official-contract-round-" + str(i + 1) if i < 2 else "official-contract-check"
        argv = [binding["python"]["path"], "-B", str(source / "tools/generate_hia_selfhost_contract.py")]
        if i == 2: argv.append("--check")
        c.require(row["label"] == label and row["argv"] == argv and row["status"] == "COMPLETED"
            and row["returncode"] == row["leader_returncode"] == 0 and row["timed_out"] is False
            and row["command_seconds"] == 30 and row["capture_cleanup_seconds"] == 3
            and 0 < row["effective_seconds"] <= 30 and row["elapsed_seconds"] <= row["effective_seconds"]
            and not row.get("cleanup_incomplete", False), "actual official generation command differs")
        for stream in ("stdout", "stderr"):
            raw, _ = c.read(generation / (label + "." + stream))
            c.require(gen_identity(raw) == row[stream], "original command raw stream differs")
    before_raw, before = raw_json(generation / "source-before.json")
    after_raw, after = raw_json(generation / "source-after.json")
    authored_raw = c.original(prepared["authored_source"])
    c.require(before == c.parse(authored_raw) and set(before) == set(authored)
        and c.tree(before) == c.AUTHORED_TREE, "actual generator source-before differs")
    c.require(summary["source_before"] == {"files": len(before), "bytes": sum(r["size"] for r in before.values()),
        "tree": c.AUTHORED_TREE, "map_sha256": c.identity(before_raw)["sha256"]}, "before summary map mismatch")
    c.require(set(after) == set(before)
        and [name for name in sorted(before) if before[name] != after[name]] == [c.CONTRACT],
        "generation changed source outside the contract")
    first, _ = c.read(generation / "contract-round-1.json")
    second, _ = c.read(generation / "contract-round-2.json")
    contract_raw, _ = c.read(source / c.CONTRACT)
    c.require(first == second == contract_raw and gen_identity(first) == summary["generated_contract"],
        "actual two official rounds and current contract are not byte-identical")
    old_contract_raw, _ = c.read(Path(prepared["donor"]["path"]) / c.CONTRACT)
    c.require(c.identity(old_contract_raw) == payload["derived_before"]
        and gen_identity(old_contract_raw) == summary["original_contract"], "original contract raw identity differs")
    old_contract = c.parse(old_contract_raw)
    wanted = deepcopy(old_contract)
    wanted["source_identity"]["files"] = {name: before[name]["sha256"] for name in authority}
    c.require(c.parse(first) == wanted and set(authority) - set(old_contract["source_identity"]["files"]) == {
        "tools/hia_arm64_scalar_subjects.py", "tests/test_hia_arm64_scalar_subjects.py"}
        and not set(old_contract["source_identity"]["files"]) - set(authority),
        "generated contract changed beyond exact source identity")
    source_after = c.snapshot(source, after)
    c.require(source_after == after and summary["source_after"] == {
        "files": len(after), "bytes": sum(row["size"] for row in after.values()),
        "tree": c.tree(after), "map_sha256": c.identity(after_raw)["sha256"]},
        "full current generated source differs")
    flat_raw, _ = c.read(generation / "consumer-source-sha256.json")
    c.require(c.parse(flat_raw) == {name: row["sha256"] for name, row in after.items()}
        and gen_identity(flat_raw) == summary["consumer_source_manifest"],
        "exact consumer flat SHA source map differs")
    expected_meta = {".git/" + name: {"size": pin["bytes"], "sha256": pin["sha256"]}
        for name, pin in prepared["source_raw_git"].items()}
    c.require(summary["live_metadata_before"] == summary["live_metadata_after"] == expected_meta,
        "generation live HEAD/index invariant differs")

    # The final contract is staged only in a copied private index. Live HEAD/index
    # keep the original authored identity, honestly distinct from a published commit.
    final_index = collection / "final-publication.index"
    c.create(final_index, c.original(prepared["source_raw_git"]["index"]))
    git = prepared["tools"]["git"]["path"]
    object_id = c.git(git, source, ["hash-object", "-w", "--no-filters", "--stdin"], stdin=contract_raw).decode().strip()
    c.require(object_id == after[c.CONTRACT]["git_blob"], "actual generated contract Git blob differs")
    index_row = (after[c.CONTRACT]["mode"] + " " + object_id + "\t" + c.CONTRACT).encode() + b"\0"
    c.git(git, source, ["update-index", "-z", "--index-info"], index=final_index, stdin=index_row)
    stages = c.stage_rows(c.git(git, source, ["ls-files", "--stage", "-z"], index=final_index))
    c.require(stages == {p: {"mode": r["mode"], "git_blob": r["git_blob"]} for p, r in after.items()},
        "complete final3231 stage map differs")
    final_tree = c.git(git, source, ["write-tree"], index=final_index).decode().strip()
    c.require(final_tree == c.tree(after), "actual final publication tree differs")
    changed = c.git(git, source, ["diff", "--cached", "--no-ext-diff", "--no-textconv", "--name-only", "-z", c.BASE_TREE],
        index=final_index).split(b"\0")
    publication_paths = sorted((*c.AUTHORED, c.CONTRACT))
    c.require(sorted(p.decode() for p in changed if p) == publication_paths, "exact seven final paths required")
    patch_raw = c.git(git, source, ["diff", "--cached", "--no-ext-diff", "--no-textconv", "--binary", "--full-index", c.BASE_TREE], index=final_index)
    publication = c.mkdir(task / "publication")
    rows = []
    for name in publication_paths:
        raw, _ = c.read(source / name)
        target = publication / name
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        c.create(target, raw, 0o700 if after[name]["mode"] == "100755" else 0o600)
        before_pin = None if name not in base else {
            "mode": base[name]["mode"], "size": base[name]["size"], "git_blob": base[name]["git_blob"]}
        rows.append({"path": name, "before": before_pin, "after": after[name], "raw": c.reference(target)})
    c.create(collection / "candidate.patch", patch_raw)
    c.create(collection / "full-source-manifest.json", after_raw)
    c.create(collection / "consumer-source-sha256.json", flat_raw)
    c.same_git(source, prepared["source_raw_git"])
    c.require(c.snapshot(source, after) == after, "final source changed during collection")
    c.same_git(Path(prepared["donor"]["path"]), prepared["donor"]["raw_git"])
    c.require(c.snapshot(Path(prepared["donor"]["path"]), base)
        == c.parse(c.original(prepared["donor"]["source_before"])), "original donor source changed")
    c.same_git(HERE.parent, prepared["controller"]["raw_git"])
    for tool in prepared["tools"].values(): c.executable_unchanged(tool)
    c.require(c.load_inputs(HERE)[0] == plan_raw and c.original(prepared["generation_binding"]) == binding_raw,
        "controller or generation binding changed during collection")
    return {"schema": "hepta.audit.retained-bd2-consumer-publication-projection.v1",
        "status": "METADATA_GENERATED_NOT_QUALIFIED", "controller": prepared["controller"],
        "environment": environment, "consumer_parent": plan["consumer_parent"], "producer_source": plan["producer_source"],
        "authored_tree": c.AUTHORED_TREE, "final_tree": final_tree, "files": len(after),
        "source_bytes": sum(r["size"] for r in after.values()), "actual_generated_product_commit": None,
        "source_HEAD_kind": "unborn_source_export", "live_index_tree": c.AUTHORED_TREE,
        "final_tree_index": c.reference(final_index), "live_HEAD_index_unchanged": True,
        "final_diff": c.reference(collection / "candidate.patch"),
        "full_source_manifest": c.reference(collection / "full-source-manifest.json"),
        "consumer_flat_source_manifest": c.reference(collection / "consumer-source-sha256.json"),
        "publication_files": rows, "publication_count": 7,
        "original_prepared": c.reference(task / "evidence/prepared-source.json"),
        "original_generation_summary": c.reference(generation / "generation-summary.json"),
        "original_generation_entry": {name: c.reference(task / "evidence" / ("generation-entry." + name))
            for name in ("stdout", "stderr", "exit-code")},
        "official_rounds": 2, "official_generator_invocations": 3,
        "source_authority": {"before": 1031, "after": len(authority), "derived_from_actual_official_output": True},
        "source_test_ids": plan["source_ids"], "source_tests_executed": False,
        "producer_22_objects": None, "worker_requests": None, "six_owner_manifest_pins": None,
        "actual_macos_result": None, "actual_android_result": None,
        "native_images_executed": False, "solver_executed": False, "device_execution": False, "qualified": False}

def main():
    c.require(len(sys.argv) == 4, "actual prepared SHA and original prepare/generate outcomes required")
    prepared_sha, prepare_outcome, generation_outcome = sys.argv[1:]
    outcomes = {"prepare": prepare_outcome, "generation": generation_outcome}
    c.require(all(x in ("success", "failure", "cancelled", "skipped") for x in outcomes.values()),
        "actual original step outcomes required")
    environment = c.observed_environment()
    plan_raw, plan, _, _, files, payload, base, authored, authority = c.load_inputs(HERE)
    task = c.directory(c.task_path())
    collection = c.mkdir(task / "evidence/collection"); c.OUT = collection
    projection = None; diagnostic = None
    try:
        c.require(all(x == "success" for x in outcomes.values()), "original metadata step not successful")
        c.require(len(prepared_sha) == 64 and all(x in "0123456789abcdef" for x in prepared_sha),
            "actual prepared SHA missing")
        projection = validate_metadata(task, prepared_sha, plan, plan_raw, files, payload,
            base, authored, authority, environment, collection)
        c.create(collection / "publication-projection.json", c.wire(projection))
    except BaseException as error:
        diagnostic = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
        with (collection / "validation-failure.json").open("xb") as stream:
            stream.write(c.wire({"status": "FAIL", "diagnostic": diagnostic, "original_step_outcomes": outcomes}))

    # Select only bounded task originals, never a .git object directory or all source.
    selected = set()
    for name in ("evidence/preparation/summary.json", "evidence/preparation/failure.json",
        "evidence/prepared-source.json", "evidence/generation-entry.stdout",
        "evidence/generation-entry.stderr", "evidence/generation-entry.exit-code",
        "evidence/official-generation/generation-summary.json",
        "evidence/collection/validation-failure.json", "evidence/collection/publication-projection.json",
        "evidence/collection/candidate.patch", "evidence/collection/full-source-manifest.json",
        "evidence/collection/consumer-source-sha256.json",
        "evidence/preparation/python-mode-repair/before.json",
        "evidence/preparation/python-mode-repair/after.json",
        "evidence/preparation/python-mode-repair/receipt.json"):
        if (task / name).exists(): selected.add(name)
    generation = task / "evidence/official-generation"
    if generation.is_dir():
        for name in ("official-contract-round-1", "official-contract-round-2", "official-contract-check"):
            for stream in ("stdout", "stderr"):
                if (generation / (name + "." + stream)).exists():
                    selected.add("evidence/official-generation/" + name + "." + stream)
    if projection is not None:
        selected.update("publication/" + row["path"] for row in projection["publication_files"])
    c.require(len(selected) <= MAX_MEMBERS, "original inline member count limit")
    members = {name: c.reference(task / c.safe(name)) for name in sorted(selected)}
    c.require(sum(pin["bytes"] for pin in members.values()) <= MAX_INLINE_BYTES, "original inline bytes limit")
    # Non-inline reports/indexes remain unchanged artifact-only originals, not reconstructed.
    artifact_only = {}
    for name in ("evidence/preparation/donor-before.json", "evidence/preparation/donor-after.json",
        "evidence/preparation/authored-source.json", "evidence/preparation/authored-candidate.patch",
        "evidence/official-generation/source-before.json", "evidence/official-generation/source-after.json",
        "evidence/official-generation/contract-round-1.json", "evidence/official-generation/contract-round-2.json",
        "evidence/preparation/python-mode-repair/before.bin",
        "evidence/preparation/python-mode-repair/after.bin"):
        if (task / name).exists(): artifact_only[name] = c.reference(task / name)
    status = "PASS" if projection is not None and diagnostic is None else "FAIL"
    receipt = {"schema": "hepta.audit.retained-bd2-metadata-inline.v1", "status": status,
        "original_step_outcomes": outcomes, "environment": environment,
        "scope": "METADATA_MATERIALIZATION_AND_ORIGINAL_PRESERVATION_ONLY",
        "files": members, "file_count": len(members), "raw_bytes": sum(pin["bytes"] for pin in members.values()),
        "artifact_only": artifact_only, "artifact_upload_not_observed_by_this_process": True,
        "diagnostic": diagnostic, "qualified": False, "source_tests_executed": False,
        "producer_22_objects": None, "actual_macos_result": None, "actual_android_result": None,
        "commands": c.COMMANDS, "tool_observations": c.TOOL_OBSERVATIONS}
    emit("HIA_RETAINED_CONSUMER_BEGIN", {k: v for k, v in receipt.items() if k not in ("files", "artifact_only", "commands")})
    for name, pin in members.items():
        raw = c.original(pin)
        emit("HIA_RETAINED_CONSUMER_FILE_BEGIN", {"path": name, **c.identity(raw)})
        for offset in range(0, len(raw), CHUNK_BYTES):
            c.remaining(); chunk = raw[offset:offset+CHUNK_BYTES]
            emit("HIA_RETAINED_CONSUMER_FILE_CHUNK", {"path": name, "offset": offset,
                "bytes": len(chunk), "base64": c.base64.b64encode(chunk).decode()})
        emit("HIA_RETAINED_CONSUMER_FILE_END", {"path": name, **c.identity(raw), "complete": True})
    for pin in members.values(): c.original(pin)
    c.require(c.load_inputs(HERE)[0] == plan_raw, "collector source inputs changed")
    c.remaining()
    receipt["seconds"] = __import__("time").monotonic()-c.START
    receipt_raw = c.wire(receipt)
    c.create(collection / "inline-originals.json", receipt_raw)
    emit("HIA_RETAINED_CONSUMER_END", {"status": status, "receipt": c.identity(receipt_raw),
        "files": members, "artifact_only": artifact_only, "qualified": False})
    c.remaining()
    return 0 if status == "PASS" else 1

if __name__ == "__main__":
    code = 1
    try: code = main()
    except BaseException as error:
        emit("HIA_RETAINED_CONSUMER_COLLECTION_ERROR", {"status": "FAIL",
            "type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc(),
            "qualification_executed": False})
    raise SystemExit(code)
