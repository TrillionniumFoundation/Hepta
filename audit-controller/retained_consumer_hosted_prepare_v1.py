"""Materialize the fixed six-file consumer patch; metadata only."""
from __future__ import annotations
import hashlib, importlib.util, json, os, shutil, sys, traceback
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
TASK = None
PREPARATION = None
REPORT = {"schema": "hepta.audit.retained-bd2-hosted-preparation.v1", "status": "FAIL",
    "qualification_executed": False, "source_tests_executed": False,
    "native_images_executed": False, "solver_executed": False, "device_execution": False}

def controller_identity(controller, binary, files, destination):
    before = c.git_metadata(controller)
    commit = c.git(binary, controller, ["rev-parse", "--verify", "HEAD"]).decode().strip()
    lineage = c.git(binary, controller, ["rev-list", "--parents", "-n", "1", "HEAD"]).decode().strip().split()
    c.require(commit == os.environ["GITHUB_SHA"] and lineage == [commit, c.CONTROLLER_PARENT],
        "actual controller must have the declared single ordinary parent")
    private_index = destination / "controller-observation.index"
    c.create(private_index, c.original(before["index"]))
    rows = c.stage_rows(c.git(binary, controller, ["ls-files", "--stage", "-z"], index=private_index))
    expected = {p: {"mode": "100644", "git_blob": c.identity(raw)["git_blob"]} for p, raw in files.items()}
    c.require(rows == expected, "closed actual controller stage map differs")
    tree = c.git(binary, controller, ["write-tree"], index=private_index).decode().strip()
    c.require(tree == c.tree(expected), "actual controller tree differs")
    c.same_git(controller, before)
    return {"commit": commit, "parent": c.CONTROLLER_PARENT, "tree": tree, "raw_git": before,
        "private_observation_index": c.reference(private_index)}

def main():
    global TASK, PREPARATION
    c.require(len(sys.argv) == 1, "no caller-selected source or method arguments")
    environment = c.observed_environment()
    (plan_raw, plan, manifest_raw, manifest, files, payload,
        base, authored, authority) = c.load_inputs(HERE)
    TASK = c.task_path()
    c.require(not TASK.exists() and not TASK.is_symlink(), "new one-shot metadata task required")
    c.mkdir(TASK)
    evidence = c.mkdir(TASK / "evidence")
    preparation = c.mkdir(evidence / "preparation"); c.OUT = preparation
    PREPARATION = preparation
    materials = c.mkdir(TASK / "materials")
    REPORT.update(environment=environment, budgets=plan["metadata_limits"]["prepare"],
        tool_observations=c.TOOL_OBSERVATIONS, actual_generated_tree=None)
    c.require(sys.executable and shutil.which("git"), "already-installed Python and Git required")
    python = c.tool(sys.executable, kind="python")
    git = c.tool(shutil.which("git"), kind="git")
    REPORT["tools"] = {"python": python, "git": git}
    REPORT["capacity"] = c.capacity(TASK)
    REPORT["python_version_stdout"] = c.command([python["path"], "--version"], TASK).decode()
    c.require(REPORT["python_version_stdout"].strip() == "Python 3.14.10", "actual selected interpreter version differs")
    REPORT["git_version_stdout"] = c.command([git["path"], "--version"], TASK).decode()
    controller = c.directory(HERE.parent)
    controller_record = controller_identity(controller, git["path"], files, preparation)
    REPORT["controller"] = controller_record

    donor = c.directory(controller.parent / "source-bd2")
    donor_git = c.git_metadata(donor)
    donor_commit = c.git(git["path"], donor, ["rev-parse", "--verify", "HEAD"]).decode().strip()
    donor_tree = c.git(git["path"], donor, ["rev-parse", "--verify", "HEAD^{tree}"]).decode().strip()
    c.require(donor_commit == c.BASE and donor_tree == c.BASE_TREE, "real published bd2 checkout required")
    donor_index = preparation / "donor-observation.index"
    c.create(donor_index, c.original(donor_git["index"]))
    stages = c.stage_rows(c.git(git["path"], donor, ["ls-files", "--stage", "-z"], index=donor_index))
    c.require(stages == {p: {"mode": r["mode"], "git_blob": r["git_blob"]} for p, r in base.items()},
        "donor complete3229 stage map differs")
    c.require(c.git(git["path"], donor, ["write-tree"], index=donor_index).decode().strip() == c.BASE_TREE,
        "observed donor index is not exact bd2")
    donor_before = c.snapshot(donor, base)
    c.require(sum(r["size"] for r in donor_before.values()) == 84710966, "actual donor denominator differs")
    c.create(preparation / "donor-before.json", c.wire(donor_before))

    source = c.mkdir(TASK / "Hepta")
    for name, row in sorted(donor_before.items()):
        raw, _ = c.read(donor / name)
        c.require(c.identity(raw)["sha256"] == row["sha256"], "donor changed while copying")
        target = source / name
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        c.create(target, raw, 0o700 if row["mode"] == "100755" else 0o600)
    c.require(c.snapshot(source, base) == donor_before, "independent single-link source copy differs")
    c.git(git["path"], source, ["init", "--quiet", "--object-format=sha1", "--template=",
        "--initial-branch=authoring/retained-bd2-consumer-a6095-v1"])
    c.require(c.write_index(git["path"], source, base) == c.BASE_TREE, "base tree materialization differs")
    base_meta = c.git_metadata(source)
    for row in payload["files"]:
        target = source / row["path"]; raw = row["content"].encode()
        if row["before"] is None:
            c.require(not target.exists() and not target.is_symlink(), "new authored path already exists")
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            c.create(target, raw)
        else:
            old, old_info = c.read(target)
            c.require(c.identity(old) == row["before"], "private source before bytes differ")
            temporary = target.with_name(target.name + ".retained-authoring-tmp")
            c.create(temporary, raw)
            c.require(c.signature(target.lstat()) == c.signature(old_info), "private before custody changed")
            os.replace(temporary, target)
        c.require(c.identity(c.read(target)[0]) == row["after"], "authored write differs")
    authored_rows = c.snapshot(source, authored)
    c.require(len(authored_rows) == 3231 and sum(r["size"] for r in authored_rows.values()) == 84782050,
        "complete authored denominator differs")
    c.require(c.write_index(git["path"], source, authored_rows) == c.AUTHORED_TREE,
        "authored semantic tree differs")
    metadata = c.git_metadata(source)
    c.require(c.original(metadata["HEAD"]) == c.HEAD_TEXT.encode(), "honest unborn source export HEAD required")
    actual_patch = c.git(git["path"], source, ["diff", "--cached", "--no-ext-diff", "--no-textconv", "--binary", "--full-index", c.BASE_TREE])
    changed = c.git(git["path"], source, ["diff", "--cached", "--no-ext-diff", "--no-textconv", "--name-only", "-z", c.BASE_TREE]).split(b"\0")
    c.require({p.decode() for p in changed if p} == set(c.AUTHORED), "only six authoring paths may change")
    c.create(preparation / "authored-candidate.patch", actual_patch)
    c.create(preparation / "authored-source.json", c.wire(authored_rows))
    c.same_git(source, metadata)

    for name in ("metadata-plan.json", "method-manifest.json", "authored-input.json",
        "authored-source-inventory.json", "source-authority-paths.json", c.GENERATOR):
        c.create(materials / name, files["audit-controller/" + name])
    for name in ("retained_consumer_hosted_common_v1.py",
        "retained_consumer_hosted_prepare_v1.py", "retained_consumer_hosted_collect_v1.py"):
        c.create(materials / name, files["audit-controller/" + name])
    generation_binding = {
        "schema": "hepta.audit.retained-bd2-consumer-generation.v1", "enabled": True,
        "consumer_parent": c.BASE, "consumer_parent_tree": c.BASE_TREE, "authored_tree": c.AUTHORED_TREE,
        "method_sha256": plan["inputs"]["generation_method"]["sha256"],
        "budgets": plan["metadata_limits"]["official_generation"],
        "source_root": str(source), "output_directory": str(evidence / "official-generation"),
        "python": {"path": python["path"], "size": python["bytes"], "sha256": python["sha256"], "uid": python["uid"]},
        "source_inventory": {"path": str(materials / "authored-source-inventory.json"),
            "size": plan["inputs"]["authored_inventory"]["bytes"], "sha256": plan["inputs"]["authored_inventory"]["sha256"]},
        "authority_paths": {"path": str(materials / "source-authority-paths.json"),
            "size": plan["inputs"]["authority_paths"]["bytes"], "sha256": plan["inputs"]["authority_paths"]["sha256"]},
        "live_metadata": {".git/" + name: {"size": pin["bytes"], "sha256": pin["sha256"]} for name, pin in metadata.items()},
    }
    binding_path = materials / "generation-binding.json"
    c.create(binding_path, c.wire(generation_binding))
    donor_after = c.snapshot(donor, base)
    c.require(donor_after == donor_before, "donor changed during materialization")
    c.create(preparation / "donor-after.json", c.wire(donor_after))
    c.same_git(donor, donor_git); c.same_git(source, metadata)
    c.require(c.snapshot(source, authored) == authored_rows, "authored source changed before generation")
    c.executable_unchanged(python); c.executable_unchanged(git)
    c.require(c.load_inputs(HERE)[0] == plan_raw, "frozen controller inputs changed")
    c.same_git(controller, controller_record["raw_git"])
    prepared = {
        "schema": "hepta.audit.retained-bd2-hosted-materialized.v1", "status": "PREPARED_NOT_QUALIFIED",
        "environment": environment, "controller": controller_record,
        "consumer_parent": plan["consumer_parent"], "producer_source": plan["producer_source"],
        "source": str(source), "source_HEAD_kind": "unborn_source_export",
        "source_HEAD_raw": c.HEAD_TEXT, "source_raw_git": metadata,
        "base_source_metadata_before_authored_writes": base_meta,
        "authored_tree": c.AUTHORED_TREE, "authored_source": c.reference(preparation / "authored-source.json"),
        "authored_patch": c.reference(preparation / "authored-candidate.patch"),
        "donor": {"path": str(donor), "commit": donor_commit, "tree": donor_tree,
            "raw_git": donor_git, "source_before": c.reference(preparation / "donor-before.json"),
            "source_after": c.reference(preparation / "donor-after.json"), "unchanged": True},
        "plan": c.reference(materials / "metadata-plan.json"),
        "manifest": c.reference(materials / "method-manifest.json"),
        "inputs": {name: c.reference(materials / info[0]) for name, info in c.INPUTS.items()},
        "generation_binding": c.reference(binding_path), "tools": {"python": python, "git": git},
        "source_count": 3231, "source_bytes": 84782050, "physical_modes": {"100644": 0o600, "100755": 0o700},
        "actual_generated_tree": None, "source_controls_executed": False,
        "producer_22_objects": None, "actual_macos_result": None, "actual_android_result": None,
        "qualification_transfer": False, "qualified": False,
    }
    prepared_path = evidence / "prepared-source.json"
    c.create(prepared_path, c.wire(prepared))
    REPORT.update(status="PREPARED", prepared=c.reference(prepared_path), generation_binding=c.reference(binding_path),
        full_source_and_donor_unchanged=True, honest_private_git_identity=True,
        commands=c.COMMANDS, seconds=__import__("time").monotonic()-c.START)
    c.remaining(); c.create(preparation / "summary.json", c.wire(REPORT))
    c.github_output("task", str(TASK))
    c.github_output("generation_binding", str(binding_path))
    c.github_output("prepared_sha256", c.identity(c.wire(prepared))["sha256"])
    print(json.dumps({"status": REPORT["status"], "prepared": REPORT["prepared"],
        "generation_binding": REPORT["generation_binding"]}, sort_keys=True), flush=True)
    c.remaining()
    return 0

if __name__ == "__main__":
    code = 1
    try: code = main()
    except BaseException as error:
        REPORT.update(status="FAIL", error_type=type(error).__name__, error=str(error),
            traceback=traceback.format_exc(), commands=c.COMMANDS,
            tool_observations=c.TOOL_OBSERVATIONS,
            seconds=__import__("time").monotonic()-c.START, actual_generated_tree=None)
        if PREPARATION is not None:
            try:
                c.directory(PREPARATION)
                failure = PREPARATION / "failure.json"
                fd = os.open(failure, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
                with os.fdopen(fd, "wb") as stream:
                    stream.write(c.wire(REPORT)); stream.flush(); os.fsync(stream.fileno())
            except BaseException as preservation_error:
                REPORT["failure_preservation_error"] = type(preservation_error).__name__ + ": " + str(preservation_error)
        print(json.dumps(REPORT, sort_keys=True), flush=True)
    raise SystemExit(code)
