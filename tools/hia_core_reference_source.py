"""Run original Core/reference controls on an explicit, complete source view.

The physical proof caller is always executed with all 24 current tests.  A
separate owned copy then exposes its exactly reviewed predecessor to the
unchanged original reference tests.  This is not current-product, native,
installation or whole-stack qualification.
"""
from __future__ import annotations
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import secrets
import signal
import stat
import subprocess
import sys
import time
import traceback
import unittest

SELF = "tools/hia_core_reference_source.py"
HISTORY = "tools/hia_agent_proof_source_history.py"
PROOF = "tests/test_hia_agent_native_proof_contract.py"
GATE = "tools/run_hia_unittest_gate.py"
HISTORY_PIN = (4000, "96cbd4f82fd93212e7dd726aaecb575c0390b4223b2a86e8cefc9b6ede5f92b7")
CURRENT_PIN = (25975, "b11263806603e5c3c28c14f2ff5a3633bdf18405444744cdac99d2c013936bcb")
PRIOR_PIN = (24953, "cb958dfdac9ae83b421a55c34109247dbda64af85171525969da55ad3a6d1f03")
GATE_PIN = (2935, "3adb7e277e8b5b6dbfb4b7225c84b6c1b73fa98ff7fe32f34bf01a46c74b7fa4")
CORE_BODY_PIN = (13598, "8a85bf4969ac35df225dc95bde9d5807e8b0105fa0db85f483f91ec559d393d6")
CURRENT_SELECTOR = "tests.test_hia_agent_native_proof_contract.ProofContractTests"
INSPECT_SELECTORS = ("tests.test_hia_service_inspection_native.ServiceInspectionSourceTests",)
FOCUSED_SELECTORS = (
    "tests.test_hia_delivery_source9_history",
    "tests.test_hia_retained_control_reader_successor",
    "tests.test_hia_emission_native.EmissionSourceTests.test_frozen_complete_originals_and_caller_inventory_are_unchanged",
    "tests.test_hia_store_artifact_profile_native.StoreArtifactProfileSourceTests.test_eight_originals_transaction_fixture_inventory_and_exact_generated_source",
    "tests.test_hia_store_transaction_native.StoreTransactionSourceTests",
    "tests.test_hia_service_bootstrap_caller_admission.ServiceBootstrapCallerAdmissionTests",
    "tests.test_hia_service_bootstrap_caller_readback.ServiceBootstrapCallerReadbackTests",
    "tests.test_hia_journal_caller_preparation.JournalCallerPreparationSourceTests",
    "tests.test_hia_service_read_native.ServiceReadSourceTests.test_full_original_body_inventory_and_generated_profile",
    *INSPECT_SELECTORS,
)
MAX_FILE = 64 << 20
STAMP_FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_nlink",
                "st_size", "st_mtime_ns", "st_ctime_ns")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, "complete byte string required")
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def require_pin(raw, expected, label):
    require(pin(raw) == {"bytes": expected[0], "sha256": expected[1]},
            "complete source identity differs: " + label)


def canonical(value):
    return (json.dumps(value, ensure_ascii=True, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("ascii")


def stamp(info):
    return {name: getattr(info, name) for name in STAMP_FIELDS}


def directory_identity(info):
    return info.st_dev, info.st_ino, info.st_mode, info.st_uid


def parts(name):
    require(type(name) is str and name and "\\" not in name and "\0" not in name,
            "invalid relative source name")
    value = name.split("/")
    require(all(item not in ("", ".", "..") for item in value), "noncanonical source name")
    return value


class Tree:
    """Hold the root and every traversed parent; never follow an alias."""
    def __init__(self, root):
        original = Path(root)
        require(".." not in original.parts, "parent traversal")
        self.root = original.absolute()
        self.fds = []
        self.anchors = []
        try:
            self.fds.append(os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW))
            for component in self.root.parts[1:]:
                child = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                                dir_fd=self.fds[-1])
                self.anchors.append((self.fds[-1], component, child, os.fstat(child)))
                self.fds.append(child)
            self.fd = self.fds[-1]
            self.identity = directory_identity(os.fstat(self.fd))
            self.check()
        except BaseException:
            self.close()
            raise

    def close(self):
        for fd in reversed(self.fds):
            os.close(fd)
        self.fds = []

    def __enter__(self):
        return self

    def __exit__(self, *unused):
        self.close()

    def check(self):
        for parent, name, child, before in self.anchors:
            for now in (os.fstat(child), os.stat(name, dir_fd=parent, follow_symlinks=False)):
                require(directory_identity(now) == directory_identity(before),
                        "held source ancestor was replaced")

    def _parents(self, components, create=False):
        current = self.fd
        opened, anchors = [], []
        try:
            for name in components:
                if create:
                    try:
                        os.mkdir(name, 0o755, dir_fd=current)
                    except FileExistsError:
                        pass
                child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                                dir_fd=current)
                anchors.append((current, name, child, os.fstat(child)))
                opened.append(child)
                current = child
            return current, opened, anchors
        except BaseException:
            for fd in reversed(opened):
                os.close(fd)
            raise

    def _check_parents(self, anchors):
        for parent, name, child, before in anchors:
            for now in (os.fstat(child), os.stat(name, dir_fd=parent, follow_symlinks=False)):
                require(directory_identity(now) == directory_identity(before),
                        "source parent changed during complete read/write")
        self.check()

    def read(self, name, maximum=MAX_FILE):
        components = parts(name)
        parent, opened, anchors = self._parents(components[:-1])
        fd = None
        try:
            fd = os.open(components[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                         dir_fd=parent)
            before = os.fstat(fd)
            require(stat.S_ISREG(before.st_mode) and before.st_uid == os.geteuid()
                    and before.st_nlink == 1 and before.st_size <= maximum,
                    "source must be one owned bounded ordinary file: " + name)
            chunks, total = [], 0
            while True:
                block = os.read(fd, min(1 << 20, maximum + 1 - total))
                if not block:
                    break
                chunks.append(block)
                total += len(block)
                require(total <= maximum, "source grew beyond its bound")
            require(total == before.st_size and stamp(os.fstat(fd)) == stamp(before)
                    and stamp(os.stat(components[-1], dir_fd=parent,
                                      follow_symlinks=False)) == stamp(before),
                    "complete source read changed: " + name)
            self._check_parents(anchors)
            return b"".join(chunks), stat.S_IMODE(before.st_mode), stamp(before)
        finally:
            if fd is not None:
                os.close(fd)
            for item in reversed(opened):
                os.close(item)

    def write(self, name, raw, mode=0o600):
        require(type(raw) is bytes and mode in (0o600, 0o644, 0o755),
                "invalid private output")
        components = parts(name)
        parent, opened, anchors = self._parents(components[:-1], create=True)
        fd = None
        try:
            fd = os.open(components[-1], os.O_WRONLY | os.O_CREAT | os.O_EXCL
                         | os.O_NOFOLLOW | os.O_NONBLOCK, mode, dir_fd=parent)
            os.fchmod(fd, mode)
            view = memoryview(raw)
            while view:
                count = os.write(fd, view)
                require(count > 0, "short private source write")
                view = view[count:]
            os.fsync(fd)
            require(os.fstat(fd).st_nlink == 1, "private output gained an alias")
            self._check_parents(anchors)
        finally:
            if fd is not None:
                os.close(fd)
            for item in reversed(opened):
                os.close(item)
        actual, actual_mode, _ = self.read(name, max(MAX_FILE, len(raw)))
        require(actual == raw and actual_mode == mode, "private output full readback differs")
        return pin(raw)

    def names(self):
        found = []
        def visit(fd, prefix):
            before = os.fstat(fd)
            entries = sorted(os.listdir(fd))
            for name in entries:
                parts(name)
                old = os.stat(name, dir_fd=fd, follow_symlinks=False)
                relative = prefix + name
                if stat.S_ISDIR(old.st_mode):
                    child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                                    dir_fd=fd)
                    try:
                        require(directory_identity(os.fstat(child)) == directory_identity(old),
                                "private directory changed before traversal")
                        visit(child, relative + "/")
                        require(directory_identity(os.stat(name, dir_fd=fd,
                                                           follow_symlinks=False))
                                == directory_identity(old), "private directory replaced")
                    finally:
                        os.close(child)
                else:
                    require(stat.S_ISREG(old.st_mode), "private source contains special entry")
                    found.append(relative)
            require(sorted(os.listdir(fd)) == entries
                    and directory_identity(os.fstat(fd)) == directory_identity(before),
                    "private source namespace changed")
        visit(self.fd, "")
        self.check()
        return sorted(found)


def git(root, *arguments):
    command = ["git", "--no-replace-objects", "--no-optional-locks",
               "-C", str(root), *arguments]
    return subprocess.check_output(command, timeout=60)


def git_state(tree):
    tree.check()
    head = git(tree.root, "rev-parse", "HEAD").decode("ascii").strip()
    root = git(tree.root, "rev-parse", "HEAD^{tree}").decode("ascii").strip()
    require(all(len(value) == 40 and all(c in "0123456789abcdef" for c in value)
                for value in (head, root)), "noncanonical Git identity")
    raw = git(tree.root, "ls-tree", "-r", "-z", "--full-tree", "HEAD")
    entries = {}
    for record in raw.split(b"\0"):
        if not record:
            continue
        prefix, encoded = record.split(b"\t", 1)
        mode, kind, blob = prefix.decode("ascii").split()
        name = encoded.decode("utf-8", errors="strict")
        require(kind == "blob" and mode in ("100644", "100755")
                and ".git" not in parts(name) and name not in entries,
                "nonordinary or repeated Git source")
        entries[name] = {"git_blob": blob, "mode": mode}
    require(entries and not git(tree.root, "status", "--porcelain=v1",
                                "--untracked-files=all"), "source checkout is not clean")
    index, _, _ = tree.read(".git/index")
    commit = git(tree.root, "cat-file", "commit", head)
    tree.check()
    return {"head": head, "tree": root, "tree_list": pin(raw),
            "commit": pin(commit), "index": pin(index), "files": entries}


def inventory(tree, expected):
    rows = {}
    for name in sorted(expected):
        raw, mode, identity = tree.read(name)
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
        record = expected[name]
        require(blob == record["git_blob"]
                and mode == (0o755 if record["mode"] == "100755" else 0o644),
                "complete physical Git source differs: " + name)
        rows[name] = {**pin(raw), "git_blob": blob, "mode": record["mode"],
                      "identity": identity}
    return rows


def projection(tree):
    history, mode, _ = tree.read(HISTORY)
    require(mode == 0o644, "proof history mode")
    require_pin(history, HISTORY_PIN, HISTORY)
    raw, mode, _ = tree.read(PROOF)
    require(mode == 0o644, "proof caller mode")
    require_pin(raw, CURRENT_PIN, PROOF)
    namespace = {"__file__": str(tree.root / HISTORY),
                 "__name__": "_hia_core_reference_proof_history", "__package__": None}
    exec(compile(history, str(tree.root / HISTORY), "exec", dont_inherit=True), namespace)
    namespace["verify_executed_source"](history)
    prior, relation = namespace["predecessor"](raw)
    require_pin(prior, PRIOR_PIN, "reviewed proof caller")
    require(tree.read(HISTORY)[0] == history and tree.read(PROOF)[0] == raw,
            "proof relation source changed")
    return prior, relation


def physical_proof_ids(raw):
    require_pin(raw, CURRENT_PIN, PROOF)
    module = ast.parse(raw, filename=PROOF)
    classes = [node for node in module.body if isinstance(node, ast.ClassDef)
               and node.name == "ProofContractTests"]
    require(len(classes) == 1, "current proof class identity")
    names = sorted(node.name for node in classes[0].body
                   if isinstance(node, ast.FunctionDef) and node.name.startswith("test"))
    require(len(names) == len(set(names)) == 24, "complete current proof methods")
    for name in ("test_cached_checker_selection_cannot_be_substituted",
                 "test_cached_checker_requires_its_original_native_selection"):
        require(name in names, "current proof counterexample missing")
    return [CURRENT_SELECTOR + "." + name for name in names]


def check_core_body(raw):
    require_pin(raw, CORE_BODY_PIN, "original Core stdin")
    module = ast.parse(raw, filename="<stdin>")
    declared = [node for node in module.body if isinstance(node, ast.Assign)
                and any(isinstance(target, ast.Name) and target.id == "names"
                        for target in node.targets)]
    require(len(declared) == 1, "original Core selector assignment")
    names = ast.literal_eval(declared[0].value)
    require(type(names) is tuple and len(names) == 197
            and all(type(name) is str for name in names), "original Core selector domain")
    return names


def copy_reviewed(source, destination, before, reviewed):
    require_pin(reviewed, PRIOR_PIN, "reviewed proof caller")
    for name, record in before.items():
        raw, mode, identity = source.read(name)
        require(pin(raw) == {key: record[key] for key in ("bytes", "sha256")}
                and identity == record["identity"], "physical source changed during copy")
        destination.write(name, reviewed if name == PROOF else raw, mode)
    require(destination.names() == sorted(before), "private full source set differs")


def view_inventory(tree, physical, reviewed):
    require(tree.names() == sorted(physical), "private complete source namespace differs")
    rows = {}
    for name, before in physical.items():
        raw, mode, identity = tree.read(name)
        expected = pin(reviewed) if name == PROOF else {k: before[k] for k in ("bytes", "sha256")}
        require(pin(raw) == expected and mode == (0o755 if before["mode"] == "100755" else 0o644),
                "private complete source bytes or mode differ: " + name)
        rows[name] = {**pin(raw), "mode": before["mode"], "identity": identity}
    return rows


def suite_ids(suite):
    identities = []
    pending = [suite]
    while pending:
        item = pending.pop()
        if isinstance(item, unittest.TestSuite):
            pending.extend(reversed(list(item)))
        else:
            require(isinstance(item, unittest.TestCase), "non-TestCase in original plan")
            identity = item.id()
            require(type(identity) is str and identity, "noncanonical original test ID")
            identities.append(identity)
    require(identities, "original suite is empty")
    return identities


def audited_execute(invoke, allowed_codes, *, expected_ids=None):
    """Observe one original runner without changing any method or assertion."""
    original = unittest.TextTestRunner.run
    observations = []
    def observed(runner, suite):
        if sys._getframe(1).f_code not in allowed_codes:
            return original(runner, suite)
        require(not observations, "more than one selected original suite")
        row = {"planned_test_ids": suite_ids(suite), "actual_test_ids": []}
        observations.append(row)
        if expected_ids is not None:
            require(row["planned_test_ids"] == expected_ids, "selected complete method inventory differs")
        make = runner._makeResult
        had_make = "_makeResult" in runner.__dict__
        old_make = runner.__dict__.get("_makeResult")
        results = []
        def make_result():
            result = make()
            start = result.startTest
            had_start = "startTest" in result.__dict__
            old_start = result.__dict__.get("startTest")
            def started(test):
                row["actual_test_ids"].append(test.id())
                return start(test)
            result.startTest = started
            results.append((result, had_start, old_start))
            return result
        runner._makeResult = make_result
        try:
            result = original(runner, suite)
            row.update(tests_run=result.testsRun,
                       errors=len(result.errors), failures=len(result.failures),
                       skipped=len(result.skipped), expected_failures=len(result.expectedFailures),
                       unexpected_successes=len(result.unexpectedSuccesses),
                       original_was_successful=result.wasSuccessful())
            row["complete_anomaly_free"] = (
                row["planned_test_ids"] == row["actual_test_ids"]
                and result.testsRun == len(row["planned_test_ids"])
                and not any(row[key] for key in
                            ("errors", "failures", "skipped", "expected_failures", "unexpected_successes"))
                and result.wasSuccessful())
            return result
        finally:
            if had_make:
                runner._makeResult = old_make
            else:
                runner.__dict__.pop("_makeResult", None)
            for result, existed, previous in results:
                if existed:
                    result.startTest = previous
                else:
                    result.__dict__.pop("startTest", None)
    unittest.TextTestRunner.run = observed
    exit_code = None
    error = None
    try:
        invoke()
        exit_code = 0
    except SystemExit as exc:
        exit_code = exc.code if type(exc.code) is int else (0 if exc.code is None else 1)
    except BaseException as exc:
        error = {"type": type(exc).__name__, "message": str(exc), "traceback": traceback.format_exc()}
        exit_code = 1
    finally:
        unchanged = unittest.TextTestRunner.run is observed
        unittest.TextTestRunner.run = original
    passed = (unchanged and exit_code == 0 and error is None and len(observations) == 1
              and observations[0].get("complete_anomaly_free") is True)
    return {"passed": passed, "original_exit_code": exit_code,
            "runner_restored": True, "runner_not_replaced_by_suite": unchanged,
            "observations": observations, "error": error}


def execute_internal(args):
    root = Path(args.source).absolute()
    require(Path.cwd() == root, "original suite cwd differs")
    require(type(args.nonce) is str and len(args.nonce) == 32
            and all(c in "0123456789abcdef" for c in args.nonce), "suite nonce")
    with Tree(root) as source:
        gate_raw = source.read(GATE)[0]
        require_pin(gate_raw, GATE_PIN, GATE)
        if args.execute == "current":
            require_pin(source.read(PROOF)[0], CURRENT_PIN, PROOF)
        else:
            require_pin(source.read(PROOF)[0], PRIOR_PIN, "reviewed proof caller")
        sys.path.insert(0, str(root))
        namespace = {"__file__": str(root / GATE), "__name__": "_hia_core_reference_original_gate",
                     "__package__": None}
        exec(compile(gate_raw, str(root / GATE), "exec", dont_inherit=True), namespace)
        if args.execute == "core":
            require(args.body is not None, "original Core body missing")
            with Tree(Path(args.body).parent) as body_tree:
                body = body_tree.read(Path(args.body).name)[0]
            selectors = check_core_body(body)
            code = compile(body, "<stdin>", "exec", dont_inherit=True)
            original_argv = ["-"]
            sys.argv = original_argv[:]
            def invoke():
                exec(code, {"__name__": "__main__", "__file__": "<stdin>", "__package__": None})
            allowed = (code,)
            expected_ids = None
            code_pin = pin(body)
        else:
            selectors = ((CURRENT_SELECTOR,) if args.execute == "current" else
                         INSPECT_SELECTORS if args.execute == "inspect" else FOCUSED_SELECTORS)
            original_argv = [GATE, *selectors]
            sys.argv = original_argv[:]
            invoke = namespace["main"]
            allowed = (namespace["run_suite"].__code__,)
            expected_ids = physical_proof_ids(source.read(PROOF)[0]) if args.execute == "current" else None
            code_pin = pin(gate_raw)
        outcome = audited_execute(invoke, allowed, expected_ids=expected_ids)
        outcome.update(schema="hepta.core-reference-suite-observation.v1", scope=args.execute,
                       nonce=args.nonce, source=str(root), original_argv=original_argv,
                       original_selectors=list(selectors), original_code=code_pin,
                       current_product_execution_qualified=False,
                       whole_native_stack_qualified=False)
        receipt = Path(args.receipt).absolute()
        require(root not in receipt.parents, "suite receipt must be outside source")
        with Tree(receipt.parent) as output:
            output.write(receipt.name, canonical(outcome))
        print("CORE_REFERENCE_SUITE " + json.dumps({
            "scope": args.execute, "passed": outcome["passed"],
            "planned": len(outcome["observations"][0]["planned_test_ids"]) if outcome["observations"] else 0,
            "actual": len(outcome["observations"][0]["actual_test_ids"]) if outcome["observations"] else 0,
            "receipt": pin(canonical(outcome))}, sort_keys=True), flush=True)
        return 0 if outcome["passed"] else 1


def validate_original_command(scope, arguments):
    if scope == "proof-focused":
        require(arguments == [], "diagnostic subset has no original whole-gate command")
        return None
    expected = (["python", "-B", "-"] if scope == "core" else
                ["python", "-B", GATE, *INSPECT_SELECTORS])
    require(arguments == ["--", *expected], "exact original workflow command is required")
    return expected


def remaining(deadline):
    if deadline is None:
        return None
    value = deadline - time.monotonic()
    require(value > 0, "original enclosing work deadline elapsed")
    return value


def group_absent(pid):
    try:
        os.killpg(pid, 0)
    except ProcessLookupError:
        return True
    return False


def run_observed(output, source, label, kind, nonce, deadline, body_path=None):
    started = time.monotonic()
    argv = [sys.executable, "-B", str(source / SELF), "--source", str(source),
            "--execute", kind, "--nonce", nonce,
            "--receipt", str(output.root / (label + ".suite.json"))]
    if body_path is not None:
        argv += ["--body", str(body_path)]
    row = {"label": label, "argv": argv, "cwd": str(source), "scope": kind,
           "nonce": nonce, "returncode": None, "timed_out": False,
           "cleanup_seconds": 3, "stdout": None, "stderr": None}
    child = None
    opened = []
    error = None
    try:
        for suffix in ("stdout", "stderr"):
            fd = os.open(label + "." + suffix, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                         | os.O_NOFOLLOW, 0o600, dir_fd=output.fd)
            opened.append(os.fdopen(fd, "wb", buffering=0))
        remaining(deadline)
        child = subprocess.Popen(argv, cwd=source, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
                                 stdin=subprocess.DEVNULL, stdout=opened[0], stderr=opened[1],
                                 start_new_session=True)
        row["pid"] = child.pid
        try:
            child.wait(timeout=remaining(deadline))
        except subprocess.TimeoutExpired:
            row["timed_out"] = True
            raise
    except BaseException as exc:
        error = {"type": type(exc).__name__, "message": str(exc), "traceback": traceback.format_exc()}
    finally:
        if child is not None:
            cleanup_deadline = time.monotonic() + 3
            if child.poll() is None:
                try:
                    require(os.getpgid(child.pid) == child.pid, "owned process group differs")
                    os.killpg(child.pid, signal.SIGKILL)
                    row["cleanup_signal"] = "SIGKILL"
                except ProcessLookupError:
                    pass
                except BaseException as exc:
                    row["cleanup_error"] = {"type": type(exc).__name__, "message": str(exc)}
            try:
                child.wait(timeout=max(0, cleanup_deadline - time.monotonic()))
            except BaseException as exc:
                row["cleanup_error"] = {"type": type(exc).__name__, "message": str(exc)}
            row["returncode"] = child.poll()
            row["owned_child_reaped"] = row["returncode"] is not None
            row["owned_group_absent"] = group_absent(child.pid)
        for stream in opened:
            os.fsync(stream.fileno())
            stream.close()
    row["error"] = error
    row["elapsed_seconds"] = time.monotonic() - started
    for suffix in ("stdout", "stderr"):
        try:
            row[suffix] = pin(output.read(label + "." + suffix)[0])
        except FileNotFoundError:
            pass
    try:
        raw = output.read(label + ".suite.json")[0]
        result = json.loads(raw)
        require(result["schema"] == "hepta.core-reference-suite-observation.v1"
                and result["scope"] == kind and result["nonce"] == nonce
                and result["source"] == str(source), "suite receipt binding differs")
        row["suite_receipt"] = pin(raw)
        row["suite"] = result
    except FileNotFoundError:
        row["suite"] = None
    row["passed"] = (row["returncode"] == 0 and not row["timed_out"] and error is None
                     and row.get("cleanup_error") is None
                     and row.get("owned_child_reaped") is True and row.get("owned_group_absent") is True
                     and type(row["suite"]) is dict and row["suite"].get("passed") is True)
    output.write(label + ".command.json", canonical(row))
    remaining(deadline)
    return row


def _interrupt(signum, frame):
    raise KeyboardInterrupt("enclosing workflow cancelled: " + str(signum))


def main():
    require(sys.dont_write_bytecode and not sys.flags.optimize, "run with -B and without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path(__file__).absolute().parents[1])
    parser.add_argument("--output", type=Path)
    parser.add_argument("--scope", choices=("core", "inspect", "proof-focused"))
    parser.add_argument("--execute", choices=("current", "core", "inspect", "proof-focused"),
                        help=argparse.SUPPRESS)
    parser.add_argument("--receipt", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--nonce", help=argparse.SUPPRESS)
    parser.add_argument("--body", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("original_command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if args.execute:
        require(args.receipt is not None and args.scope is None and args.output is None
                and not args.original_command,
                "internal suite arguments")
        return execute_internal(args)
    require(args.scope is not None and args.output is not None
            and args.receipt is None and args.nonce is None and args.body is None,
            "explicit reference scope and private output required")
    original_command = validate_original_command(args.scope, args.original_command)
    source_path = args.source.absolute()
    output_path = args.output.absolute()
    require(source_path != output_path and source_path not in output_path.parents,
            "private reference output must be outside physical source")
    # Core has no step timeout in its original workflow. Inspect retains its
    # 30-minute step boundary; the focused subset is only a 900-second diagnostic.
    budget = 1800 if args.scope == "inspect" else 900 if args.scope == "proof-focused" else None
    started = time.monotonic()
    deadline = None if budget is None else started + budget
    old_handlers = {signum: signal.signal(signum, _interrupt)
                    for signum in (signal.SIGTERM, signal.SIGINT)}
    output_path.mkdir(mode=0o700)
    report = {"schema": "hepta.core-reference-source-view.v1", "status": "HOLD",
              "scope": args.scope, "scope_budget_seconds": budget, "commands": [],
              "original_workflow_command": original_command,
              "physical_source": str(source_path), "reviewed_source": str(output_path / "reviewed-source"),
              "reference_tests_are_current_product_qualification": False,
              "current_product_execution_qualified": False, "whole_native_stack_qualified": False,
              "terminal_exit_zero_required": True, "late_outcome_absent_required": True}
    try:
        with Tree(source_path) as source, Tree(output_path) as output:
            physical_state = git_state(source)
            before = inventory(source, physical_state["files"])
            report["physical_git"] = {key: value for key, value in physical_state.items() if key != "files"}
            report["physical_inventory_before"] = output.write("physical-before.json", canonical(before))
            report["complete_source_count"] = len(before)
            report["complete_source_bytes"] = sum(row["bytes"] for row in before.values())
            own = source.read(SELF)[0]
            with Tree(Path(__file__).absolute().parent) as executing:
                require(executing.read(Path(__file__).name)[0] == own, "executing adapter source differs")
            report["adapter"] = pin(own)
            require_pin(source.read(GATE)[0], GATE_PIN, GATE)
            reviewed, relation = projection(source)
            report["physical_to_reviewed_relation"] = relation
            report["complete_physical_current_proof_test_ids"] = physical_proof_ids(source.read(PROOF)[0])
            body_path = None
            if args.scope == "core":
                raw = sys.stdin.buffer.read(CORE_BODY_PIN[0] + 1)
                report["original_selectors"] = list(check_core_body(raw))
                report["original_body"] = output.write("original-core-stdin.py", raw)
                body_path = output_path / "original-core-stdin.py"
            else:
                report["original_selectors"] = list(
                    INSPECT_SELECTORS if args.scope == "inspect" else FOCUSED_SELECTORS)
            remaining(deadline)
            private_path = output_path / "reviewed-source"
            os.mkdir("reviewed-source", 0o700, dir_fd=output.fd)
            with Tree(private_path) as private:
                copy_reviewed(source, private, before, reviewed)
                view_before = view_inventory(private, before, reviewed)
                report["reviewed_inventory_before"] = output.write("reviewed-before.json", canonical(view_before))
                current = run_observed(output, source_path, "physical-current-proof", "current",
                                       secrets.token_hex(16), deadline)
                report["commands"].append(current)
                original = run_observed(output, private_path, "original-reference", args.scope,
                                        secrets.token_hex(16), deadline, body_path)
                report["commands"].append(original)
                view_after = view_inventory(private, before, reviewed)
                report["reviewed_inventory_after"] = output.write("reviewed-after.json", canonical(view_after))
                require(view_after == view_before, "reviewed source identity changed during original tests")
                report["reviewed_source_full_readback_identical"] = True
            after = inventory(source, physical_state["files"])
            report["physical_inventory_after"] = output.write("physical-after.json", canonical(after))
            require(after == before and git_state(source) == physical_state,
                    "physical complete source or Git state changed")
            report["physical_source_full_readback_identical"] = True
            report["only_projected_path"] = PROOF
            report["current_proof_controls_passed"] = current["passed"]
            report["reviewed_reference_controls_passed"] = original["passed"]
            remaining(deadline)
            if current["passed"] and original["passed"]:
                report["status"] = "CURRENT_PROOF_AND_REVIEWED_REFERENCE_CONTROLS_PASS"
    except BaseException as exc:
        report["error"] = {"type": type(exc).__name__, "message": str(exc),
                           "traceback": traceback.format_exc()}
    finally:
        for signum, handler in old_handlers.items():
            signal.signal(signum, handler)
    report["elapsed_seconds"] = time.monotonic() - started
    with Tree(output_path) as output:
        result_pin = output.write("report.json", canonical(report))
        try:
            remaining(deadline)
            print("CORE_REFERENCE_SOURCE " + json.dumps(
                {"report": str(output_path / "report.json"), "pin": result_pin,
                 "status": report["status"]}, sort_keys=True), flush=True)
            remaining(deadline)
        except BaseException as exc:
            output.write("late-outcome.json", canonical({
                "status": "HOLD", "original_report": result_pin,
                "error": {"type": type(exc).__name__, "message": str(exc)},
                "elapsed_seconds": time.monotonic() - started}))
            return 1
    return 0 if report["status"] == "CURRENT_PROOF_AND_REVIEWED_REFERENCE_CONTROLS_PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
