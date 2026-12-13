"""Independent metadata for one existing Typed resource registration on exact9e6; no qualification is claimed."""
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
    require(expected == actual and found == boundaries, "explicit Core import closure differs; stop for review")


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
    require(CONFIG["parent_binding_finalized"] is True, "parent/method binding is not finalized")
    require(CONFIG["schema"] == "hepta.audit.typed-resource-registration.prepare-input.v1",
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
            "actual published9e6 parent and identical source tree required")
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
    require(sys.version_info[:3] == (3, 14, 10), "official9e6 source workflow Python3.14.10 pin required")
    run([str(GIT), "-c", "init.defaultBranch=authoring/typed-resource-registration-a6095-v1", "init", "--quiet", str(ROOT)])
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
    require(type(changes) is list and len({row["path"] for row in changes}) == len(changes)
            and sorted(row["path"] for row in changes) == CONFIG["authoring_paths"],
            "authoring path boundary differs")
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
    unchanged_generated = set(CONFIG["unchanged_official_generated_paths"])
    expected_changed = set(CONFIG["expected_actual_changed_paths"])
    require(len(CONFIG["authoring_paths"]) == 1 and len(CONFIG["derived_paths"]) == 4
            and len(allowed) == 5 and unchanged_generated == {
                "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json",
                "docs/HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json",
                "docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json"}
            and expected_changed == allowed - unchanged_generated and len(expected_changed) == 2,
            "one authored, four generated publication paths and two actual changes required")
    ast_rows = []
    for row in changes:
        if row["path"].endswith(".py"):
            ast.parse((ROOT / row["path"]).read_text(), filename=row["path"])
            ast_rows.append({"path": row["path"], "test_executed": False})
    create(OUT / "authoring-ast.json", wire(ast_rows))
    core_closure()
    # This slice adds no HIA component or compiler generator. Every retained
    # component and generated HIA byte remains bound to the exact9e6 parent.
    component_order = CONFIG["official_generator_order"]
    require(type(component_order) is list and len(component_order) == 72
            and len(set(component_order)) == 72,
            "exact72 retained official generator order required")
    workflow = (ROOT / ".github/workflows/hia-core.yml").read_text()
    actual_order = workflow.split("for component in ", 1)[1].split("; do", 1)[0].split()
    require(actual_order == component_order, "official source loop differs")
    old_workflow = (donor / ".github/workflows/hia-core.yml").read_text()
    old_order = old_workflow.split("for component in ", 1)[1].split("; do", 1)[0].split()
    require(len(old_order) == 72 and component_order == old_order
            and component_order.count("scalar_module_object") == 1
            and component_order.count("selfhost_keyword_modules") == 1,
            "retained official component order changed")
    require(all("tools/generate_hia_" + name + ".py" in paths
                for name in component_order), "official generator source is missing")
    old_hia = {path for path in expected if path.endswith(".hepta")}
    old_generators = {"tools/generate_hia_" + name + ".py" for name in old_order}
    require(len(old_hia) == CONFIG["retained_hia_count"], "retained HIA inventory differs")
    paths |= set(CONFIG["derived_paths"])
    require(len(paths) == CONFIG["expected_candidate_file_count"] == 3237,
            "complete Typed resource candidate source path count differs")
    generation = [
        [sys.executable, "-B", "tools/generate_hia_agent_native_contract.py"],
        [sys.executable, "-B", "tests/test_hia_selfhost_language_coverage.py", "--generate-inventory"],
        [sys.executable, "-B", "tools/generate_hia_selfhost_contract.py"],
    ]
    require(CONFIG["official_generation_commands_per_round"] == len(generation) == 3,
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
    require(all(round_maps[1][path] == expected[path] for path in unchanged_generated),
            "official catalog/schema/language coverage must regenerate to unchanged parent bytes")
    before_support = json.loads(regular(donor / "docs/HIA_SELFHOST_CORE_SUPPORT.json")[0])
    after_support = json.loads(regular(ROOT / "docs/HIA_SELFHOST_CORE_SUPPORT.json")[0])
    semantic = lambda value: {key: item for key, item in value.items() if key != "source_identity"}
    require(semantic(before_support) == semantic(after_support),
            "this source-only extension must not change support semantics")
    create(OUT / "language-coverage-projection.json", wire({
        "schema": "hepta.audit.typed-resource-registration-language-projection.v1",
        "source_identity_is_excluded_by_original_semantic_contract": True,
        "support_semantics_unchanged": True,
        "language_coverage_byte_identical_to_parent": True,
        "publication_paths": sorted(allowed), "expected_actual_changed_paths": sorted(expected_changed),
        "unchanged_generated": {path: round_maps[1][path] for path in sorted(unchanged_generated)},
        "execution_evidence": False}))
    unchanged_paths = old_hia | old_generators | {
        "tools/hia_selfhost_names.py", "tools/hia_selfhost_limits.py",
        "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json", "docs/HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json",
        "hepta/hia_core_admission_sources.py", "setup.py", "pyproject.toml",
        "docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json", "tests/test_hia_selfhost_language_coverage.py",
        "tools/generate_hia_selfhost_contract.py",
        "hepta/hia_translation_validation.py", "hepta/hia_scalar_proof_contract.py"}
    require(all(round_maps[1][path] == expected[path] for path in unchanged_paths),
            "retained HIA/compiler/generator/catalog/package sources changed")
    create(OUT / "retained-source-preservation.json", wire({
        "published_parent": CONFIG["base_commit"], "tree": CONFIG["base_tree"],
        "existing_generator_count": len(old_generators), "existing_hia_count": len(old_hia),
        "paths": {path: round_maps[1][path] for path in sorted(unchanged_paths)},
        "unchanged": True, "old_generators_reexecuted": False}))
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
    coverage_check = """import json,sys
from pathlib import Path
from hashlib import sha256
root=Path(sys.argv[1]);sys.path.insert(0,str(root))
from tests.test_hia_selfhost_language_coverage import validate_inventory,COVERAGE_PATH
inventory=validate_inventory()
raw=(root/COVERAGE_PATH).read_bytes()
print(json.dumps({'schema':inventory['schema'],'path':COVERAGE_PATH,
 'bytes':len(raw),'sha256':sha256(raw).hexdigest(),'tests_executed':0,
 'native_executed':0,'solver_executed':0},sort_keys=True))
"""
    coverage_raw = run([sys.executable, "-I", "-B", "-c", coverage_check, str(ROOT)], cwd=ROOT)
    coverage = json.loads(coverage_raw)
    require(coverage["path"] == "docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json"
            and coverage["schema"] == "hepta.hia.selfhost-language-coverage.v1"
            and coverage["bytes"] == round_maps[1][coverage["path"]]["size"]
            and coverage["sha256"] == round_maps[1][coverage["path"]]["sha256"]
            and coverage["tests_executed"] == coverage["native_executed"] == coverage["solver_executed"] == 0,
            "official language inventory check does not match the frozen bytes")
    create(OUT / "language-inventory-check.json", wire(coverage))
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
    require(set(changed_for_index) == expected_changed and len(changed_for_index) == 2,
            "deterministic index must contain exactly the two reviewed actual source changes")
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
    require(head_frozen == b"ref: refs/heads/authoring/typed-resource-registration-a6095-v1\n"
            and not (ROOT / ".git/refs/heads/authoring/typed-resource-registration-a6095-v1").exists(),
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
    require(set(actual_changed) == expected_changed and len(actual_changed) == 2,
            "candidate must contain one authored difference and only the generated source contract difference")
    original_catalog = regular(donor / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json")[0]
    current_catalog = regular(ROOT / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json")[0]
    require(current_catalog == original_catalog, "ordinary MCP catalog changed")
    require(len(json.loads(current_catalog)["tools"]) == 11, "eleven retained tools required")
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
    require(len(authority) + 1 == CONFIG["expected_source_closure"] == 1040,
            "complete new authority denominator differs")
    require(all(path in after and after[path]["sha256"] == value
                for path, value in authority.items()), "actual expanded authority differs")
    create(OUT / "source-authority-expanded.json", wire(authority_record))
    create(OUT / "generated-authority.json", wire({
        "catalog": after["docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"],
        "catalog_byte_identical_to_parent": True, "caller_tools": 11,
        "contract": after["docs/HIA_SELFHOST_CORE_SUPPORT.json"],
        "actual_authority_member_count": len(authority),
        "actual_closure_file_count": len(authority) + 1,
        "source_rule": "set(SOURCE_FILES) | all hepta/**/*.py; contract added separately by official cold",
        "actual_generated_changed_paths": [path for path in actual_changed
                                           if path not in CONFIG["authoring_paths"]],
        "native_execution": False}))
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
        "authored_paths": CONFIG["authoring_paths"],
        "official_generated_changed_paths": [path for path in actual_changed
                                              if path not in CONFIG["authoring_paths"]],
        "generated_authority": artifact(OUT / "generated-authority.json"),
        "tools": tool_after, "alternates": stores, "donor_unchanged": True,
        "source_physical_modes": {"100644": 0o600, "100755": 0o700},
        "closure_file_count": len(authority) + 1,
        "actual_loader": artifact(OUT / "actual-loader-inventory.json"),
        "language_coverage_projection": artifact(OUT / "language-coverage-projection.json"),
        "language_inventory_check": artifact(OUT / "language-inventory-check.json"),
        "deferred_source_qualification": artifact(OUT / "deferred-source-qualification.json"),
        "donor_actual_index_tree": donor_index_tree, "donor_actual_head": head_before.decode("ascii")}
    publication_paths = sorted(allowed)
    projection = {"schema": "hepta.audit.typed-resource-registration-github-publication-projection.v1",
        "scope": "METADATA_ONLY_NOT_QUALIFICATION", "published_parent": CONFIG["base_commit"],
        "parent_tree": CONFIG["base_tree"], "candidate_tree": tree,
        "changed_paths": actual_changed, "publication_paths": publication_paths,
        "unchanged_official_generated_paths": sorted(unchanged_generated), "files": {
            name: {**after[name], "artifact_relative_path": "Hepta-metadata-attempt01/" + name}
            for name in publication_paths},
        "source_manifest": artifact(OUT / "full-source-manifest.json"),
        "patch": artifact(OUT / "candidate.patch"),
        "execution_environment": CONFIG["execution_environment"],
        "artifact_bytes_must_be_independently_checked_against_manifest": True}
    create(OUT / "publication-projection.json", wire(projection))
    frozen.update(execution_environment=CONFIG["execution_environment"],
        donor_published_commit_materialized=True, publication_paths=publication_paths,
        unchanged_official_generated_paths=sorted(unchanged_generated),
        publication_projection=artifact(OUT / "publication-projection.json"),
        deterministic_index=artifact(OUT / "deterministic-index.json"),
        prior_e06_metadata_or_qualification_inherited=False)
    create(OUT / "candidate-freeze.json", wire(frozen))
    return {"status": "PASS", "scope": "METADATA_ONLY_NOT_QUALIFICATION",
            "candidate": frozen, "actual_loader": loaded["rows"],
            "generation_rounds": 2, "generation_commands": 2 * len(generation),
            "final_checker_commands": 2, "capacity_inspector_commands": 0,
            "language_inventory_check_commands": 1,
            "authority_inspector_commands": 1, "loader_commands": 1,
            "idempotent": True, "core_import_closure_exact": True,
            "core_source_qualification": deferred_core, "qualification_pass": False,
            "tests_executed": 0, "compiler_executions": 0,
            "native_qualification": False, "cold_qualification": False, "solver_qualification": False}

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
            create(OUT / "summary.json", wire(summary))
