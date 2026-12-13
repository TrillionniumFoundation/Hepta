"""Publish thirty exact derived files and one original summary as Git blobs.

This separate job never imports or executes generated/product source. A successful
metadata/collector job is required. GitHub contents:write is broader than this
program: its only remote operations are 31 fixed POST /git/blobs calls, after all
thirty source bodies and the one complete original summary have been verified.
The summary is evidence only and never enters the derived allowlist/product tree.
Root must independently GET all 31 objects before publishing a source-only product.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import ssl
import stat
import sys
import time
import urllib.error
import urllib.request

BASE = "8db8023332d1ad4fc3b1af75aceadcd3afc71905"
TREE = "e2a41f39647779a26fe9a32fb14b69111a8c5e43"
BRANCH = "refs/heads/audit/hia-core-fixture-repair-metadata-a6095"
REPOSITORY = "TrillionniumFoundation/Hepta"
ENDPOINT = "https://api.github.com/repos/TrillionniumFoundation/Hepta/git/blobs"
ALLOWED = [
    "docs/HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json",
    "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json",
    "docs/HIA_SELFHOST_CORE_SUPPORT.json",
    "docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json",
    "examples/hia_bootstrap/agent_data_json.hepta",
    "examples/hia_bootstrap/agent_journal.hepta",
    "examples/hia_bootstrap/agent_snapshot_json.hepta",
    "examples/hia_bootstrap/arm64_scalar_packet.hepta",
    "examples/hia_bootstrap/borrowed_module_frontend.hepta",
    "examples/hia_bootstrap/borrowed_module_linker.hepta",
    "examples/hia_bootstrap/borrowed_module_object.hepta",
    "examples/hia_bootstrap/composite_types.hepta",
    "examples/hia_bootstrap/core_admission.hepta",
    "examples/hia_bootstrap/core_json_frontend.hepta",
    "examples/hia_bootstrap/core_patch.hepta",
    "examples/hia_bootstrap/core_workspace_facts.hepta",
    "examples/hia_bootstrap/core_workspace_json.hepta",
    "examples/hia_bootstrap/core_workspace_materialize.hepta",
    "examples/hia_bootstrap/function_shape.hepta",
    "examples/hia_bootstrap/json_canonical.hepta",
    "examples/hia_bootstrap/json_decode.hepta",
    "examples/hia_bootstrap/json_preflight.hepta",
    "examples/hia_bootstrap/nominal_json.hepta",
    "examples/hia_bootstrap/program_shape.hepta",
    "examples/hia_bootstrap/scalar_helper_module_frontend.hepta",
    "examples/hia_bootstrap/scalar_helper_module_object.hepta",
    "examples/hia_bootstrap/selfhost_keyword_bundle_packer.hepta",
    "examples/hia_bootstrap/selfhost_keyword_core.hepta",
    "examples/hia_bootstrap/selfhost_keyword_table.hepta",
    "examples/hia_bootstrap/worker_request.hepta"
]
SUMMARY_PATH = "evidence/metadata-attempt01/summary.json"
START = time.monotonic()
DEADLINE = START + 60.0
MAX_FILE = 16 * 1024 * 1024
MAX_READ = 32 * 1024 * 1024
MAX_RESPONSE = 16 * 1024
OUT = None
READS = {}
TOTAL = 0
ATTEMPTS = []
STATE = {"status": "INCOMPLETE", "scope": "ORIGINAL_DERIVED_SOURCE_AND_SUMMARY_GIT_BLOBS_ONLY",
         "qualification_pass": False, "source_code_executed": False,
         "refs_commits_trees_mutated": False, "root_full_get_required": True,
         "remote_blob_body_independently_read": False}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def remaining(limit=None):
    value = DEADLINE - time.monotonic()
    require(value > 0, "fixed publisher60-second deadline exhausted")
    return value if limit is None else min(value, limit)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()

def wire(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("utf-8")

def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON object member")
        result[key] = value
    return result

def document(raw):
    def invalid(value):
        raise ValueError("nonfinite JSON number")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs,
                      parse_constant=invalid)

def identity(raw):
    return {"bytes": len(raw), "sha256": sha(raw), "git_blob": blob(raw)}

def create(path, raw):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with path.open("xb") as stream:
        require(stream.write(raw) == len(raw), "incomplete original evidence write")

def relative(name):
    require(type(name) is str and name and "\0" not in name and "\\" not in name,
            "invalid relative artifact member")
    value = PurePosixPath(name)
    require(not value.is_absolute() and value.as_posix() == name
            and all(part not in ("", ".", "..", ".git") for part in value.parts),
            "unsafe artifact member")
    return name

def regular(path, limit=MAX_FILE):
    remaining()
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path,
            "canonical ordinary publisher input required")
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_uid == os.geteuid()
            and before.st_nlink == 1 and not before.st_mode & 0o022
            and 0 <= before.st_size <= limit, "owned bounded publisher file required")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb") as stream:
        opened = os.fstat(stream.fileno())
        raw = stream.read(limit + 1)
        after = os.fstat(stream.fileno())
    final = path.lstat()
    state = lambda value: (value.st_dev, value.st_ino, value.st_mode, value.st_uid,
                          value.st_nlink, value.st_size, value.st_mtime_ns, value.st_ctime_ns)
    require(state(before) == state(opened) == state(after) == state(final)
            and len(raw) == before.st_size, "publisher input changed while reading")
    remaining()
    return raw, state(final)

def member(root, name):
    global TOTAL
    path = root / relative(name)
    parent = path.parent
    while True:
        info = parent.lstat()
        require(stat.S_ISDIR(info.st_mode) and not parent.is_symlink()
                and info.st_uid == os.geteuid() and not info.st_mode & 0o022,
                "artifact parent is not an owned ordinary directory")
        if parent == root:
            break
        require(parent.is_relative_to(root), "artifact member escaped its root")
        parent = parent.parent
    raw, state = regular(path)
    key = str(path)
    if key in READS:
        require(READS[key]["identity"] == identity(raw) and READS[key]["stat"] == state,
                "artifact input changed between reads")
    else:
        TOTAL += len(raw)
        require(TOTAL <= MAX_READ, "fixed complete read budget exceeded")
        READS[key] = {"identity": identity(raw), "stat": state}
    return raw

def ref_bytes(root, old_task, reference):
    require(type(reference) is dict and set(reference) == {"path", "bytes", "sha256"},
            "original absolute path/bytes/SHA reference required")
    old = PurePosixPath(reference["path"])
    require(old.is_absolute() and old.as_posix() == reference["path"]
            and old.is_relative_to(old_task), "original reference escaped its original task")
    raw = member(root, old.relative_to(old_task).as_posix())
    require(len(raw) == reference["bytes"] and sha(raw) == reference["sha256"],
            "original referenced bytes differ after artifact transport")
    return raw

def tree_hash(source):
    root = {}
    for name, row in source.items():
        parts = relative(name).split("/")
        require(row["mode"] in ("100644", "100755")
                and re.fullmatch("[0-9a-f]{40}", row["git_blob"]),
                "invalid source tree entry")
        node = root
        for part in parts[:-1]:
            node = node.setdefault(part, {})
            require(type(node) is dict, "file/directory tree collision")
        require(parts[-1] not in node, "duplicate source tree entry")
        node[parts[-1]] = (row["mode"], row["git_blob"])
    def visit(node):
        data = bytearray()
        for name, value in sorted(node.items(), key=lambda item:
                                  (item[0] + ("/" if type(item[1]) is dict else "")).encode("utf-8")):
            mode, digest = ("40000", visit(value)) if type(value) is dict else value
            data.extend((mode + " " + name).encode("utf-8") + b"\0" + bytes.fromhex(digest))
        return hashlib.sha1(b"tree " + str(len(data)).encode("ascii") + b"\0" + bytes(data)).hexdigest()
    return visit(root)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, newurl):
        raise ValueError("fixed publisher refuses HTTP redirects")

def main():
    global OUT
    require(os.environ.get("GITHUB_ACTIONS") == "true"
            and os.environ.get("GITHUB_REPOSITORY") == REPOSITORY
            and os.environ.get("GITHUB_EVENT_NAME") == "push"
            and os.environ.get("GITHUB_REF") == BRANCH
            and os.environ.get("GITHUB_JOB") == "publish_derived",
            "exact independent publisher job required")
    require(sys.version_info[:3] == (3, 14, 10) and sys.flags.isolated == 1
            and sys.dont_write_bytecode and platform.system() == "Linux"
            and platform.machine() == "x86_64", "isolated pinned hosted Python required")
    require(type(BASE) is str and re.fullmatch("[0-9a-f]{40}", BASE),
            "actual source commit remains unbound")
    run = os.environ["GITHUB_RUN_ID"]
    attempt = os.environ["GITHUB_RUN_ATTEMPT"]
    commit = os.environ["GITHUB_SHA"]
    require(run.isdecimal() and attempt.isdecimal()
            and re.fullmatch("[0-9a-f]{40}", commit), "actual controller/run/attempt required")
    require(os.environ["METADATA_JOB_RESULT"] == "success"
            and os.environ["METADATA_STEP_OUTCOME"] == "success"
            and os.environ["COLLECTOR_STEP_OUTCOME"] == "success",
            "independent original metadata and collector success required")
    artifact_id = os.environ["ORIGINAL_ARTIFACT_ID"]
    require(artifact_id.isdecimal() and int(artifact_id) > 0, "one actual artifact ID required")
    for key in ("ORIGINAL_INPUT_SHA", "ORIGINAL_RECEIPT_SHA", "ORIGINAL_MAP_SHA", "ORIGINAL_PROJECTION_SHA"):
        require(re.fullmatch("[0-9a-f]{64}", os.environ[key]), "original job output digest required")
    require(re.fullmatch("[0-9a-f]{40}", os.environ["ORIGINAL_CANDIDATE_TREE"]),
            "original job output tree required")
    os.umask(0o077)
    temporary = Path(os.environ["RUNNER_TEMP"])
    require(temporary.is_absolute() and temporary.resolve(strict=True) == temporary,
            "ordinary hosted temporary root required")
    require(len(sys.argv) == 2, "one exact downloaded artifact root required")
    root = Path(sys.argv[1])
    require(root == temporary / ("hepta-integrated-publisher-input-" + run + "-" + attempt)
            and root.is_dir() and root.resolve(strict=True) == root,
            "exact fresh downloaded artifact root required")
    OUT = temporary / ("hepta-integrated-publisher-evidence-" + run + "-" + attempt)
    require(not OUT.exists(), "fresh publisher evidence directory required")
    OUT.mkdir(mode=0o700)
    token = os.environ.pop("HIA_BLOB_PUBLISH_TOKEN", None)
    require(type(token) is str and token and "\r" not in token and "\n" not in token,
            "step-local publication token required")
    controller = Path(__file__).resolve().parent
    manifest_raw = regular(controller / "method-manifest.json", 65536)[0]
    manifest = document(manifest_raw)
    policy = manifest["publisher"]
    require(manifest["enabled"] is True and policy["enabled"] is True
            and manifest["published_parent"] == manifest["controller_commit_parent"] == BASE
            and manifest["published_parent_tree"] == TREE
            and manifest["official_generated_paths"] == policy["allowed_paths"] == ALLOWED
            and manifest["authored_paths"] == []
            and policy["endpoint"] == ENDPOINT and policy["http_method"] == "POST"
            and policy["retries"] == 0 and policy["deadline_seconds"] == 60
            and policy["cleanup_seconds"] == 3
            and policy["source_blob_requests"] == 30 and policy["evidence_blob_requests"] == 1
            and policy["maximum_requests"] == 31 and policy["evidence_paths"] == [SUMMARY_PATH]
            and policy["summary_excluded_from_product_source"] is True
            and SUMMARY_PATH not in ALLOWED, "exact enabled thirty-source-plus-summary policy required")
    require(identity(regular(Path(__file__).resolve())[0]) ==
            {key: policy["method"][key] for key in ("bytes", "sha256", "git_blob")},
            "publisher method differs from reviewed controller")
    require(member(root, "frozen-inputs/controller-method-manifest.json") == manifest_raw,
            "original generation controller manifest differs")
    controller_entries = {}
    for name, row in manifest["methods"].items():
        raw = regular(controller / name)[0]
        require(identity(raw) == {key: row[key] for key in ("bytes", "sha256", "git_blob")}
                and member(root, "methods/" + name) == raw, "original method bytes differ")
        controller_entries["audit-controller/" + name] = {"mode": "100644", "git_blob": row["git_blob"]}
    publisher_path = "audit-controller/github_integrated_publish_blobs_v1.py"
    require(policy["method"]["path"] == publisher_path, "exact publisher path required")
    controller_entries[publisher_path] = {"mode": "100644", "git_blob": policy["method"]["git_blob"]}
    controller_entries["audit-controller/method-manifest.json"] = {"mode": "100644", "git_blob": blob(manifest_raw)}
    workflow = manifest["workflow"]
    workflow_raw = regular(controller.parent / relative(workflow["path"]))[0]
    require(identity(workflow_raw) == {key: workflow[key] for key in ("bytes", "sha256", "git_blob")},
            "actual workflow bytes differ")
    controller_entries[workflow["path"]] = {"mode": "100644", "git_blob": workflow["git_blob"]}
    sealed = {}
    for role, row in manifest["sealed_controller_inputs"].items():
        raw = regular(controller.parent / relative(row["path"]))[0]
        require(identity(raw) == {key: row[key] for key in ("bytes", "sha256", "git_blob")},
                "sealed controller input differs")
        sealed[role] = raw
        controller_entries[row["path"]] = {"mode": "100644", "git_blob": row["git_blob"]}
    require(len(controller_entries) == 9, "exact nine-file controller required")
    actual_controller_tree = tree_hash(controller_entries)
    controller_commit = member(root, "evidence/preparation/controller-commit-original.bin")
    require(hashlib.sha1(b"commit " + str(len(controller_commit)).encode("ascii") +
                        b"\0" + controller_commit).hexdigest() == commit,
            "actual original controller commit differs")
    header = controller_commit.split(b"\n\n", 1)[0].split(b"\n")
    require([line[7:].decode("ascii") for line in header if line.startswith(b"parent ")] == [BASE]
            and [line[5:].decode("ascii") for line in header if line.startswith(b"tree ")] == [actual_controller_tree],
            "actual controller tree or sole source parent differs")
    config_raw = member(root, "frozen-inputs/metadata-input.json")
    require(sha(config_raw) == os.environ["ORIGINAL_INPUT_SHA"], "original frozen input differs")
    config = document(config_raw)
    original = document(sealed["authoring"])
    runtime_fields = {"status", "enabled", "parent_binding_finalized", "environment_binding_finalized",
        "unresolved_environment_fields", "path_status", "donor_index_tree", "environment_constraints",
        "donor", "base_manifest_path", "donor_head_sha256", "donor_index_sha256", "tool_identities",
        "candidate", "output", "method_sha256", "launcher_sha256", "workload_path", "owner_path",
        "task_parent", "execution_environment"}
    require({key for key in set(config) | set(original) if config.get(key) != original.get(key)}
            <= runtime_fields and config["enabled"] is True
            and config["parent_binding_finalized"] is True
            and config["environment_binding_finalized"] is True
            and config["parent_source_binding_finalized"] is True
            and config["base_commit"] == BASE and config["base_tree"] == TREE
            and config["changes"] == [] and config["authoring_paths"] == []
            and config["derived_paths"] == config["allowed_source_changes"] == ALLOWED,
            "original runtime adaptation changed reviewed source or publication scope")
    environment = config["execution_environment"]
    require(environment["controller_commit"] == commit
            and environment["controller_tree"] == actual_controller_tree
            and environment["controller_parent"] == BASE
            and environment["repository"] == REPOSITORY
            and environment["run_id"] == run and environment["run_attempt"] == attempt,
            "artifact belongs to another original metadata run")
    old_task = PurePosixPath(config["candidate"]).parent
    require(old_task.is_absolute() and old_task.name == "hepta-integrated-source-github-metadata-" + run + "-" + attempt
            and config["candidate"] == str(old_task / "Hepta-metadata-attempt01")
            and config["output"] == str(old_task / "evidence/metadata-attempt01"),
            "exact original generation task paths required")
    receipt_raw = member(root, "evidence/transport/inline-originals.json")
    require(sha(receipt_raw) == os.environ["ORIGINAL_RECEIPT_SHA"], "original successful collector receipt differs")
    receipt = document(receipt_raw)
    require(receipt["status"] == "PASS" and receipt["metadata_original_pass"] is True
            and receipt["github_metadata_step_outcome"] == "success"
            and receipt["source_parent"] == BASE and receipt["parent_tree"] == TREE
            and receipt["controller_commit"] == commit and receipt["controller_tree"] == actual_controller_tree
            and receipt["run_id"] == run and receipt["run_attempt"] == attempt
            and receipt["publication_file_count"] == 30
            and receipt["qualification_pass"] is False
            and receipt["selected_preservation_complete"] is True
            and receipt["all_original_files_still_retained"] is True,
            "original collector did not accept exact metadata-only publication")
    inventory_raw = member(root, "evidence/transport/retained-original-inventory.json")
    require(identity(inventory_raw) == receipt["retained_original_inventory"], "original raw inventory differs")
    inventory = document(inventory_raw)["files"]
    md = "evidence/metadata-attempt01/"
    def original_file(name):
        raw = member(root, name)
        require(identity(raw) == inventory[name], "original inventoried file differs")
        return raw
    summary_raw = original_file(SUMMARY_PATH)
    summary = document(summary_raw)
    launcher = document(original_file(md + "launcher-summary.json"))
    owner_raw = original_file(md + "owned-result.json")
    owner = document(owner_raw)
    formal_raw = original_file(md + "process-owner.json")
    formal = document(formal_raw)
    request_raw = original_file(md + "process-owner.json.request.json")
    request = document(request_raw)
    require(summary["status"] == launcher["status"] == "PASS"
            and summary["scope"] == "METADATA_ONLY_NOT_QUALIFICATION"
            and summary["tests_executed"] == summary["compiler_executions"] == 0
            and summary["native_qualification"] is False and summary["cold_qualification"] is False
            and summary["solver_qualification"] is False and summary["qualification_pass"] is False
            and summary["generation_rounds"] == 2 and summary["generation_commands"] == 54
            and summary["idempotent"] is True and summary["prior_qualification_inherited"] is False,
            "original metadata scope or two-round result differs")
    require(launcher["input_sha256"] == sha(config_raw)
            and launcher["methods_unchanged"] is True
            and launcher["method_before"] == launcher["method_after"]
            and ref_bytes(root, old_task, launcher["owned"]) == owner_raw
            and ref_bytes(root, old_task, launcher["summary"]) == summary_raw,
            "original launcher chain differs")
    require({key: value for key, value in owner.items()
             if key not in ("supervisor_returncode", "receipt_sha256")} == formal
            and owner["receipt_sha256"] == sha(formal_raw)
            and formal["request_sha256"] == sha(request_raw)
            and formal["implementation_sha256"] == request["implementation_sha256"] == config["owner_sha256"]
            and request["command"][1:] == ["-I", "-B", config["workload_path"],
                str(old_task / "frozen-inputs/metadata-input.json"), sha(config_raw)]
            and request["qualification_seconds"] == owner["qualification_seconds"] == 180
            and request["cleanup_seconds"] == owner["cleanup_seconds"] == 3
            and owner["status"] == "OWNED_PROCESS_COMPLETED"
            and owner["returncode"] == owner["supervisor_returncode"] == 0
            and owner["timed_out"] is False and owner["exit_observed_before_deadline"] is True
            and owner["cleanup"]["complete"] is True and owner["cleanup"]["leader_reaped"] is True
            and owner["cleanup"]["observed_echild"] is True,
            "original metadata owner/request/deadline differs")
    for command in summary["commands"]:
        require(command["returncode"] == 0 and command["timed_out"] is False,
                "original metadata command failed")
        ref_bytes(root, old_task, command["stdout"])
        ref_bytes(root, old_task, command["stderr"])
    freeze = document(original_file(md + "candidate-freeze.json"))
    projection_raw = original_file(md + "publication-projection.json")
    projection = document(projection_raw)
    source_raw = original_file(md + "full-source-manifest.json")
    source = document(source_raw)
    require(sha(source_raw) == os.environ["ORIGINAL_MAP_SHA"]
            and sha(projection_raw) == os.environ["ORIGINAL_PROJECTION_SHA"]
            and ref_bytes(root, old_task, freeze["source_manifest"]) == source_raw
            and ref_bytes(root, old_task, freeze["publication_projection"]) == projection_raw
            and summary["candidate"] == freeze, "original frozen source/projection differs")
    base_raw = member(root, "frozen-inputs/base-source-manifest.json")
    require(base_raw == sealed["base_manifest"], "original published source map differs")
    base = document(base_raw)
    changed = sorted(name for name, row in source.items() if row != base.get(name))
    require(len(base) == config["base_file_count"] == 3303 and tree_hash(base) == TREE
            and len(source) == config["expected_candidate_file_count"] == freeze["source_count"] == 3303
            and set(source) == set(base) | set(ALLOWED)
            and all(source[name] == base[name] for name in base if name not in ALLOWED)
            and set(changed) <= set(ALLOWED)
            and changed == freeze["changed_paths"] == projection["changed_paths"]
            and freeze["tree"] == projection["candidate_tree"] == os.environ["ORIGINAL_CANDIDATE_TREE"] == tree_hash(source)
            and freeze["source_bytes"] == sum(row["size"] for row in source.values())
            and freeze["publication_paths"] == projection["publication_paths"] == ALLOWED
            and set(projection["files"]) == set(ALLOWED)
            and freeze["closure_file_count"] == 1103
            and freeze["actual_runtime_pair"] is None, "exact full source tree/publication boundary differs")
    require(original_file(md + "generation-round-1.json") == source_raw
            and original_file(md + "generation-round-2.json") == source_raw,
            "actual complete generation maps differ")
    deferred = document(original_file(md + "deferred-source-qualification.json"))
    require(deferred == summary["core_source_qualification"]
            and deferred["status"] == "DEFERRED_TO_ORIGINAL_SOURCE_CI"
            and deferred["result"] == "PENDING" and deferred["accepted_as_pass"] is False
            and deferred["executed_by_metadata"] is False, "Core deferral was upgraded")
    files = []
    for name in ALLOWED:
        raw = original_file("Hepta-metadata-attempt01/" + name)
        row = source[name]
        require(row == {"mode": "100644", "size": len(raw), "sha256": sha(raw), "git_blob": blob(raw)}
                and projection["files"][name] == {**row, "artifact_relative_path": "Hepta-metadata-attempt01/" + name},
                "exact original generated file bytes/mode differ")
        text = raw.decode("utf-8")
        require(text.encode("utf-8") == raw, "generated source is not exact UTF-8")
        files.append((name, raw, text, row))
    # Separate evidence post: preserve the original summary UTF-8 byte string,
    # including exact integer spelling and its final LF. Do not reserialize it.
    summary_text = summary_raw.decode("utf-8")
    require(summary_text.encode("utf-8") == summary_raw, "original summary is not exact UTF-8")
    summary_identity = identity(summary_raw)
    posts = [("official_generated_source", name, "Hepta-metadata-attempt01/" + name,
              raw, text, row) for name, raw, text, row in files]
    posts.append(("original_metadata_summary", SUMMARY_PATH, SUMMARY_PATH,
                  summary_raw, summary_text, summary_identity))
    require(len(files) == 30 and len(posts) == 31
            and [name for role, name, member_name, raw, text, row in posts
                 if role == "official_generated_source"] == ALLOWED
            and [name for role, name, member_name, raw, text, row in posts
                 if role == "original_metadata_summary"] == [SUMMARY_PATH],
            "exact thirty-source-plus-one-evidence preflight set required")
    prepared_posts = []
    for role, name, member_name, raw, text, row in posts:
        remaining()
        require(member(root, member_name) == raw, "original post input changed during complete preflight")
        body = json.dumps({"content": text, "encoding": "utf-8"}, ensure_ascii=False,
                          separators=(",", ":"), allow_nan=False).encode("utf-8")
        require(len(body) <= 2 * MAX_FILE + 1024, "bounded UTF-8 blob request exceeded")
        prepared_posts.append((role, name, member_name, raw, row, body))
    STATE.update(controller_commit=commit, controller_tree=actual_controller_tree,
        source_parent=BASE, source_parent_tree=TREE, candidate_tree=freeze["tree"],
        run_id=run, run_attempt=attempt, publisher_job="publish_derived",
        publisher_runtime={"python":sys.version,"executable":str(Path(sys.executable).resolve(strict=True)),
            "system":platform.system(),"machine":platform.machine(),
            "runner_name":os.environ.get("RUNNER_NAME"),"image_os":os.environ.get("ImageOS"),
            "image_version":os.environ.get("ImageVersion"),"actual_generation_runner_identity_reused":False},
        original_artifact_id=artifact_id,
        original_artifact_digest=os.environ.get("ORIGINAL_ARTIFACT_DIGEST"),
        original_artifact_ZIP_body_read=False, original_collector=identity(receipt_raw),
        original_source_manifest=identity(source_raw), original_projection=identity(projection_raw),
        source_files=len(source), source_bytes=freeze["source_bytes"], publication_paths=ALLOWED,
        complete_generated_files_verified=30,
        complete_original_summary_verified=True, all31_bodies_verified_before_any_POST=True,
        original_metadata_summary={"artifact_relative_path": SUMMARY_PATH,
            "original_launcher_reference": launcher["summary"], **summary_identity},
        evidence_paths=[SUMMARY_PATH], summary_excluded_from_product_tree=True,
        generated_files={name: row for name, raw, text, row in files},
        artifact_materialization_relocation_explicit=True,
        original_physical_paths_not_recreated=True, original_owner_claims_not_transferred_to_publisher=True)
    create(OUT / "preflight.json", wire({**STATE, "all_bytes_verified_before_any_POST": True,
                                        "input_identities": READS, "unique_read_bytes": TOTAL}))
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),
        urllib.request.HTTPSHandler(context=ssl.create_default_context()), NoRedirect())
    for number, (role, name, member_name, raw, row, body) in enumerate(prepared_posts):
        remaining()
        require(member(root, member_name) == raw, "original file changed before its one POST")
        request_record = {"role": role, "path": name, "artifact_relative_path": member_name,
            "endpoint": ENDPOINT, "method": "POST",
            "original": identity(raw), "request_body_bytes": len(body), "request_body_sha256": sha(body),
            "expected_git_blob": row["git_blob"], "attempt": 1, "retry_allowed": False,
            "status": "REQUEST_NOT_CONFIRMED"}
        ATTEMPTS.append(request_record)
        create(OUT / ("post-%02d.request.json" % number), wire(request_record))
        request = urllib.request.Request(ENDPOINT, data=body, method="POST", headers={
            "Accept": "application/vnd.github+json", "Authorization": "Bearer " + token,
            "Content-Type": "application/json", "User-Agent": "Hepta-fixed-derived-blob-publisher-v1",
            "X-GitHub-Api-Version": "2022-11-28"})
        try:
            try:
                response = opener.open(request, timeout=remaining(10))
            except urllib.error.HTTPError as error:
                response = error
            response_parts = []
            response_count = 0
            complete_response = False
            declared_response_bytes = None
            try:
                with response:
                    header_length = response.headers.get("Content-Length")
                    require(header_length is None or header_length.isdecimal(),
                            "invalid API Content-Length")
                    declared_response_bytes = int(header_length) if header_length is not None else None
                    status = response.code
                    returned_url = response.geturl()
                    request_record.update(http_status=status)
                    while response_count <= MAX_RESPONSE:
                        remaining()
                        part = response.read(min(4096, MAX_RESPONSE + 1 - response_count))
                        if not part:
                            complete_response = True
                            break
                        response_parts.append(part)
                        response_count += len(part)
                        if response_count > MAX_RESPONSE:
                            break
            finally:
                response_raw = b"".join(response_parts)
                create(OUT / ("post-%02d.response.bin" % number), response_raw)
                complete_response = (complete_response and (declared_response_bytes is None
                                     or declared_response_bytes == len(response_raw)))
                request_record.update(response=identity(response_raw),
                                      declared_response_bytes=declared_response_bytes,
                                      complete_response=complete_response,
                                      partial_response_preserved=not complete_response)
            require(complete_response and len(response_raw) <= MAX_RESPONSE,
                    "API response was incomplete or exceeded fixed complete-response cap")
            require(status == 201 and returned_url == ENDPOINT, "fixed Git blob API did not accept one POST")
            result = document(response_raw)
            require(result["sha"] == row["git_blob"]
                    and result["url"] == ENDPOINT + "/" + row["git_blob"],
                    "GitHub response does not identify the exact original source or summary bytes")
            request_record.update(status="RESPONSE_BOUND_TO_EXPECTED_GIT_BLOB", git_blob=result["sha"])
        except BaseException as error:
            request_record.update(error_type=type(error).__name__, error=str(error),
                                  retry_allowed=False)
            raise
        finally:
            create(OUT / ("post-%02d.result.json" % number), wire(request_record))
        remaining()
    token = None
    for path, captured in READS.items():
        raw, state = regular(Path(path))
        require(identity(raw) == captured["identity"] and state == captured["stat"],
                "original artifact bytes/custody changed during publication")
    require(regular(controller / "method-manifest.json", 65536)[0] == manifest_raw
            and identity(regular(Path(__file__).resolve())[0]) ==
                {key: policy["method"][key] for key in ("bytes", "sha256", "git_blob")},
            "publisher controller changed")
    remaining()
    require(len(ATTEMPTS) == 31
            and [row["path"] for row in ATTEMPTS if row["role"] == "official_generated_source"] == ALLOWED
            and [row["path"] for row in ATTEMPTS if row["role"] == "original_metadata_summary"] == [SUMMARY_PATH]
            and all(row["status"] == "RESPONSE_BOUND_TO_EXPECTED_GIT_BLOB" for row in ATTEMPTS),
            "all thirty source blobs and the one original summary must be confirmed")
    STATE.update(status="BLOBS_PUBLISHED_METADATA_ONLY", confirmed_blobs=31,
                 confirmed_source_blobs=30, confirmed_evidence_blobs=1,
                 unique_input_bytes=TOTAL, complete_originals_verified_not_truncated=True)
    return 0

if __name__ == "__main__":
    code = 1
    try:
        code = main()
        remaining()
    except BaseException as error:
        code = 1
        STATE.update(status="INCOMPLETE", error_type=type(error).__name__, error=str(error))
    finally:
        STATE.update(attempts=ATTEMPTS, seconds=time.monotonic()-START,
                     deadline_seconds=60, cleanup_seconds=3,
                     publisher_ECHILD_or_full_descendant_claim=False)
        result_raw = wire(STATE)
        if OUT is not None:
            create(OUT / "publisher-result.json", result_raw)
        marker = {"schema": "hepta.audit.integrated-derived-and-summary-blob-publisher-terminal.v1",
                  "status": STATE["status"], "exit_code": code,
                  "confirmed_blobs": sum(row["status"] == "RESPONSE_BOUND_TO_EXPECTED_GIT_BLOB" for row in ATTEMPTS),
                  "result": {"path":str(OUT / "publisher-result.json"), **identity(result_raw)} if OUT is not None else None,
                  "source_parent": STATE.get("source_parent"),
                  "source_parent_tree": STATE.get("source_parent_tree"),
                  "candidate_tree": STATE.get("candidate_tree"),
                  "confirmed_files": {row["path"]: row["original"] for row in ATTEMPTS
                                      if row["role"] == "official_generated_source"
                                      and row["status"] == "RESPONSE_BOUND_TO_EXPECTED_GIT_BLOB"},
                  "confirmed_evidence_files": {row["path"]: row["original"] for row in ATTEMPTS
                                      if row["role"] == "original_metadata_summary"
                                      and row["status"] == "RESPONSE_BOUND_TO_EXPECTED_GIT_BLOB"},
                  "summary_excluded_from_product_tree": True,
                  "qualification_pass": False, "root_full_get_required": True,
                  "actual_outer_job_success_required": True}
        encoded = wire(marker)
        require(len(encoded) <= 8192, "bounded publisher terminal exceeded")
        sys.stdout.buffer.write(encoded)
        sys.stdout.buffer.flush()
        remaining()
    raise SystemExit(code)
