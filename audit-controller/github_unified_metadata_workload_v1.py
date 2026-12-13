"""Official thirty-file generation for one exact word-unroll source; no qualification is inherited."""
from __future__ import annotations
import ast
from hashlib import sha1, sha256
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import traceback

STARTED = time.monotonic()
DEADLINE = STARTED + 180.0
COMMANDS = []
CONFIG = None
OUT = None
ROOT = None
GIT = None
CAPACITY = None

def require(value, message):
    if not value:
        raise RuntimeError(message)

def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False,
                       allow_nan=False) + "\n").encode("utf-8")

def create(path, raw):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as output:
        output.write(raw)

def artifact(path):
    path = Path(path)
    raw = path.read_bytes()
    return {"path": str(path), "bytes": len(raw), "sha256": sha256(raw).hexdigest()}

def digest(raw):
    return sha256(raw).hexdigest()

def blob(raw):
    return sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()

def remaining(limit=30.0):
    value = min(limit, DEADLINE - time.monotonic())
    require(value > 0, "original metadata deadline exhausted")
    return value

def regular(path, limit=None):
    path = Path(path)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and before.st_uid == os.geteuid() and not before.st_mode & 0o022,
            "owned single-link ordinary file required: " + str(path))
    if limit is not None:
        require(before.st_size <= limit, "bounded file exceeded: " + str(path))
    raw = path.read_bytes()
    after = path.lstat()
    require((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns,
             before.st_ctime_ns, before.st_mode, before.st_uid, before.st_nlink) ==
            (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns,
             after.st_ctime_ns, after.st_mode, after.st_uid, after.st_nlink),
            "file changed during capture: " + str(path))
    return raw, before

def safe_relative(value):
    require(type(value) is str and value and "\\" not in value and "\0" not in value,
            "invalid repository path")
    path = PurePosixPath(value)
    require(not path.is_absolute() and all(part not in {"", ".", "..", ".git"}
                                          for part in path.parts), "invalid source path")
    require(path.as_posix() == value, "source path must be canonical")
    return value

def snapshot(root, expected_paths):
    result = {}
    for name in sorted(expected_paths):
        remaining()
        raw, info = regular(Path(root) / safe_relative(name), 16 * 1024 * 1024)
        result[name] = {"mode": "100755" if info.st_mode & 0o111 else "100644",
                        "size": len(raw), "sha256": digest(raw), "git_blob": blob(raw)}
    return result

def run(command, *, cwd=None, extra_env=None, limit=30.0, accept=(0,), input_bytes=None):
    command = list(command)
    require(command and all(type(item) is str and item and "\0" not in item for item in command),
            "explicit command required")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    if extra_env:
        env.update(extra_env)
    number = len(COMMANDS)
    started = time.monotonic()
    timeout = remaining(limit)
    require(input_bytes is None or type(input_bytes) is bytes and len(input_bytes) <= 16 * 1024 * 1024,
            "bounded exact Git source/index input required")
    child = subprocess.Popen(command, cwd=cwd, env=env,
                             stdin=subprocess.PIPE if input_bytes is not None else subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True)
    timed_out = False
    stdout, stderr = b"", b""
    try:
        stdout, stderr = child.communicate(input=input_bytes, timeout=max(0.001, timeout - (time.monotonic() - started)))
    except subprocess.TimeoutExpired as error:
        stdout = error.output if error.output is not None else stdout
        stderr = error.stderr if error.stderr is not None else stderr
        timed_out = True
        if child.poll() is None:
            child.kill()
        try:
            stdout, stderr = child.communicate(timeout=3)
        except subprocess.TimeoutExpired as error:
            stdout = error.output if error.output is not None else stdout
            stderr = error.stderr if error.stderr is not None else stderr
            create(OUT / ("command-%02d.stdout" % number), stdout)
            create(OUT / ("command-%02d.stderr" % number), stderr)
            raise RuntimeError("metadata child capture incomplete; outer owner must reclaim")
    finally:
        COMMANDS.append({"argv": command, "cwd": str(cwd) if cwd else None,
                         "timeout_seconds": timeout, "timed_out": timed_out,
                         "returncode": child.returncode, "seconds": time.monotonic() - started,
                         "stdin_bytes": len(input_bytes) if input_bytes is not None else None,
                         "stdin_sha256": digest(input_bytes) if input_bytes is not None else None})
    create(OUT / ("command-%02d.stdout" % number), stdout)
    create(OUT / ("command-%02d.stderr" % number), stderr)
    COMMANDS[-1].update(stdout=artifact(OUT / ("command-%02d.stdout" % number)),
                       stderr=artifact(OUT / ("command-%02d.stderr" % number)))
    require(not timed_out and child.returncode in accept, "metadata command failed: " + repr(command))
    return stdout

def git(*args, index=None, limit=15.0, input_bytes=None):
    env = {"GIT_OPTIONAL_LOCKS": "0"}
    if index is not None:
        env["GIT_INDEX_FILE"] = str(Path(index).absolute())
    return run([str(GIT), "-C", str(ROOT), *args], cwd=ROOT, extra_env=env, limit=limit, input_bytes=input_bytes)

def flattened_alternates(first):
    done, active, order = set(), set(), []
    def visit(path):
        path = Path(path).resolve(strict=True)
        require(path.is_dir(), "declared Git object database must be a directory")
        require(path not in active, "Git alternate cycle")
        if path in done:
            return
        require(len(done) + len(active) < 64, "declared alternate DAG exceeds preparation bound")
        active.add(path)
        alternate = path / "info" / "alternates"
        if alternate.exists():
            require(not alternate.is_symlink(), "alternate declaration symlink")
            for line in alternate.read_text().splitlines():
                require(line and "\0" not in line, "empty or invalid alternate")
                other = Path(line)
                visit(other if other.is_absolute() else path / other)
        active.remove(path)
        done.add(path)
        order.append(str(path))  # dependencies first; never mutate any donor declaration
    visit(first)
    return order

def index_rows(raw):
    result = {}
    for entry in raw.split(b"\0"):
        if not entry:
            continue
        prefix, name = entry.split(b"\t", 1)
        mode, sha, stage = prefix.decode("ascii").split()
        path = safe_relative(name.decode("utf-8"))
        require(stage == "0" and path not in result, "index is conflicted or repeats a source")
        result[path] = {"mode": mode, "git_blob": sha}
    return result

def core_closure():
    test = ast.parse((ROOT / "tests/test_hia_proof_source_inventory.py").read_text())
    boundaries = None
    for node in test.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and
                t.id == "IMPORT_BOUNDARIES" for t in node.targets):
            boundaries = ast.literal_eval(node.value)
    require(type(boundaries) is set, "original Core import boundaries unavailable")
    pending, seen, found = ["hia_program.py"], set(), set()
    def visit(node, filename, context=()):
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            context += (node.name,)
            if (filename, context) in boundaries:
                found.add((filename, context))
                return
        if isinstance(node, ast.ImportFrom) and node.level:
            require(node.level == 1, "unexpected relative import level")
            pending.extend((name + ".py") for name in
                ([node.module] if node.module else [alias.name for alias in node.names]))
        for child in ast.iter_child_nodes(node):
            visit(child, filename, context)
    while pending:
        name = pending.pop()
        if name not in seen:
            seen.add(name)
            visit(ast.parse((ROOT / "hepta" / name).read_text()), name)
    expected = tuple(sorted(seen | {"hia_core_admission_sources.py"}))
    tree = ast.parse((ROOT / "hepta/hia_core_admission_sources.py").read_text())
    actual = next(ast.literal_eval(node.value) for node in tree.body
                  if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and
                  t.id == "CORE_ADMISSION_SOURCE_FILES" for t in node.targets))
    create(OUT / "core-import-closure.json", wire({
        "expected": expected, "explicit": actual,
        "boundaries": sorted([list((file, list(context))) for file, context in found]),
        "exact": expected == actual and found == boundaries,
        "native_execution": False, "original_test_executed": False}))
    require(expected == actual and found == boundaries
            and list(actual) == CONFIG["expected_core_admission_paths"] and len(actual) == 39,
            "explicit Core import closure differs; stop for review")


def private_capacity_preflight():
    """Observe this task's actual allocation without claiming future quota."""
    global CAPACITY
    task = ROOT.parent
    task_info = task.lstat()
    temporary = Path(os.environ.get("TMPDIR", ""))
    require(task.is_absolute() and task.resolve(strict=True) == task
            and stat.S_ISDIR(task_info.st_mode) and task_info.st_uid == os.geteuid()
            and stat.S_IMODE(task_info.st_mode) == 0o700
            and task.parent == Path(CONFIG["task_parent"]),
            "new owned ordinary pinned GitHub runner task directory required")
    require(temporary == OUT / "tmp" and temporary.resolve(strict=True) == temporary,
            "original owner private TMPDIR differs")
    temporary_info = temporary.lstat()
    require(stat.S_ISDIR(temporary_info.st_mode)
            and temporary_info.st_uid == os.geteuid()
            and stat.S_IMODE(temporary_info.st_mode) == 0o700
            and temporary_info.st_dev == task_info.st_dev == OUT.stat().st_dev
            and Path(tempfile.gettempdir()) == temporary,
            "all writable metadata paths must use the same task-private filesystem")
    flags = os.statvfs(task).f_flag
    require(not flags & os.ST_RDONLY and not flags & os.ST_NOEXEC,
            "task filesystem must be writable and executable")
    size = 256 * 1024 * 1024
    probe = task / "metadata-capacity-probe.bin"
    CAPACITY = {"status": "STARTED", "requested_bytes": size,
                "filesystem_flags": flags, "private_tmpdir": str(temporary),
                "future_quota_guaranteed": False,
                "source_or_system_settings_changed": False}
    fd, opened, failure = None, None, None
    try:
        remaining()
        fd = os.open(probe, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        opened = os.fstat(fd)
        require(stat.S_ISREG(opened.st_mode) and opened.st_uid == os.geteuid()
                and opened.st_nlink == 1 and stat.S_IMODE(opened.st_mode) == 0o600
                and opened.st_dev == task_info.st_dev,
                "new private capacity probe custody differs")
        os.posix_fallocate(fd, 0, size)
        remaining()
        os.pwrite(fd, b"HIAquota", 0)
        os.pwrite(fd, b"capacity", size - 8)
        os.fsync(fd)
        current = os.fstat(fd)
        require(current.st_size == size and current.st_blocks * 512 >= size
                and os.pread(fd, 8, 0) == b"HIAquota"
                and os.pread(fd, 8, size - 8) == b"capacity",
                "actual metadata allocation or readback failed")
        remaining()
        CAPACITY.update(status="POINT_IN_TIME_RESERVATION_PASSED",
                        actual_bytes=current.st_size,
                        allocated_bytes=current.st_blocks * 512)
    except BaseException as error:
        failure = error
        CAPACITY.update(status="FAILED", error_type=type(error).__name__,
                        error=str(error), errno=getattr(error, "errno", None))
        raise
    finally:
        try:
            if fd is not None:
                os.close(fd)
            if opened is not None:
                observed = probe.lstat()
                require((observed.st_dev, observed.st_ino, observed.st_uid, observed.st_nlink)
                        == (opened.st_dev, opened.st_ino, os.geteuid(), 1)
                        and stat.S_ISREG(observed.st_mode)
                        and stat.S_IMODE(observed.st_mode) == 0o600,
                        "capacity probe was replaced before owned cleanup")
                probe.unlink()
                require(not probe.exists(), "own capacity probe remains")
                CAPACITY["own_probe_removed"] = True
        except BaseException as cleanup_error:
            CAPACITY["cleanup_error"] = {
                "type": type(cleanup_error).__name__, "message": str(cleanup_error)}
            if failure is None:
                CAPACITY["status"] = "FAILED_IN_CLEANUP"
                raise
        finally:
            create(OUT / "private-capacity-probe.json", wire(CAPACITY))

def main():
    global CONFIG, OUT, ROOT, GIT
    os.umask(0o077)
    require(len(sys.argv) == 3, "input path and exact SHA256 required")
    input_path = Path(sys.argv[1])
    raw, _ = regular(input_path, 8 * 1024 * 1024)
    require(digest(raw) == sys.argv[2], "preparation input identity differs")
    CONFIG = json.loads(raw)
    require(CONFIG["parent_binding_finalized"] is True and CONFIG["enabled"] is True,
            "disabled or unbound metadata input cannot launch")
    require(CONFIG["schema"] == "hepta.audit.typed-workspace-unified.prepare-input.v1",
            "preparation schema differs")
    require(CONFIG["qualification_seconds"] == 180 and CONFIG["cleanup_seconds"] == 3,
            "metadata bounds changed")
    require(CONFIG["environment_binding_finalized"] is True
            and CONFIG["execution_environment"]["kind"] == "github-actions-hosted"
            and CONFIG["execution_environment"]["python_pin"] == "3.14.10"
            and CONFIG["execution_environment"]["repository"] == "TrillionniumFoundation/Hepta",
            "independent observed GitHub runner binding differs")
    require(type(CONFIG["base_commit"]) is str and len(CONFIG["base_commit"]) == 40
            and all(char in "0123456789abcdef" for char in CONFIG["base_commit"])
            and CONFIG["base_tree"] == CONFIG["copy_tree"],
            "actual published integrated source commit and identical source tree required")
    method_raw = Path(__file__).read_bytes()
    require(digest(method_raw) == CONFIG["method_sha256"], "method changed")
    require(not any(key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST")
                    for key in os.environ), "ambient native selectors must be absent, not cleared")
    OUT = Path(CONFIG["output"])
    require(OUT.is_dir() and not (OUT / "summary.json").exists(), "new metadata output required")
    ROOT = Path(CONFIG["candidate"])
    donor = Path(CONFIG["donor"])
    require(ROOT.is_absolute() and donor.is_absolute() and ROOT != donor
            and not ROOT.exists() and ROOT.parent.resolve() == ROOT.parent,
            "independent ordinary source destination required")
    require(shutil.disk_usage(ROOT.parent).free >= CONFIG["minimum_free_bytes"],
            "insufficient ordinary filesystem space")
    require(CONFIG["minimum_free_bytes"] >= 256 * 1024 * 1024, "space preflight bound weakened")
    private_capacity_preflight()
    original_map, _ = regular(CONFIG["base_manifest_path"], 4 * 1024 * 1024)
    require(len(original_map) == CONFIG["base_manifest_bytes"]
            and digest(original_map) == CONFIG["base_manifest_sha256"], "base inventory bytes differ")
    expected = json.loads(original_map)
    require(type(expected) is dict and len(expected) == CONFIG["base_file_count"]
            and sum(row["size"] for row in expected.values()) == CONFIG["base_source_bytes"],
            "complete prior frozen candidate inventory is required")
    donor_git = donor / ".git"
    require(donor_git.is_dir() and not donor_git.is_symlink(), "ordinary private donor Git store required")
    head_before, _ = regular(donor_git / "HEAD", 4096)
    index_before, _ = regular(donor_git / "index", 2 * 1024 * 1024)
    require(digest(head_before) == CONFIG["donor_head_sha256"]
            and digest(index_before) == CONFIG["donor_index_sha256"], "donor Git bytes differ")
    donor_before = snapshot(donor, expected)
    require(donor_before == expected, "donor source differs from the prior exact frozen candidate")
    create(OUT / "donor-source-before.json", wire(donor_before))
    create(OUT / "donor-HEAD-before.bin", head_before)
    create(OUT / "donor-index-before.bin", index_before)
    ROOT.mkdir(mode=0o700)
    selected_git = shutil.which("git")
    require(selected_git is not None, "normal installed Git is required")
    GIT = Path(selected_git).resolve(strict=True)
    tool_before = {str(GIT): artifact(GIT),
                   str(Path(sys.executable).resolve()): artifact(Path(sys.executable).resolve())}
    require(tool_before == CONFIG["tool_identities"], "fixed original metadata tool bytes differ")
    require(sys.version_info[:3] == (3, 14, 10), "official Typed source workflow Python3.14.10 pin required")
    run([str(GIT), "-c", "init.defaultBranch=authoring/typed-workspace-unified-a6095-v1", "init", "--quiet", str(ROOT)])
    stores = flattened_alternates(donor_git / "objects")
    alternate = ROOT / ".git/objects/info/alternates"
    create(alternate, ("\n".join(stores) + "\n").encode())
    private_base_index = OUT / "base-private.index"
    create(private_base_index, index_before)
    donor_stage = index_rows(git("ls-files", "--stage", "-z", index=private_base_index))
    donor_index_tree = git("write-tree", index=private_base_index).decode().strip()
    require(donor_index_tree == CONFIG["donor_index_tree"], "actual donor index tree differs")
    create(OUT / "donor-index-semantic.json", wire({"actual_index_tree": donor_index_tree,
        "actual_head_bytes": head_before.decode("ascii"), "stage": donor_stage,
        "published_base_commit": CONFIG["base_commit"], "published_base_tree": CONFIG["base_tree"]}))
    # The donor is source-tree-bound and may retain an older honest HEAD/index.
    # Check the published base independently in this private index only.
    git("read-tree", CONFIG["copy_tree"], index=private_base_index)
    staged_base = index_rows(git("ls-files", "--stage", "-z", index=private_base_index))
    require(staged_base == {path: {"mode": row["mode"], "git_blob": row["git_blob"]}
                            for path, row in expected.items()}, "prior frozen tree does not identify the complete donor source")
    actual_base_tree = git("write-tree", index=private_base_index).decode().strip()
    require(actual_base_tree == CONFIG["copy_tree"], "prior candidate tree differs")
    # Seed the new index so already-tracked ignored files remain tracked.
    # This is a preparation mutation of the new repository only.
    git("read-tree", CONFIG["copy_tree"])
    for name, row in expected.items():
        remaining()
        destination = ROOT / safe_relative(name)
        destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        content, _ = regular(donor / name, 16 * 1024 * 1024)
        require(digest(content) == row["sha256"] and blob(content) == row["git_blob"],
                "base source changed before copy")
        create(destination, content)
        destination.chmod(0o700 if row["mode"] == "100755" else 0o600)
    require(snapshot(ROOT, expected) == expected, "independent single-link copy differs")
    changes = CONFIG["changes"]
    require(changes == [] and CONFIG["authoring_paths"] == [],
            "integrated source is already published; no author overlay is allowed")
    for row in changes:
        path = safe_relative(row["path"])
        before = row["before"]
        destination = ROOT / path
        if before is None:
            require(path not in expected and not destination.exists(), "new source path already exists")
        else:
            content, _ = regular(destination)
            require(len(content) == before["bytes"] and digest(content) == before["sha256"]
                    and blob(content) == before["git_blob"], "authoring predecessor bytes differ")
        after_bytes = row["content"].encode("utf-8")
        require(len(after_bytes) == row["after"]["bytes"] and digest(after_bytes) == row["after"]["sha256"]
                and blob(after_bytes) == row["after"]["git_blob"], "authoring successor bytes differ")
        if before is None:
            create(destination, after_bytes)
        else:
            temporary = destination.with_name(destination.name + ".authoring-new")
            create(temporary, after_bytes)
            temporary.replace(destination)
        destination.chmod(0o700 if row["mode"] == "100755" else 0o600)
    paths = set(expected) | {row["path"] for row in changes}
    written = snapshot(ROOT, paths)
    allowed = set(CONFIG["authoring_paths"]) | set(CONFIG["derived_paths"])
    ast_rows = []
    syntax_paths = CONFIG["syntax_check_paths"]
    require(type(syntax_paths) is list and syntax_paths == sorted(set(syntax_paths))
            and syntax_paths and all(path.endswith(".py") and path in expected for path in syntax_paths),
            "reviewed published-source Python inventory differs")
    for path in syntax_paths:
        source_bytes, _ = regular(ROOT / safe_relative(path))
        require(digest(source_bytes) == expected[path]["sha256"]
                and blob(source_bytes) == expected[path]["git_blob"],
                "published syntax input differs from the exact source")
        ast.parse(source_bytes.decode("utf-8"), filename=path)
        ast_rows.append({"path": path, "source_sha256": digest(source_bytes),
                         "published_source": True, "test_executed": False})
    create(OUT / "authoring-ast.json", wire(ast_rows))
    core_closure()
    # Only affected official authoring commands are run here. The complete77-component
    # loop and full Core qualification remain unmodified in the product workflow.
    component_order = CONFIG["official_generator_order"]
    require(type(component_order) is list and len(component_order) == 77
            and len(set(component_order)) == 77,
            "exact merged published 77-component generator inventory required")
    workflow = (ROOT / ".github/workflows/hia-core.yml").read_text()
    actual_order = workflow.split("for component in ", 1)[1].split("; do", 1)[0].split()
    require(actual_order == component_order, "official source loop differs")
    old_workflow = (donor / ".github/workflows/hia-core.yml").read_text()
    old_order = old_workflow.split("for component in ", 1)[1].split("; do", 1)[0].split()
    require(old_order == component_order and len(old_order) == 77
            and component_order.count("scalar_helper_module_object") == 1
            and component_order.count("scalar_helper_module_frontend") == 1
            and component_order.count("borrowed_module_object") == 1
            and component_order.count("borrowed_module_frontend") == 1
            and component_order.count("borrowed_module_linker") == 1
            and component_order.count("scalar_module_object") == 1
            and component_order.count("selfhost_keyword_modules") == 1,
            "retained official component order changed")
    require(all("tools/generate_hia_" + name + ".py" in paths
                for name in component_order), "official generator source is missing")
    old_hia = {path for path in expected if path.endswith(".hepta")}
    old_generators = {"tools/generate_hia_" + name + ".py" for name in old_order}
    require(len(old_hia) == CONFIG["retained_hia_count"], "retained HIA inventory differs")
    paths |= set(CONFIG["derived_paths"])
    require(len(paths) == CONFIG["expected_candidate_file_count"] == 3303,
            "expected complete unified source path count differs")
    arguments = [
        ["-B", "tools/generate_hia_agent_native_contract.py"],
        ["-B", "-m", "tools.generate_hia_scalar_helper_module_object"],
        ["-B", "-m", "tools.generate_hia_scalar_helper_module_frontend"],
        ["-B", "-m", "tools.generate_hia_borrowed_module_object"],
        ["-B", "-m", "tools.generate_hia_borrowed_module_frontend"],
        ["-B", "-m", "tools.generate_hia_borrowed_module_linker"],
        ["-B", "-m", "tools.generate_hia_agent_journal"],
        ["-B", "-m", "tools.generate_hia_selfhost_keyword_modules"],
        ["-B", "-m", "tools.generate_hia_agent_data_json"],
        ["-B", "-m", "tools.generate_hia_agent_snapshot_json"],
        ["-B", "-m", "tools.generate_hia_arm64_scalar_packet"],
        ["-B", "-m", "tools.generate_hia_composite_types"],
        ["-B", "-m", "tools.generate_hia_core_admission"],
        ["-B", "-m", "tools.generate_hia_core_json_frontend"],
        ["-B", "-m", "tools.generate_hia_core_patch"],
        ["-B", "-m", "tools.generate_hia_core_workspace_facts"],
        ["-B", "-m", "tools.generate_hia_core_workspace_json"],
        ["-B", "-m", "tools.generate_hia_core_workspace_materialize"],
        ["-B", "-m", "tools.generate_hia_function_shape"],
        ["-B", "-m", "tools.generate_hia_json_canonical"],
        ["-B", "-m", "tools.generate_hia_json_decode"],
        ["-B", "-m", "tools.generate_hia_json_preflight"],
        ["-B", "-m", "tools.generate_hia_nominal_json"],
        ["-B", "-m", "tools.generate_hia_program_shape"],
        ["-B", "-m", "tools.generate_hia_worker_request"],
        ["-B", "tests/test_hia_selfhost_language_coverage.py", "--generate-inventory"],
        ["-B", "tools/generate_hia_selfhost_contract.py"],
    ]
    require(arguments == CONFIG["generation_arguments"],
            "twenty-seven reviewed official generation commands differ")
    generation = [[sys.executable, *command] for command in arguments]
    require(CONFIG["official_generation_commands_per_round"] == len(generation) == 27,
            "scoped official generation count differs")
    round_maps = []
    for iteration in (1, 2):
        for command in generation:
            run(command, cwd=ROOT)
        current = snapshot(ROOT, paths)
        require(all(current[path] == expected[path] for path in expected if path not in allowed),
                "official generation changed source outside the reviewed boundary")
        require(set(current) == paths, "source path set changed")
        require(all(current[path] == written[path] for path in CONFIG["authoring_paths"]),
                "official generation changed an authored implementation")
        round_maps.append(current)
        create(OUT / ("generation-round-%d.json" % iteration), wire(current))
    require(round_maps[0] == round_maps[1], "scoped official generation is not byte-idempotent")
    unchanged_paths = (old_hia - set(CONFIG["derived_paths"])) | old_generators | {
        "tools/hia_selfhost_names.py", "tools/hia_selfhost_limits.py", "setup.py", "pyproject.toml"}
    require(set(CONFIG["derived_paths"]) == {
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
        "examples/hia_bootstrap/worker_request.hepta"},
        "exact thirty generated paths required")
    require(all(row["path"] in written and written[row["path"]]["sha256"] == row["after"]["sha256"]
                for row in changes), "authored bytes changed")
    require(len(old_hia) == 195
            and len([name for name in paths if name.endswith(".hepta")]) == len(old_hia),
            "all195 HIA paths already exist in this exact source; generation adds no source path")
    require(all(round_maps[1][path] == expected[path] for path in unchanged_paths),
            "retained HIA/compiler/generator/package sources changed")
    create(OUT / "retained-source-preservation.json", wire({
        "published_parent": CONFIG["base_commit"], "tree": CONFIG["base_tree"],
        "existing_generator_count": len(old_generators), "existing_hia_count": len(old_hia),
        "paths": {path: round_maps[1][path] for path in sorted(unchanged_paths)},
        "unchanged": True,
        "retained_component_generators_not_reexecuted": sorted(old_generators - {
            command[2].replace(".", "/") + ".py" for command in arguments
            if command[1] == "-m"}),
        "catalog_dependent_original_generator_reexecuted": "tools/generate_hia_agent_journal.py",
        "journal_catalog_digest_words": 4, "journal_output_files": 1}))
    # This is the complete product source qualification, not a metadata command.
    # Preserve its unconditional product-CI invocation and its pending result.
    core_ci_command = "      - run: python -B tools/check_hia_core_only.py"
    require(workflow.splitlines().count(core_ci_command) == 1,
            "complete Core gate must remain in the reviewed product source workflow")
    deferred_core = {
        "schema": "hepta.audit.deferred-product-source-qualification.v1",
        "status": "DEFERRED_TO_ORIGINAL_SOURCE_CI", "result": "PENDING",
        "accepted_as_pass": False, "executed_by_metadata": False,
        "workflow": ".github/workflows/hia-core.yml", "job": "source",
        "workflow_sha256": written[".github/workflows/hia-core.yml"]["sha256"],
        "command": ["python", "-B", "tools/check_hia_core_only.py"],
        "reason": "Full source qualification remains in the unconditional product Source CI; no metadata timeout is enlarged.",
    }
    create(OUT / "deferred-source-qualification.json", wire(deferred_core))
    run([sys.executable, "-B", "tools/generate_hia_selfhost_contract.py", "--check"], cwd=ROOT)
    run([sys.executable, "-B", "-m", "tools.generate_hia_scalar_helper_module_object", "--check"], cwd=ROOT)
    run([sys.executable, "-B", "-m", "tools.generate_hia_scalar_helper_module_frontend", "--check"], cwd=ROOT)
    run([sys.executable, "-B", "-m", "tools.generate_hia_borrowed_module_object", "--check"], cwd=ROOT)
    run([sys.executable, "-B", "-m", "tools.generate_hia_borrowed_module_frontend", "--check"], cwd=ROOT)
    run([sys.executable, "-B", "-m", "tools.generate_hia_borrowed_module_linker", "--check"], cwd=ROOT)
    run([sys.executable, "-B", "-m", "tools.generate_hia_selfhost_keyword_modules", "--check"], cwd=ROOT)
    capacity_inspector = """import json,sys
from pathlib import Path
from hashlib import sha256
root=Path(sys.argv[1]);sys.path.insert(0,str(root))
from hepta.hia_agent_assembly import assemble_program
from tools.hia_selfhost_limits import MAX_INSTRUCTIONS,MAX_CORE_NODES,MAX_RELOCATIONS
path=sys.argv[2]
raw=(root/path).read_bytes();doc=assemble_program(raw).as_dict()
rows=[]
for function in doc['functions']:
 blocks=function['blocks']
 names={p['name'] for block in blocks for p in [*block['params'],*(p for op in block['ops'] for p in op['out'])]}
 rows.append({'name':function['name'],'blocks':len(blocks),'instructions':sum(len(b['ops']) for b in blocks),'SSA_names':len(names),'maximum_block_parameters':max(len(b['params']) for b in blocks)})
result={'path':path,'source_bytes':len(raw),'source_sha256':sha256(raw).hexdigest(),
 'functions':len(rows),'blocks':sum(r['blocks'] for r in rows),
 'instructions':sum(r['instructions'] for r in rows),'per_function':rows,
 'retained_limits':{'instructions':MAX_INSTRUCTIONS,'core_nodes':MAX_CORE_NODES,'relocations':MAX_RELOCATIONS},
 'capacity_observation_only':True,'native_entries':0,'vm_invocations':0}
print(json.dumps(result,sort_keys=True))
"""
    def record_component_capacity(source_path, record_name):
        capacity_raw = run([sys.executable, "-I", "-B", "-c", capacity_inspector, str(ROOT), source_path], cwd=ROOT)
        capacity = json.loads(capacity_raw)
        require(capacity["retained_limits"] == {"instructions": 8192, "core_nodes": 262144, "relocations": 12000},
                "original compiler limits changed")
        require(capacity["functions"] <= 128 and capacity["blocks"] <= 1536
                and capacity["instructions"] <= 8192
                and all(row["blocks"] <= 256 and row["SSA_names"] <= 2048
                        and row["maximum_block_parameters"] <= 16 for row in capacity["per_function"]),
                "original compiler capacities exceeded")
        require(capacity["path"] == source_path and capacity["path"] in paths
                and round_maps[1][capacity["path"]]["sha256"] == capacity["source_sha256"]
                and round_maps[1][capacity["path"]]["size"] == capacity["source_bytes"],
                "capacity is not bound to this actual generated component source")
        create(OUT / record_name, wire(capacity))
    record_component_capacity("examples/hia_bootstrap/scalar_helper_module_object.hepta",
                              "helper-module-component-capacity.json")
    record_component_capacity("examples/hia_bootstrap/scalar_helper_module_frontend.hepta",
                              "packet-module-component-capacity.json")
    record_component_capacity("examples/hia_bootstrap/borrowed_module_object.hepta",
                              "borrowed-object-component-capacity.json")
    record_component_capacity("examples/hia_bootstrap/borrowed_module_frontend.hepta",
                              "borrowed-frontend-component-capacity.json")
    record_component_capacity("examples/hia_bootstrap/borrowed_module_linker.hepta",
                              "borrowed-linker-component-capacity.json")
    loader = """import json,sys,unittest
from pathlib import Path
root=Path(sys.argv[1]);sys.path.insert(0,str(root))
selectors=json.loads(sys.argv[2]);rows=[]
def ids(suite):
 for item in suite:
  if isinstance(item,unittest.TestSuite):yield from ids(item)
  else:yield item.id()
for selector in selectors:
 suite=unittest.defaultTestLoader.loadTestsFromName(selector)
 names=list(ids(suite))
 if unittest.defaultTestLoader.errors or any('_FailedTest' in name for name in names):raise RuntimeError('loader error')
 rows.append({'selector':selector,'count':len(names),'test_ids':names})
locations={}
for name,module in tuple(sys.modules.items()):
 if name.split('.')[0] in ('hepta','tools','tests') and getattr(module,'__file__',None):
  path=Path(module.__file__).resolve()
  if not path.is_relative_to(root):raise RuntimeError('wrong import source '+name)
  locations[name]=str(path.relative_to(root))
print(json.dumps({'rows':rows,'import_locations':locations,'tests_executed':0},sort_keys=True))
"""
    loader_raw = run([sys.executable, "-I", "-B", "-c", loader, str(ROOT),
                      json.dumps(CONFIG["selectors"])], cwd=ROOT, limit=30)
    loaded = json.loads(loader_raw)
    require({row["selector"]: row["count"] for row in loaded["rows"]} ==
            CONFIG["expected_selector_counts"], "actual loader denominator differs from reviewed declarations")
    require({row["selector"]: row["test_ids"] for row in loaded["rows"]} ==
            CONFIG["expected_selector_ids"], "actual loader IDs differ from reviewed declarations")
    create(OUT / "actual-loader-inventory.json", wire(loaded))
    after = snapshot(ROOT, paths)
    require(after == round_maps[1], "post-generation metadata checks changed source")
    # Materialize exact verified objects and index records; do not trust git-add
    # stat-cache decisions after source-copy/generation. All temporary indexes
    # remain in OUT, outside the complete product source path set.
    changed_for_index = sorted(path for path, row in after.items()
                               if expected.get(path) != row)
    require(set(CONFIG["authoring_paths"]) <= set(changed_for_index) <= allowed
            and CONFIG["authoring_paths"] == [] and len(allowed) == 30
            and sorted(allowed) == CONFIG["allowed_source_changes"],
            "deterministic index permits only the thirty official derived outputs")
    unchanged_derived = sorted(set(CONFIG["derived_paths"]) - set(changed_for_index))
    actual_hashes = []
    for path in changed_for_index:
        content, info = regular(ROOT / path, 16 * 1024 * 1024)
        row = after[path]
        require(len(content) == row["size"] and digest(content) == row["sha256"]
                and blob(content) == row["git_blob"]
                and bool(info.st_mode & 0o111) == (row["mode"] == "100755"),
                "verified source differs before deterministic Git object write")
        actual_blob = git("hash-object", "-w", "--no-filters", "--stdin",
                          input_bytes=content).decode("ascii").strip()
        require(actual_blob == row["git_blob"], "Git object write differs from exact captured bytes")
        actual_hashes.append(actual_blob)
    exact_stages = {path: {"mode": row["mode"], "git_blob": row["git_blob"]}
                    for path, row in after.items()}
    require(all(row["mode"] in ("100644", "100755") for row in exact_stages.values()),
            "deterministic index accepts only original ordinary source modes")
    index_input = b"".join((row["mode"] + " " + row["git_blob"] + "\t" + path).encode("utf-8")
                            + b"\0" for path, row in sorted(exact_stages.items()))
    create(OUT / "candidate-index-info.bin", index_input)
    build_index = OUT / "candidate-build.index"
    require(not build_index.exists(), "fresh private construction index required")
    git("read-tree", "--empty", index=build_index)
    git("update-index", "-z", "--index-info", index=build_index, input_bytes=index_input)
    require(index_rows(git("ls-files", "--stage", "-z", index=build_index)) == exact_stages,
            "complete deterministic source index differs")
    tree = git("write-tree", index=build_index).decode().strip()
    build_index_raw, _ = regular(build_index, 2 * 1024 * 1024)
    live_index = ROOT / ".git/index"
    new_live_index = ROOT / ".git/index.preparation-final"
    create(new_live_index, build_index_raw)
    new_live_index.replace(live_index)
    create(OUT / "deterministic-index.json", wire({
        "schema": "hepta.audit.complete-source-index-construction.v1",
        "source_count": len(exact_stages), "changed_paths": changed_for_index,
        "objects_written": dict(zip(changed_for_index, actual_hashes)),
        "index_input": artifact(OUT / "candidate-index-info.bin"),
        "index": artifact(build_index), "tree": tree, "full_stage_map": exact_stages,
        "temporary_indexes_outside_source": True, "git_add_used": False,
        "source_path_guard_reduced": False}))
    live_head = ROOT / ".git/HEAD"
    index_frozen, _ = regular(live_index, 2 * 1024 * 1024)
    head_frozen, _ = regular(live_head, 4096)
    require(head_frozen == b"ref: refs/heads/authoring/typed-workspace-unified-a6095-v1\n"
            and not (ROOT / ".git/refs/heads/authoring/typed-workspace-unified-a6095-v1").exists(),
            "new private Git HEAD must remain honestly unborn")
    audit_index = OUT / "candidate-private.index"
    create(audit_index, index_frozen)
    staged = index_rows(git("ls-files", "--stage", "-z", index=audit_index))
    require(staged == {path: {"mode": row["mode"], "git_blob": row["git_blob"]}
                       for path, row in after.items()}, "final index/source differs")
    git("diff", "--cached", "--check", CONFIG["base_tree"], index=audit_index)
    patch = git("diff", "--cached", "--full-index", "--binary", CONFIG["base_tree"], index=audit_index)
    actual_changed = git("diff", "--cached", "--name-only", "-z", CONFIG["base_tree"], index=audit_index).split(b"\0")
    actual_changed = sorted(item.decode() for item in actual_changed if item)
    require(actual_changed == changed_for_index
            and set(CONFIG["authoring_paths"]) <= set(actual_changed) <= allowed,
            "actual Git diff must equal the full captured source differences")
    original_catalog = regular(donor / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json")[0]
    current_catalog = regular(ROOT / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json")[0]
    parent_tools = json.loads(original_catalog)["tools"]
    tools = json.loads(current_catalog)["tools"]
    require([row["name"] for row in tools] == [row["name"] for row in parent_tools]
            == CONFIG["required_caller_tool_names"] and len(tools) == 11,
            "eleven original tool names/order required")
    schema_changes = [old_tool["name"] for old_tool, new_tool in zip(parent_tools, tools)
                      if old_tool["inputSchema"] != new_tool["inputSchema"]]
    require(CONFIG["allowed_catalog_input_schema_extensions"] == {}
            and schema_changes == [] and tools == parent_tools,
            "all eleven generated-parent tool contracts must remain unchanged")
    schema_check_raw = regular(ROOT / "docs/HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json")[0]
    schema_check = json.loads(schema_check_raw)
    require(schema_check["catalog_sha256"] == digest(current_catalog)
            and schema_check["generator_sha256"] == after["tools/generate_hia_agent_native_contract.py"]["sha256"]
            and schema_check["tool_count"] == 11 and schema_check["schema_count"] == 22
            and schema_check["runtime_catalog_check"] == {"status": "not_run"}
            and schema_check["checks"] and all(row["passed"] is True for row in schema_check["checks"])
            and schema_check["check_count"] == len(schema_check["checks"]),
            "actual official design-time schema report differs")
    create(OUT / "catalog-interface-delta.json", wire({
        "old_catalog": expected["docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"],
        "new_catalog": after["docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"],
        "caller_tools": CONFIG["required_caller_tool_names"], "annotations_unchanged": True,
        "changed_input_schema_tools": schema_changes,
        "schema_fixture_count": schema_check["check_count"],
        "schema_check": after["docs/HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json"],
        "wire_shape_checks_only": True, "installed_worker_query_performed": False,
        "actual_runtime_pair": None, "runtime_integration_qualified": False}))
    inspector = """import json,sys
from pathlib import Path
root=Path(sys.argv[1]);sys.path.insert(0,str(root))
from tools.hia_selfhost_contract import SOURCE_FILES,file_digests
from hashlib import sha256
explicit=set(SOURCE_FILES)
expanded=explicit|{p.relative_to(root).as_posix() for p in (root/'hepta').rglob('*.py')}
actual=file_digests(root)
contract=json.loads((root/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())
assert set(actual)==expanded and contract['source_identity']['files']==actual
for path,value in actual.items():assert sha256((root/path).read_bytes()).hexdigest()==value
print(json.dumps({'explicit_paths':sorted(explicit),'expanded_paths':sorted(expanded),
 'source_authority':actual,'closure_file_count':len(actual)+1,
 'self_included_separately':'docs/HIA_SELFHOST_CORE_SUPPORT.json'},sort_keys=True))
"""
    authority_raw = run([sys.executable, "-I", "-B", "-c", inspector, str(ROOT)], cwd=ROOT)
    authority_record = json.loads(authority_raw)
    authority = authority_record["source_authority"]
    require(sorted(authority) == CONFIG["expected_authority_paths"]
            and len(authority) + 1 == CONFIG["expected_source_closure"] == 1103,
            "complete new authority path set or denominator differs")
    require(all(path in after and after[path]["sha256"] == value
                for path, value in authority.items()), "actual expanded authority differs")
    create(OUT / "source-authority-expanded.json", wire(authority_record))
    create(OUT / "generated-authority.json", wire({
        "catalog": after["docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"],
        "catalog_byte_identical_to_parent": current_catalog == original_catalog,
        "catalog_interface_delta": artifact(OUT / "catalog-interface-delta.json"), "caller_tools": 11,
        "contract": after["docs/HIA_SELFHOST_CORE_SUPPORT.json"],
        "actual_authority_member_count": len(authority),
        "actual_closure_file_count": len(authority) + 1,
        "source_rule": "set(SOURCE_FILES) | all hepta/**/*.py; contract added separately by official cold",
        "actual_generated_changed_paths": [path for path in actual_changed
                                           if path not in CONFIG["authoring_paths"]],
        "native_execution": False}))
    create(OUT / "generated-output-inventory.json", wire({
        "schema": "hepta.audit.unified-generated-output-inventory.v1",
        "files": {path: after[path] for path in CONFIG["derived_paths"]},
        "source_manifest_encoding": "UTF-8 json.dumps(sort_keys=True,indent=2,ensure_ascii=False)+LF",
        "source_manifest_bytes": len(wire(after)), "source_manifest_sha256": digest(wire(after)),
        "source_manifest_git_blob": blob(wire(after)), "source_count": len(after),
        "source_bytes": sum(row["size"] for row in after.values()),
        "derived_bytes_are_official_outputs": True, "qualification_pass": False}))
    names = []
    for directory, directories, filenames in os.walk(ROOT):
        directories[:] = [name for name in directories if name != ".git"]
        names.extend(str((Path(directory) / name).relative_to(ROOT)) for name in filenames)
    require(set(names) == set(after), "actual full source path set differs")
    require(regular(live_index)[0] == index_frozen and regular(live_head)[0] == head_frozen,
            "frozen live Git bytes changed during auditing")
    require(snapshot(ROOT, paths) == after, "final source changed")
    donor_after = snapshot(donor, expected)
    require(donor_after == donor_before and regular(donor_git / "HEAD")[0] == head_before
            and regular(donor_git / "index")[0] == index_before, "original donor source or Git bytes changed")
    require(regular(input_path)[0] == raw and Path(__file__).read_bytes() == method_raw,
            "preparation input or method changed")
    tool_after = {name: artifact(name) for name in tool_before}
    require(tool_after == tool_before, "metadata tools changed")
    create(OUT / "candidate.patch", patch)
    create(OUT / "full-source-manifest.json", wire(after))
    create(OUT / "donor-source-after.json", wire(donor_after))
    create(OUT / "candidate-HEAD-frozen.bin", head_frozen)
    create(OUT / "candidate-index-frozen.bin", index_frozen)
    frozen = {"tree": tree, "head": head_frozen.decode(), "head_is_unborn": True,
        "head_sha256": digest(head_frozen), "index_sha256": digest(index_frozen),
        "index_bytes": len(index_frozen), "source_count": len(after),
        "source_bytes": sum(row["size"] for row in after.values()),
        "source_manifest": artifact(OUT / "full-source-manifest.json"),
        "patch": artifact(OUT / "candidate.patch"), "changed_paths": actual_changed,
        "published_base_commit": CONFIG["base_commit"], "published_base_tree": CONFIG["base_tree"],
        "actual_commit_materialized": False, "source_export_required": True,
        "preserved_parent_source_tree": CONFIG["copy_tree"],
        "authored_checkpoint_manifest_blob": CONFIG["checkpoint_manifest_blob"],
        "authored_overlay_blobs": CONFIG["checkpoint_overlays"],
        "authored_paths": CONFIG["authoring_paths"],
        "actual_runtime_pair": None,
        "source_qualification_and_installed_identity": "PENDING_NEW_SOURCE",
        "official_generated_changed_paths": [path for path in actual_changed
                                              if path not in CONFIG["authoring_paths"]],
        "generated_authority": artifact(OUT / "generated-authority.json"),
        "tools": tool_after, "alternates": stores, "donor_unchanged": True,
        "source_physical_modes": {"100644": 0o600, "100755": 0o700},
        "closure_file_count": len(authority) + 1,
        "actual_loader": artifact(OUT / "actual-loader-inventory.json"),
        "generated_output_inventory": artifact(OUT / "generated-output-inventory.json"),
        "component_capacity": artifact(OUT / "helper-module-component-capacity.json"),
        "packet_component_capacity": artifact(OUT / "packet-module-component-capacity.json"),
        "borrowed_object_capacity": artifact(OUT / "borrowed-object-component-capacity.json"),
        "borrowed_frontend_capacity": artifact(OUT / "borrowed-frontend-component-capacity.json"),
        "borrowed_linker_capacity": artifact(OUT / "borrowed-linker-component-capacity.json"),
        "deferred_source_qualification": artifact(OUT / "deferred-source-qualification.json"),
        "donor_actual_index_tree": donor_index_tree, "donor_actual_head": head_before.decode("ascii")}
    publication_paths = sorted(allowed)
    projection = {"schema": "hepta.audit.typed-workspace-unified-publication-projection.v1",
        "scope": "METADATA_ONLY_NOT_QUALIFICATION", "published_parent": CONFIG["base_commit"],
        "parent_tree": CONFIG["base_tree"], "candidate_tree": tree,
        "changed_paths": actual_changed, "publication_paths": publication_paths,
        "unchanged_official_generated_paths": unchanged_derived, "files": {
            name: {**after[name], "artifact_relative_path": "Hepta-metadata-attempt01/" + name}
            for name in publication_paths},
        "source_manifest": artifact(OUT / "full-source-manifest.json"),
        "patch": artifact(OUT / "candidate.patch"),
        "execution_environment": CONFIG["execution_environment"],
        "artifact_bytes_must_be_independently_checked_against_manifest": True}
    create(OUT / "publication-projection.json", wire(projection))
    frozen.update(execution_environment=CONFIG["execution_environment"],
        donor_published_commit_materialized=True, publication_paths=publication_paths,
        unchanged_official_generated_paths=unchanged_derived,
        publication_projection=artifact(OUT / "publication-projection.json"),
        deterministic_index=artifact(OUT / "deterministic-index.json"),
        private_ai395_metadata_or_qualification_inherited=False)
    create(OUT / "candidate-freeze.json", wire(frozen))
    return {"status": "PASS", "scope": "METADATA_ONLY_NOT_QUALIFICATION",
            "candidate": frozen, "actual_loader": loaded["rows"],
            "generation_rounds": 2, "generation_commands": 2 * len(generation),
            "final_checker_commands": 7, "capacity_inspector_commands": 5,
            "authority_inspector_commands": 1, "loader_commands": 1,
            "idempotent": True, "core_import_closure_exact": True,
            "core_source_qualification": deferred_core, "qualification_pass": False,
            "tests_executed": 0, "compiler_executions": 0,
            "native_qualification": False, "cold_qualification": False, "solver_qualification": False,
            "runtime_integration": "PENDING_NEW_PAIR", "prior_qualification_inherited": False}

if __name__ == "__main__":
    summary = {"status": "FAIL", "scope": "METADATA_ONLY_NOT_QUALIFICATION"}
    try:
        summary = main()
    except BaseException as error:
        summary.update(error_type=type(error).__name__, error=str(error),
                       traceback=traceback.format_exc())
        raise
    finally:
        summary.update(seconds=time.monotonic() - STARTED, commands=COMMANDS,
                       private_capacity_probe=CAPACITY)
        if OUT is not None:
            create(OUT / "summary.json", (json.dumps(
                summary, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                allow_nan=False) + "\n").encode("utf-8"))
