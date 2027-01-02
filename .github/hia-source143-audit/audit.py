#!/usr/bin/env python3
"""External source-only audit observer. It never changes refs or selects native tests."""
from __future__ import annotations

import argparse
import hashlib
import importlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import traceback
import zipfile

SCHEMA = "hepta.core.source143-audit-contract.v1"
MODES = ("prepare", "verify")
BRANCH = "audit/hia-core-b1-source143-5ff1fe7-h48-v1"
STAGES = {
    "write143": (900, "tools.hia_current_installation_process_owner", None),
    "check143": (900, "tools.hia_current_installation_process_owner", None),
    "source7": (180, "tools.hia_selfhost_process_owner",
                ("tests.test_hia_mcp_terminal_native.McpTerminalSourceTests",)),
    "json11": (180, "tools.hia_selfhost_process_owner",
               ("tests.test_hia_json_source_spans.JsonPositionsTests",
                "tests.test_hia_json_source_spans.CompositeOriginalTextTests")),
}
EXPECTED_COUNTS = {"write143": 143, "check143": 143, "source7": 7, "json11": 11}
REQUIRED_PINS = {
    "tools/refresh_hia_derived.py",
    "tools/hia_current_installation_process_owner.py",
    "tools/hia_selfhost_process_owner.py",
    "tools/run_hia_unittest_gate.py",
    "tools/generate_hia_mcp_terminal.py",
    "examples/hia_bootstrap/mcp_terminal_admission.hepta",
    "tests/test_hia_mcp_terminal_native.py",
    "tests/test_hia_json_source_spans.py",
    ".github/workflows/hia-core.yml",
}
sys.dont_write_bytecode = True


def require(ok, message):
    if not ok:
        raise ValueError(message)


def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=False, allow_nan=False) + "\n").encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def object_id(kind, raw):
    return hashlib.sha1(kind.encode() + b" " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def identity(info):
    return [info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_uid,
            info.st_gid, info.st_size, info.st_mtime_ns, info.st_ctime_ns]


def read_file(path):
    require(path.is_absolute() and path.resolve(strict=True) == path, "aliased file: " + str(path))
    first = path.lstat()
    require(stat.S_ISREG(first.st_mode) and first.st_nlink == 1, "unshared regular file required: " + str(path))
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        require(identity(os.fstat(fd)) == identity(first), "file changed before open")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            raw = stream.read()
        require(identity(os.fstat(fd)) == identity(first), "file changed during read")
    finally:
        os.close(fd)
    require(identity(path.lstat()) == identity(first) and len(raw) == first.st_size,
            "file changed after read")
    return raw, identity(first)


def create(path, raw):
    require(type(raw) is bytes and path.parent.is_dir(), "create requires complete bytes and existing parent")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        require(stream.write(raw) == len(raw), "incomplete evidence write")
        stream.flush()
        os.fsync(stream.fileno())
    return {"bytes": len(raw), "sha256": digest(raw)}


def save(path, value):
    return create(path, wire(value))


def git(root, *args, data=None, allowed=(0,)):
    env = {"PATH": os.environ["PATH"], "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
           "GIT_OPTIONAL_LOCKS": "0", "GIT_NO_REPLACE_OBJECTS": "1",
           "GIT_TERMINAL_PROMPT": "0"}
    command = ["git", "-c", "core.fsmonitor=false", "-c", "core.untrackedCache=false",
               "-c", "gc.auto=0", "-c", "maintenance.auto=false", "-C", str(root), *args]
    kwargs = {"input": data} if data is not None else {"stdin": subprocess.DEVNULL}
    result = subprocess.run(command, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, timeout=60, check=False, **kwargs)
    require(result.returncode in allowed,
            "read-only Git failed: " + repr(args) + ": " + result.stderr.decode(errors="replace"))
    return result.stdout


def valid_name(name):
    require(type(name) is str and name and "\0" not in name and "\\" not in name,
            "invalid source path")
    p = Path(name)
    require(not p.is_absolute() and all(x not in ("", ".", "..") for x in name.split("/")),
            "noncanonical source path")
    return name


def tree_rows(root, revision):
    raw = git(root, "ls-tree", "-r", "-z", revision)
    rows = []
    for line in raw.split(b"\0")[:-1]:
        header, path = line.split(b"\t", 1)
        mode, kind, oid = header.decode("ascii").split()
        require(mode in ("100644", "100755") and kind == "blob"
                and re.fullmatch("[0-9a-f]{40}", oid), "unexpected tree entry")
        rows.append([valid_name(path.decode("utf-8")), mode, oid])
    require(raw.endswith(b"\0") and rows and len(rows) == len({r[0] for r in rows}),
            "empty, duplicate or incomplete Git tree")
    return raw, rows


def commit_parts(raw):
    header = raw.split(b"\n\n", 1)[0].splitlines()
    trees = [x[5:].decode("ascii") for x in header if x.startswith(b"tree ")]
    parents = [x[7:].decode("ascii") for x in header if x.startswith(b"parent ")]
    require(len(trees) == 1 and re.fullmatch("[0-9a-f]{40}", trees[0])
            and all(re.fullmatch("[0-9a-f]{40}", x) for x in parents),
            "invalid raw Git commit")
    return trees[0], parents


def complete_graph(root, revision):
    lines = git(root, "rev-list", "--parents", revision).decode("ascii").splitlines()
    rows = [line.split() for line in lines]
    require(rows and all(all(re.fullmatch("[0-9a-f]{40}", x) for x in r) for r in rows),
            "invalid parent graph")
    lookup = {r[0]: r[1:] for r in rows}
    require(len(lookup) == len(rows) and revision in lookup
            and all(p in lookup for r in rows for p in r[1:]), "incomplete parent closure")
    ordered = sorted(lookup)
    raw = git(root, "cat-file", "--batch", data=("\n".join(ordered) + "\n").encode())
    cursor = 0
    for oid in ordered:
        end = raw.index(b"\n", cursor)
        fields = raw[cursor:end].decode("ascii").split()
        require(len(fields) == 3 and fields[:2] == [oid, "commit"], "missing raw parent commit")
        size = int(fields[2])
        cursor = end + 1
        body = raw[cursor:cursor + size]
        require(len(body) == size and raw[cursor + size:cursor + size + 1] == b"\n"
                and object_id("commit", body) == oid, "raw commit mismatch")
        require(commit_parts(body)[1] == lookup[oid], "parent record mismatch")
        cursor += size + 1
    require(cursor == len(raw), "extra raw parent bytes")
    return [[oid, *lookup[oid]] for oid in ordered], raw


def repository_metadata(root, contract, *, full=False):
    require(git(root, "rev-parse", "HEAD").decode().strip() == contract["source_commit"],
            "source HEAD differs")
    require(git(root, "rev-parse", "HEAD^{tree}").decode().strip() == contract["source_tree"],
            "source tree differs")
    require(git(root, "rev-parse", "--is-shallow-repository").strip() == b"false",
            "shallow source repository")
    gd = Path(git(root, "rev-parse", "--absolute-git-dir").decode().strip())
    require(not (gd / "objects/info/alternates").exists() and not (gd / "info/grafts").exists(),
            "source uses alternate/graft metadata")
    require(git(root, "config", "--get-regexp", r"\.promisor$", allowed=(0, 1)) == b"",
            "promisor source repository")
    require(git(root, "for-each-ref", "--format=%(refname)", "refs/replace") == b"",
            "replacement refs present")
    require(git(root, "ls-files", "--others", "--exclude-standard", "-z") == b"",
            "unexpected untracked source")
    source_commit = git(root, "cat-file", "commit", contract["source_commit"])
    require(object_id("commit", source_commit) == contract["source_commit"],
            "source commit bytes differ")
    tree, parents = commit_parts(source_commit)
    require(tree == contract["source_tree"] and parents == contract["source_parents"],
            "source direct parents differ")
    raw, entries = tree_rows(root, "HEAD")
    require(digest(raw) == contract["tree_records_sha256"]
            and len(entries) == contract["source_file_count"], "source tree inventory differs")
    expected_index = b"".join((mode + " " + oid + " 0\t" + name).encode() + b"\0"
                              for name, mode, oid in entries)
    index = git(root, "ls-files", "--stage", "-z")
    require(index == expected_index, "source index differs from complete HEAD tree")
    graph = batch = None
    if full:
        graph, batch = complete_graph(root, contract["source_commit"])
        require(len(graph) == contract["graph_commit_count"]
                and digest(wire(graph)) == contract["graph_parents_sha256"],
                "full parent graph differs")
    return entries, raw, index, source_commit, graph, batch


def capture(root, entries, *, check_blobs):
    rows = []
    for name, mode, oid in entries:
        raw, stamp = read_file(root / name)
        require(stat.S_IMODE(stamp[2]) == (0o755 if mode == "100755" else 0o644),
                "source mode differs: " + name)
        if check_blobs:
            require(object_id("blob", raw) == oid, "source blob differs: " + name)
        rows.append([name, stamp, digest(raw)])
    return rows


def original_module(root, name):
    module = importlib.import_module(name)
    require(Path(module.__file__).resolve(strict=True) == root / (name.replace(".", "/") + ".py"),
            "original module loaded from another checkout")
    return module


def runtime_record():
    require(sys.version_info[:3] == (3, 14, 10) and sys.version_info.releaselevel == "final",
            "original Python3.14.10 final required")
    pins = {"jsonschema": "4.26.0", "z3-solver": "4.15.4.0"}
    require(all(importlib.metadata.version(k) == v for k, v in pins.items()),
            "original dependency version differs")
    executable = Path(sys.executable).resolve(strict=True)
    raw, stamp = read_file(executable)
    distributions = sorted((d.metadata["Name"], d.version) for d in importlib.metadata.distributions())
    return {"python": sys.version, "executable": str(executable), "identity": stamp,
            "sha256": digest(raw), "distributions": distributions,
            "old_host_physical_identity_carried": False}


def load_contract(path):
    raw, stamp = read_file(path)
    value = json.loads(raw)
    keys = {"schema", "mode", "source_commit", "source_tree", "source_parents",
            "source_file_count", "source_file_bytes", "tree_records_sha256",
            "graph_commit_count", "graph_parents_sha256", "plan143_sha256", "entry_pins"}
    require(type(value) is dict and set(value) == keys and value["schema"] == SCHEMA
            and value["mode"] in MODES, "unbound or unknown audit contract")
    for key in ("source_commit", "source_tree"):
        require(type(value[key]) is str and re.fullmatch("[0-9a-f]{40}", value[key]),
                "invalid frozen source identity")
    require(type(value["source_parents"]) is list and value["source_parents"]
            and all(type(x) is str and re.fullmatch("[0-9a-f]{40}", x)
                    for x in value["source_parents"]), "invalid frozen direct parents")
    for key in ("tree_records_sha256", "graph_parents_sha256", "plan143_sha256"):
        require(type(value[key]) is str and re.fullmatch("[0-9a-f]{64}", value[key]),
                "invalid full inventory pin")
    for key in ("source_file_count", "source_file_bytes", "graph_commit_count"):
        require(type(value[key]) is int and value[key] > 0, "invalid full inventory count")
    require(type(value["entry_pins"]) is dict and REQUIRED_PINS <= set(value["entry_pins"]),
            "missing complete entry pins")
    for name, sha in value["entry_pins"].items():
        valid_name(name)
        require(type(sha) is str and re.fullmatch("[0-9a-f]{64}", sha), "invalid entry pin")
    return value, {"bytes": len(raw), "sha256": digest(raw), "identity": stamp}


def verify_entry_pins(root, contract):
    for name, sha in contract["entry_pins"].items():
        require(digest(read_file(root / name)[0]) == sha, "entry source differs: " + name)


def plan143(root, contract):
    refresh = original_module(root, "tools.refresh_hia_derived")
    rows = [[label, list(args)] for label, args in refresh.maintenance_commands()]
    require(len(rows) == 143 and digest(wire(rows)) == contract["plan143_sha256"],
            "complete original143 command order differs")
    return refresh, rows


def admitted_context(args):
    root = args.source.resolve(strict=True)
    carrier = args.carrier.resolve(strict=True)
    evidence = args.evidence.absolute()
    contract, contract_pin = load_contract(args.contract.resolve(strict=True))
    require(root == args.source and carrier == args.carrier
            and root != carrier and not root.is_relative_to(carrier)
            and not carrier.is_relative_to(root), "source and carrier must be separate full checkouts")
    require(evidence.resolve() == evidence and not evidence.is_relative_to(root)
            and not evidence.is_relative_to(carrier) and os.pathsep not in str(evidence),
            "evidence must be a separate non-aliased private path")
    require(os.environ.get("GITHUB_ACTIONS") == "true"
            and os.environ.get("GITHUB_REF") == "refs/heads/" + BRANCH,
            "exact ordinary Actions audit branch required")
    carrier_sha = os.environ.get("GITHUB_SHA", "")
    require(re.fullmatch("[0-9a-f]{40}", carrier_sha)
            and git(carrier, "rev-parse", "HEAD").decode().strip() == carrier_sha,
            "actual carrier commit differs")
    require(contract["source_commit"] in commit_parts(git(carrier, "cat-file", "commit", carrier_sha))[1],
            "tested S must be an explicit actual parent of C")
    require(git(carrier, "status", "--porcelain=v1", "--untracked-files=all") == b"",
            "carrier source is not clean")
    for path in (Path(__file__).resolve(strict=True), args.contract.resolve(strict=True)):
        rel = path.relative_to(carrier).as_posix()
        require(git(carrier, "show", "HEAD:" + rel) == read_file(path)[0],
                "carrier control changed after checkout")
    sys.path.insert(0, str(root))
    return root, carrier_sha, evidence, contract, contract_pin


def reject_manifest_selectors():
    require(not any(name.startswith("HEPTA_HIA_") and name.endswith("_MANIFEST")
                    for name in os.environ),
            "source refresh does not select a native execution profile")


def gate_argv(root, output, stage_name):
    _seconds, _owner, selectors = STAGES[stage_name]
    if selectors is None:
        mode = "--write" if stage_name == "write143" else "--check"
        return [sys.executable, "-I", "-B", str(root / "tools/refresh_hia_derived.py"),
                mode, "--report", str(output / "author-report.json")]
    return [sys.executable, "-I", "-B", str(root / "tools/run_hia_unittest_gate.py"),
            *selectors]


def validate_gate_output(output, stage_name, expected_plan):
    if STAGES[stage_name][2] is None:
        raw = read_file(output / "author-report.json")[0]
        report = json.loads(raw)
        records = report.get("author_records") if type(report) is dict else None
        require(type(report) is dict
                and report.get("schema") == "hepta.hia.derived-source-refresh.v1"
                and report.get("mode") == ("write" if stage_name == "write143" else "check")
                and report.get("status") == "CURRENT"
                and type(records) is list and len(records) == 143
                and all(type(row) is dict for row in records)
                and [[row.get("stage"), row.get("arguments")] for row in records] == expected_plan
                and all(type(row.get("returncode")) is int and row["returncode"] == 0
                        for row in records)
                and all(report.get(key) is False for key in
                        ("native_execution_qualified", "formal_qualified", "release_qualified")),
                "complete original143 report differs")
        if stage_name == "check143":
            require(report.get("changed") == [], "original CHECK reported drift")
        return {"kind": "original143", "records": 143, "author_report_sha256": digest(raw)}
    raw = read_file(output / "stderr")[0]
    text = raw.decode("utf-8")
    counts = re.findall(r"(?m)^Ran ([0-9]+) tests? in ", text)
    endings = re.findall(r"(?m)^OK[^\n]*$", text)
    require(counts == [str(EXPECTED_COUNTS[stage_name])] and endings == ["OK"],
            "exact original test count or complete gate success marker differs")
    return {"kind": "original_unittest_gate", "tests": EXPECTED_COUNTS[stage_name],
            "stderr_sha256": digest(raw)}


def retain_controls(args, root, evidence, contract):
    rows = []
    sources = [("audit.py", Path(__file__).resolve(strict=True)),
               ("contract.json", args.contract.resolve(strict=True))]
    sources.extend(("source/" + name, root / name) for name in sorted(contract["entry_pins"]))
    for name, path in sources:
        raw, stamp = read_file(path)
        if name.startswith("source/"):
            require(digest(raw) == contract["entry_pins"][name.removeprefix("source/")],
                    "source control changed before retention")
        target = evidence / "retained-controls" / name
        target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        create(target, raw)
        rows.append({"path": target.relative_to(evidence).as_posix(), "bytes": len(raw),
                     "sha256": digest(raw), "source_identity": stamp})
    save(evidence / "RETAINED_CONTROLS.json", rows)


def admit(args):
    root, carrier, evidence, contract, contract_pin = admitted_context(args)
    evidence.mkdir(mode=0o700)
    try:
        reject_manifest_selectors()
        retain_controls(args, root, evidence, contract)
        runtime = runtime_record()
        entries, tree, index, raw_commit, graph, batch = repository_metadata(root, contract, full=True)
        frame = capture(root, entries, check_blobs=True)
        require(sum(row[1][6] for row in frame) == contract["source_file_bytes"],
                "complete source byte count differs")
        verify_entry_pins(root, contract)
        refresh, plan = plan143(root, contract)
        names = refresh.input_paths(root)
        require(type(names) is tuple and names == tuple(sorted(set(names)))
                and set(names) <= {r[0] for r in frame},
                "current source-input domain is missing or not fully tracked")
        refresh.check_author_domain(root)
        name_set = set(names)
        inputs = [r for r in frame if r[0] in name_set]
        create(evidence / "source.commit", raw_commit)
        create(evidence / "source.tree.z", tree)
        create(evidence / "source.index.z", index)
        create(evidence / "complete-parent-commits.batch", batch)
        save(evidence / "complete-parent-graph.json", graph)
        save(evidence / "complete-source-initial.json", frame)
        save(evidence / "complete-original143-plan.json", plan)
        save(evidence / "complete-author-inputs.json", inputs)
        require(capture(root, entries, check_blobs=True) == frame,
                "source changed during full admission")
        receipt = {"status": "ADMITTED_SOURCE_ONLY", "source_commit": contract["source_commit"],
                   "source_tree": contract["source_tree"], "carrier_commit": carrier,
                   "mode": contract["mode"], "contract": contract_pin, "runtime": runtime,
                   "source_files": len(frame), "source_bytes": sum(r[1][6] for r in frame),
                   "input_files": len(inputs), "original_author_stages": 143,
                   "source_frame_sha256": digest(wire(frame)), "native_qualification": False}
        save(evidence / "ADMISSION.json", receipt)
        print(json.dumps(receipt, sort_keys=True), flush=True)
    except BaseException as error:
        save(evidence / "ADMISSION_FAILURE.json",
             {"status": "FAIL", "type": type(error).__name__, "message": str(error)})
        create(evidence / "admission.traceback.txt", traceback.format_exc().encode())
        raise


def owner_complete(result):
    if type(result) is not dict:
        return False
    cleanup = result.get("cleanup", {})
    return (result.get("status") == "OWNED_PROCESS_COMPLETED"
            and type(result.get("returncode")) is int and result["returncode"] == 0
            and type(result.get("supervisor_returncode")) is int and result["supervisor_returncode"] == 0
            and result.get("timed_out") is False
            and cleanup.get("complete") is True and cleanup.get("observed_echild") is True
            and cleanup.get("leader_reaped") is True and cleanup.get("deadline_exceeded") is False
            and cleanup.get("remaining_direct_children") == [])



def validate_owner_artifacts(root, output, result, argv, stage_name):
    seconds, module_name, _selectors = STAGES[stage_name]
    require(owner_complete(result)
            and type(result.get("qualification_seconds")) is int
            and result["qualification_seconds"] == seconds
            and type(result.get("cleanup_seconds")) is int and result["cleanup_seconds"] == 3
            and result.get("subreaper_enabled") is True, "original owner budget/subreaper differs")
    owner_raw = read_file(output / "owner.json")[0]
    request_raw = read_file(output / "owner.json.request.json")[0]
    original = json.loads(owner_raw)
    request = json.loads(request_raw)
    expected_result = dict(original, supervisor_returncode=0, receipt_sha256=digest(owner_raw))
    require(wire(expected_result) == wire(result), "original owner/result literal mismatch")
    implementation = root / (module_name.replace(".", "/") + ".py")
    implementation_sha = digest(read_file(implementation)[0])
    require(original.get("request_sha256") == digest(request_raw)
            and original.get("implementation_sha256") == implementation_sha
            and request.get("implementation_sha256") == implementation_sha,
            "original request/implementation binding differs")
    require(request.get("command") == argv and request.get("cwd") == str(root)
            and type(request.get("qualification_seconds")) is int
            and request["qualification_seconds"] == seconds
            and type(request.get("cleanup_seconds")) is int and request["cleanup_seconds"] == 3
            and type(request.get("started_ns")) is int
            and type(request.get("deadline_ns")) is int
            and request["deadline_ns"] - request["started_ns"] == seconds * 1_000_000_000,
            "original request command or deadline differs")
    expected_env = {"PATH": str(Path(sys.executable).parent) + ":/usr/bin:/bin",
                    "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1",
                    "GIT_OPTIONAL_LOCKS": "0", "TMPDIR": str(output / "tmp")}
    require(request.get("env") == expected_env, "original minimal child environment differs")
    for field, filename in (("stdout_path", "stdout"), ("stderr_path", "stderr"),
                            ("receipt_path", "owner.json")):
        require(request.get(field) == str(output / filename), "original stream path differs")
    inventory = {}
    for name in ("owner.json", "owner.json.request.json", "owner.json.stdout.log",
                 "owner.json.stderr.log", "stdout", "stderr"):
        raw, stamp = read_file(output / name)
        inventory[name] = {"bytes": len(raw), "sha256": digest(raw), "identity": stamp}
    return inventory

def verify_previous(evidence, contract, contract_pin, stage):
    admission = json.loads(read_file(evidence / "ADMISSION.json")[0])
    require(admission["status"] == "ADMITTED_SOURCE_ONLY"
            and admission["source_commit"] == contract["source_commit"]
            and admission["source_tree"] == contract["source_tree"]
            and admission["contract"] == contract_pin, "admission contract changed")
    order = ["write143"] if contract["mode"] == "prepare" else ["check143", "source7", "json11"]
    require(stage in order, "stage outside the declared source-only phase")
    index = order.index(stage)
    for prior in order[:index]:
        result = json.loads(read_file(evidence / prior / "RECEIPT.json")[0])
        require(result["status"] == "PASS" and result["source_commit"] == contract["source_commit"],
                "earlier stage did not pass")
    path = evidence / "complete-source-initial.json" if index == 0 else evidence / order[index - 1] / "source-after.json"
    return json.loads(read_file(path)[0])


def stage(args):
    root, carrier, evidence, contract, contract_pin = admitted_context(args)
    previous = verify_previous(evidence, contract, contract_pin, args.stage)
    output = evidence / args.stage
    output.mkdir(mode=0o700)
    (output / "tmp").mkdir(mode=0o700)
    seconds, module_name, selectors = STAGES[args.stage]
    result = None
    frame = after = None
    errors = []
    changed = []
    body = {"status": "FAIL", "source_commit": contract["source_commit"],
            "source_tree": contract["source_tree"], "carrier_commit": carrier,
            "stage": args.stage, "qualification_seconds": seconds, "cleanup_seconds": 3,
            "native_qualification": False, "formal_qualified": False, "release_qualified": False}
    try:
        reject_manifest_selectors()
        runtime_record()
        entries, _tree, _index, _raw, _graph, _batch = repository_metadata(root, contract)
        frame = capture(root, entries, check_blobs=True)
        require(frame == previous, "source physical identity changed before gate")
        save(output / "source-before.json", frame)
        verify_entry_pins(root, contract)
        refresh, expected_plan = plan143(root, contract)
        owner = original_module(root, module_name)
        argv = gate_argv(root, output, args.stage)
        env = {"PATH": str(Path(sys.executable).parent) + ":/usr/bin:/bin",
               "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1",
               "GIT_OPTIONAL_LOCKS": "0", "TMPDIR": str(output / "tmp")}
        body["argv"] = argv
        save(output / "OBSERVER_REQUEST.json", {**body, "contract": contract_pin})
        result = owner.run_owned(argv, cwd=root, env=env, stdout_path=output / "stdout",
                                 stderr_path=output / "stderr", receipt_path=output / "owner.json",
                                 qualification_seconds=seconds, cleanup_seconds=3)
        body["owner_result"] = result
        require(owner_complete(result), "original owner did not complete cleanly")
        body["original_artifacts"] = validate_owner_artifacts(root, output, result, argv, args.stage)
        body["gate_evidence"] = validate_gate_output(output, args.stage, expected_plan)
        if selectors is None:
            body["author_report_sha256"] = body["gate_evidence"]["author_report_sha256"]
        body["status"] = "PASS"
    except BaseException as error:
        errors.append({"type": type(error).__name__, "message": str(error)})
        create(output / "execution.traceback.txt", traceback.format_exc().encode())
    finally:
        if result is not None:
            body["owner_result"] = result
        try:
            entries, _tree, _index, _raw, _graph, _batch = repository_metadata(root, contract)
            after = capture(root, entries, check_blobs=False)
            save(output / "source-after.json", after)
            baseline = frame if frame is not None else previous
            require([r[0] for r in baseline] == [r[0] for r in after], "full source domain changed")
            changed = [a[0] for a, b in zip(baseline, after) if a != b]
            if args.stage == "write143":
                refresh, _plan = plan143(root, contract)
                require(all(refresh.generated(name) for name in changed), "WRITE changed non-generated source")
                exported = []
                before_map = {r[0]: r for r in baseline}
                for row in after:
                    name, stamp, sha = row
                    if name not in changed:
                        continue
                    raw, now = read_file(root / name)
                    require(now == stamp and digest(raw) == sha, "generated output changed before export")
                    target = output / "generated-postimages" / name
                    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                    create(target, raw)
                    exported.append({"path": name, "before": before_map[name],
                                     "after": row, "git_blob": object_id("blob", raw)})
                save(output / "GENERATED_DELTA.json", exported)
                body["product_commit_pending"] = bool(exported)
            else:
                require(after == baseline, "source changed during readonly gate")
            body["source_before_sha256"] = digest(wire(baseline))
            body["source_after_sha256"] = digest(wire(after))
        except BaseException as error:
            errors.append({"type": type(error).__name__, "message": str(error)})
            create(output / "source-recheck.traceback.txt", traceback.format_exc().encode())
        body["changed"] = changed
        body["errors"] = errors
        if errors:
            body["status"] = "FAIL"
        save(output / "RECEIPT.json", body)
        print(json.dumps(body, sort_keys=True), flush=True)
    return 0 if body["status"] == "PASS" else 1


def evidence_inventory(evidence, stages, contract):
    # Test temporaries are not qualification evidence. Do not descend into tmp:
    # retained refusal fixtures may intentionally contain links or shared inodes.
    fixed = {
        "ADMISSION.json", "ADMISSION_FAILURE.json", "admission.traceback.txt",
        "source.commit", "source.tree.z", "source.index.z",
        "complete-parent-commits.batch", "complete-parent-graph.json",
        "complete-source-initial.json", "complete-original143-plan.json",
        "complete-author-inputs.json", "RETAINED_CONTROLS.json", "TERMINAL.json",
        "seal.traceback.txt",
    }
    stage_files = (
        "RECEIPT.json", "OBSERVER_REQUEST.json", "owner.json", "owner.json.request.json",
        "owner.json.stdout.log", "owner.json.stderr.log", "stdout", "stderr",
        "source-before.json", "source-after.json", "author-report.json",
        "GENERATED_DELTA.json", "execution.traceback.txt", "source-recheck.traceback.txt",
    )
    fixed.update("retained-controls/" + name for name in ("audit.py", "contract.json"))
    fixed.update("retained-controls/source/" + name for name in contract["entry_pins"])
    for stage_name in stages:
        fixed.update(stage_name + "/" + name for name in stage_files)
        delta = evidence / stage_name / "GENERATED_DELTA.json"
        if os.path.lexists(delta):
            rows = json.loads(read_file(delta)[0])
            require(type(rows) is list, "generated export list is not a list")
            names = []
            for row in rows:
                require(type(row) is dict and set(row) == {"path", "before", "after", "git_blob"},
                        "unknown generated export record")
                valid_name(row["path"])
                name = row["path"]
                require(type(row["after"]) is list and len(row["after"]) == 3
                        and row["after"][0] == name and type(row["after"][1]) is list
                        and len(row["after"][1]) == 9, "generated export identity differs")
                raw = read_file(evidence / stage_name / "generated-postimages" / name)[0]
                require(len(raw) == row["after"][1][6] and digest(raw) == row["after"][2]
                        and object_id("blob", raw) == row["git_blob"],
                        "generated export bytes differ")
                names.append(name)
                fixed.add(stage_name + "/generated-postimages/" + name)
            require(len(names) == len(set(names)), "duplicate generated export")
    manifest = []
    for name in sorted(fixed):
        path = evidence / name
        if not os.path.lexists(path):
            continue
        raw, stamp = read_file(path)
        manifest.append({"path": name, "bytes": len(raw), "sha256": digest(raw), "identity": stamp})
    return manifest


def seal(args):
    root, carrier, evidence, contract, contract_pin = admitted_context(args)
    stages = ["write143"] if contract["mode"] == "prepare" else ["check143", "source7", "json11"]
    results = []
    errors = []
    expected_plan = None
    try:
        reject_manifest_selectors()
        runtime_record()
        _refresh, expected_plan = plan143(root, contract)
        admission = json.loads(read_file(evidence / "ADMISSION.json")[0])
        require(admission.get("status") == "ADMITTED_SOURCE_ONLY"
                and admission.get("source_commit") == contract["source_commit"]
                and admission.get("source_tree") == contract["source_tree"]
                and admission.get("carrier_commit") == carrier
                and wire(admission.get("contract")) == wire(contract_pin),
                "admission tuple changed during independent seal")
    except BaseException as error:
        errors.append({"stage": "admission", "type": type(error).__name__, "message": str(error)})
        create(evidence / "seal.traceback.txt", traceback.format_exc().encode())
    for name in stages:
        item = {"stage": name, "status": "NOT_EXECUTED"}
        try:
            path = evidence / name / "RECEIPT.json"
            if os.path.lexists(path):
                item = json.loads(read_file(path)[0])
            require(type(item) is dict and item.get("stage") == name, "stage receipt identity differs")
            if item.get("status") == "PASS":
                require(item.get("source_commit") == contract["source_commit"]
                        and item.get("source_tree") == contract["source_tree"]
                        and item.get("carrier_commit") == carrier
                        and type(item.get("qualification_seconds")) is int
                        and item["qualification_seconds"] == STAGES[name][0]
                        and type(item.get("cleanup_seconds")) is int and item["cleanup_seconds"] == 3
                        and all(item.get(key) is False for key in
                                ("native_qualification", "formal_qualified", "release_qualified")),
                        "stage tuple or scope differs during independent seal")
                expected_argv = gate_argv(root, evidence / name, name)
                require(wire(item.get("argv")) == wire(expected_argv),
                        "stage self-reported argv differs from the original declared gate")
                actual = validate_owner_artifacts(root, evidence / name,
                                                  item["owner_result"], expected_argv, name)
                require(wire(actual) == wire(item["original_artifacts"]),
                        "original owner/streams changed before independent seal")
                require(expected_plan is not None, "complete original143 plan not admitted at seal")
                gate_evidence = validate_gate_output(evidence / name, name, expected_plan)
                require(wire(gate_evidence) == wire(item.get("gate_evidence")),
                        "full original gate output changed before independent seal")
                if STAGES[name][2] is None:
                    require(item.get("author_report_sha256") == gate_evidence["author_report_sha256"],
                            "recorded complete author report pin differs")
            else:
                errors.append({"stage": name, "type": "IncompleteStage",
                               "message": "original gate did not report PASS"})
        except BaseException as error:
            errors.append({"stage": name, "type": type(error).__name__, "message": str(error)})
        results.append(item)
    try:
        expected = evidence / stages[-1] / "source-after.json"
        require(os.path.lexists(expected), "final complete source frame missing")
        entries, _tree, _index, _raw, _graph, _batch = repository_metadata(root, contract)
        require(capture(root, entries, check_blobs=contract["mode"] == "verify")
                == json.loads(read_file(expected)[0]), "final complete source frame differs")
    except BaseException as error:
        errors.append({"stage": "final_source", "type": type(error).__name__, "message": str(error)})
    ok = not errors and len(results) == len(stages)
    terminal = {"status": ("PREPARE_COMPLETE_NOT_PRODUCT_QUALIFICATION" if contract["mode"] == "prepare"
                          else "SOURCE_VERIFY_COMPLETE") if ok else "FAIL_OR_INCOMPLETE",
                "source_commit": contract["source_commit"], "source_tree": contract["source_tree"],
                "carrier_commit": carrier, "mode": contract["mode"], "results": results, "errors": errors,
                "native_qualification": False, "formal_qualified": False, "release_qualified": False,
                "native_module_source_tests_pending": 3, "historical_results_carried": False,
                "test_temporaries_included": False}
    save(evidence / "TERMINAL.json", terminal)
    manifest = evidence_inventory(evidence, stages, contract)
    save(evidence / "MANIFEST.json", manifest)
    archive = evidence.parent / (evidence.name + ".zip")
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for row in manifest:
            raw, stamp = read_file(evidence / row["path"])
            require(stamp == row["identity"] and digest(raw) == row["sha256"], "evidence changed before archive")
            z.writestr(row["path"], raw)
        z.writestr("MANIFEST.json", read_file(evidence / "MANIFEST.json")[0])
    with zipfile.ZipFile(archive) as z:
        require(set(z.namelist()) == {x["path"] for x in manifest} | {"MANIFEST.json"},
                "archive inventory differs")
        for row in manifest:
            raw = z.read(row["path"])
            require(len(raw) == row["bytes"] and digest(raw) == row["sha256"], "archive bytes differ")
    terminal_pin = {"path": str(archive), "bytes": archive.stat().st_size,
                    "sha256": digest(archive.read_bytes()), "members": len(manifest) + 1}
    print(json.dumps({"terminal": terminal, "complete_archive": terminal_pin}, sort_keys=True), flush=True)
    return 0 if ok else 1

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("admit", "stage", "seal"))
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--carrier", type=Path, required=True)
    p.add_argument("--evidence", type=Path, required=True)
    p.add_argument("--contract", type=Path, required=True)
    p.add_argument("--stage", choices=tuple(STAGES))
    a = p.parse_args()
    require(a.action == "stage" if a.stage is not None else a.action != "stage", "stage argument mismatch")
    if a.action == "admit":
        admit(a)
        return 0
    return stage(a) if a.action == "stage" else seal(a)


if __name__ == "__main__":
    raise SystemExit(main())
