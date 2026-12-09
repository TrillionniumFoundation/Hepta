"""Explicit complete source views for the five installed-resource source tests.

This module prepares test data. It neither changes the installed Worker resource
authority nor grants native, cold, installation or package qualification. The
original full test is executed in fresh processes in both declared source domains.
"""
from __future__ import annotations

import ast
from hashlib import sha1, sha256
import json
import os
from pathlib import Path, PurePosixPath
import stat
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SELF = "tests/hia_installed_resource_source_domains.py"
FIXTURE = "tests/fixtures/hia_installed_resource_source_domains_v1.json"
ORIGINAL_TEST = "tests/test_hia_agent_installed_resources.py"
SOURCE_CLASS = "tests.test_hia_agent_installed_resources.AgentInstalledResourceSourceTests"
RUNNER = "tools/run_hia_unittest_gate.py"
OPTIONAL_COMPILER = "examples/hia_bootstrap/selfhost_aarch64.hepta"
METHODS = (
    "test_actual_build_hook_uses_distinct_discovery_and_native_resource_paths",
    "test_complete_source_binding_map_matches_each_actual_runtime_bridge",
    "test_every_actual_worker_asset_is_in_source_release_and_shared_identity",
    "test_sdist_manifest_explicitly_preserves_every_agent_resource",
    "test_source_builder_roles_remain_closed_and_compiler_data_remains_packaged",
)
NEW_TEST_SUPPORT = (
    "docs/HIA_INSTALLED_RESOURCE_SOURCE_DOMAINS.md",
    FIXTURE,
    SELF,
    "tests/test_hia_installed_resource_source_domains.py",
)
SOURCE_INPUTS = ("MANIFEST.in", "hepta/hia_agent_contract.py",
                 "tools/hia_selfhost_contract.py")
ORIGINAL_TEST_PIN = {
    "bytes": 116672,
    "sha256": "a8f38110dfc83468311d6ea0328e5fcc72fe3ac744678771185d271ad9f2dd4c",
}
SETUP_PIN = {
    "bytes": 8127,
    "sha256": "02b0d85ab00ca090a20ba9891b884ffd3b03c1a966b290c6cc8269096ae1b030",
}


def required(ok, message):
    if not ok:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def blob(raw):
    return sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def pairs(items):
    value = {}
    for key, item in items:
        required(type(key) is str and key not in value,
                 "installed resource duplicate or nonstring source key")
        value[key] = item
    return value


def source_name(name):
    required(type(name) is str and bool(name), "installed resource source name absent")
    path = PurePosixPath(name)
    required(not path.is_absolute() and path.as_posix() == name
             and all(part not in ("", ".", "..") for part in name.split("/")),
             "installed resource source name is not normalized")
    return name


def _identity(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_nlink,
            st.st_size, st.st_mtime_ns, st.st_ctime_ns)


def _directory_identity(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid)


def _open_leaf(path):
    path = Path(path).absolute()
    required(".." not in path.parts, "installed resource physical path is not normalized")
    fd = os.open(path.anchor, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    directories = []
    try:
        directories.append((path.anchor, _directory_identity(os.fstat(fd))))
        for part in path.parts[1:-1]:
            next_fd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                              dir_fd=fd)
            os.close(fd)
            fd = next_fd
            directories.append((part, _directory_identity(os.fstat(fd))))
        leaf = os.open(path.name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW,
                       dir_fd=fd)
        return leaf, tuple(directories)
    finally:
        os.close(fd)


def physical_record(path):
    """Read full live bytes and re-open their complete no-symlink path."""
    leaf = None
    try:
        leaf, directories = _open_leaf(path)
        before = os.fstat(leaf)
        mode = stat.S_IMODE(before.st_mode)
        required(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                 and mode in (0o644, 0o755),
                 "installed resource requires a canonical single-link source file")
        with os.fdopen(leaf, "rb") as stream:
            leaf = None
            raw = stream.read(before.st_size + 1)
            after = os.fstat(stream.fileno())
        required(len(raw) == before.st_size and _identity(after) == _identity(before),
                 "installed resource source changed during read")
        leaf, current_directories = _open_leaf(path)
        current = os.fstat(leaf)
        required(_identity(current) == _identity(before)
                 and current_directories == directories,
                 "installed resource source path changed during read")
        return raw, mode, (_identity(before), directories)
    except OSError as error:
        raise ValueError("installed resource physical source unavailable") from error
    finally:
        if leaf is not None:
            os.close(leaf)


def physical(path):
    return physical_record(path)[:2]


_OWN_RECORD = physical_record(ROOT / SELF)
_OWN = _OWN_RECORD[:2]


def constants(raw, names):
    """Evaluate only complete literal declaration graphs; never execute an author."""
    definitions = {}
    for node in ast.parse(raw).body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    definitions.setdefault(target.id, []).append(node.value)
    cache, pending = {}, set()

    def get(name):
        if name in cache:
            return cache[name]
        nodes = definitions.get(name, [])
        required(len(nodes) == 1 and name not in pending,
                 "installed resource declaration is not unique and acyclic: " + name)
        pending.add(name)
        try:
            cache[name] = evaluate(nodes[0])
        finally:
            pending.remove(name)
        return cache[name]

    def evaluate(node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            return get(node.id)
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            values = []
            for item in node.elts:
                if isinstance(item, ast.Starred):
                    values.extend(evaluate(item.value))
                else:
                    values.append(evaluate(item))
            return tuple(values) if isinstance(node, ast.Tuple) else (
                values if isinstance(node, ast.List) else set(values))
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            return evaluate(node.left) + evaluate(node.right)
        if isinstance(node, ast.Dict):
            return {evaluate(k): evaluate(v) for k, v in zip(node.keys, node.values)}
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id in ("tuple", "dict", "list", "set")):
            required(len(node.args) == 1 and not node.keywords,
                     "installed resource declaration call differs")
            return {"tuple": tuple, "dict": dict, "list": list, "set": set}[
                node.func.id](evaluate(node.args[0]))
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name) and node.func.value.id == "dict"
                and node.func.attr == "fromkeys"):
            required(len(node.args) == 1 and not node.keywords,
                     "installed resource declaration deduplication differs")
            return dict.fromkeys(evaluate(node.args[0]))
        raise ValueError("installed resource declaration contains an executable expression")
    return {name: get(name) for name in names}


def splice(raw, edits, *, reverse=False):
    source_offset = "new_offset" if reverse else "old_offset"
    target_offset = "old_offset" if reverse else "new_offset"
    source_hex = "new_hex" if reverse else "old_hex"
    target_hex = "old_hex" if reverse else "new_hex"
    result, cursor = bytearray(), 0
    for edit in edits:
        at = edit[source_offset]
        old, new = bytes.fromhex(edit[source_hex]), bytes.fromhex(edit[target_hex])
        required(type(at) is int and cursor <= at <= len(raw)
                 and raw[at:at + len(old)] == old,
                 "installed resource complete source splice differs")
        result.extend(raw[cursor:at])
        required(len(result) == edit[target_offset],
                 "installed resource complete source target offset differs")
        result.extend(new)
        cursor = at + len(old)
    result.extend(raw[cursor:])
    return bytes(result)


def inverse(raw, row):
    required(pin(raw) == row["current"] and blob(raw) == row["current_git_blob"],
             "installed resource complete current source differs")
    old = splice(raw, row["splices"], reverse=True)
    required(pin(old) == row["original"] and blob(old) == row["original_git_blob"]
             and splice(old, row["splices"]) == raw,
             "installed resource complete original source inverse differs")
    return old


def original_methods(raw):
    tree = ast.parse(raw)
    classes = [node for node in tree.body if isinstance(node, ast.ClassDef)
               and node.name == "AgentInstalledResourceSourceTests"]
    required(len(classes) == 1, "installed resource original source class differs")
    methods = [node.name for node in classes[0].body if isinstance(node, ast.FunctionDef)]
    required(tuple(sorted(methods)) == METHODS,
             "installed resource original five methods differ")
    return METHODS


def expected_support(relation, sources):
    """Authorize the fixed additional set without reading MANIFEST.in."""
    rows = relation["additional_support"]
    required(type(rows) is dict and len(rows) == 1502,
             "installed resource complete additional support count differs")
    source_files = constants(sources["tools/hia_selfhost_contract.py"][0],
                             ("SOURCE_FILES",))["SOURCE_FILES"]
    required(type(source_files) is tuple and all(type(name) is str for name in source_files),
             "installed resource complete current source group differs")
    authority = relation["support_authorities"]
    for name, row in authority["source_programs"].items():
        raw, mode = sources[source_name(name)]
        required(pin(raw) == row["pin"] and mode == row["mode"]
                 and blob(raw) == row["git_blob"],
                 "installed resource independent authority program differs: " + name)
    allowed_a64 = set(authority["aarch64_selected"])
    actual_a64 = {name for name in sources
                  if (name.split("/")[0] in ("docs", "examples", "hepta", "tests", "tools")
                      or name.startswith(".github/workflows/"))
                  and "aarch64" in PurePosixPath(name).name.lower()
                  and PurePosixPath(name).suffix in (".py", ".hepta", ".S", ".c", ".md", ".yml")}
    required(allowed_a64 <= actual_a64,
             "installed resource original A64 source group is incomplete")
    allowed_python = set(authority["python_package_selected"])
    actual_python = {name for name in sources
                     if name.startswith("hepta/") and name.endswith(".py")}
    required(allowed_python <= actual_python,
             "installed resource complete Python package authority differs")
    darwin = authority["darwin"]
    required(darwin["original_commit"] == "22c42499f24036a6c1bbb6fa909b57863651f2f8"
             and len(darwin["current_commit"]) == 40,
             "installed resource original Darwin source authority differs")
    for name, row in rows.items():
        source_name(name)
        raw, mode = sources[name]
        required(pin(raw) == row["pin"] and blob(raw) == row["git_blob"]
                 and mode == row["mode"],
                 "installed resource additional support complete source differs: " + name)
        group = row["group"]
        if group == "current-source-files":
            required(name in source_files,
                     "installed resource support absent from independent source group")
        elif group == "darwin-original-tree":
            item = darwin["members"][name]
            required(item["current_blob"] == blob(raw)
                     and int(item["current_mode"][-3:], 8) == mode,
                     "installed resource support differs from original Darwin Git object")
        elif group == "aarch64-original-source-distribution":
            required(name in allowed_a64,
                     "installed resource support absent from original A64 source group")
        elif group == "python-package":
            required(name in allowed_python,
                     "installed resource support absent from complete Python package")
        elif group == "current-ci-declaration":
            declared = authority["ci_declarations"][name]
            required(name == ".github/workflows/hia-formal.yml"
                     and declared["commit"] == "4cc0a706c1d9663d5bff4163c91cce227fb58920"
                     and declared["git_blob"] == blob(raw) and declared["mode"] == mode
                     and b"tests.test_hia_proof_source_inventory" in raw
                     and b"timeout-minutes: 15" in raw,
                     "installed resource original current CI declaration differs")
        elif group == "source-authority-program":
            required(name in ("docs/HIA_SCALAR_CONTROLLER_CONTROLS.md",
                              "tests/test_hia_ndu_compiler_successor.py")
                     and name in authority["source_programs"],
                     "installed resource source authority program is not declared")
            declared = authority["source_programs"][name]
            required(declared["pin"] == pin(raw) and declared["mode"] == mode
                     and declared["git_blob"] == blob(raw),
                     "installed resource complete source authority program differs")
        elif group == "current-consumer":
            consumers = row["consumers"]
            required(bool(consumers), "installed resource independent consumer absent")
            for consumer in consumers:
                owner = source_name(consumer["path"])
                required(owner != name and owner in authority["source_programs"],
                         "installed resource consumer is not independent")
                required(consumer["needle"].encode() in sources[owner][0],
                         "installed resource complete consumer no longer uses this input")
        else:
            raise ValueError("installed resource unsupported source group")
    extra = tuple(sorted(rows)) + NEW_TEST_SUPPORT
    required(len(extra) == len(set(extra)) and not (set(rows) & set(NEW_TEST_SUPPORT)),
             "installed resource additional test support overlaps")
    return extra


def current_program(original, extra):
    required(pin(original) == ORIGINAL_TEST_PIN,
             "installed resource original full test bytes differ")
    original_methods(original)
    edits = (
        (b"        self.assertEqual(COMPILER_BUILD_FILES,('examples/hia_bootstrap/core_json_cli_packer.hepta',))\n",
         b"        self.assertEqual(COMPILER_BUILD_FILES,('examples/hia_bootstrap/core_json_cli_packer.hepta',\n"
         b"                                              'examples/hia_bootstrap/selfhost_aarch64.hepta'))\n"),
        (b"SDIST_SUPPORT_FILES=tuple(dict.fromkeys(SDIST_SUPPORT_FILES))\n",
         b"SDIST_SUPPORT_FILES=tuple(dict.fromkeys(SDIST_SUPPORT_FILES))\n"
         + b"# Explicit current development/test support; separate from native Worker authority.\n"
         + ("SDIST_SUPPORT_FILES += " + repr(tuple(extra)) + "\n").encode()),
        (b"        for paths in ((*SOURCE_FILES,CONTRACT_PATH),BOOTSTRAP_FILES):\n"
         b"            self.assertLessEqual(set(RESOURCES),set(paths))\n",
         b"        optional_compiler='examples/hia_bootstrap/selfhost_aarch64.hepta'\n"
         b"        self.assertIn(optional_compiler,COMPILER_BUILD_FILES)\n"
         b"        self.assertIn(optional_compiler,RESOURCES)\n"
         b"        for paths in ((*SOURCE_FILES,CONTRACT_PATH),BOOTSTRAP_FILES):\n"
         b"            self.assertNotIn(optional_compiler,paths)\n"
         b"            self.assertLessEqual(set(RESOURCES)-{optional_compiler},set(paths))\n"),
    )
    current = original
    for old, new in edits:
        required(current.count(old) == 1 and current.count(new) == 0,
                 "installed resource finite current test edit differs")
        current = current.replace(old, new, 1)
    replay = current
    for old, new in reversed(edits):
        required(replay.count(new) == 1,
                 "installed resource finite original test edit differs")
        replay = replay.replace(new, old, 1)
    required(replay == original, "installed resource whole original test inverse differs")
    original_methods(current)
    return current


def _manifest_names(raw):
    names = []
    for line in raw.decode().splitlines():
        if line.startswith("include "):
            names.append(source_name(line.removeprefix("include ")))
        else:
            required(not line or line.startswith("#"),
                     "installed resource manifest contains an unreviewed directive")
    required(len(names) == len(set(names)),
             "installed resource manifest declaration duplicated")
    return tuple(names)


def verify_snapshot(root, captured, identities=None):
    for name, value in captured.items():
        actual = physical_record(Path(root) / source_name(name))
        required(actual[:2] == value,
                 "installed resource complete physical source changed: " + name)
        if identities is not None:
            required(actual[2] == identities[name],
                     "installed resource physical source identity changed: " + name)


class Prepared:
    def __init__(self, kind, *, fixture_pin, helper_pin):
        required(kind in ("original", "current"),
                 "installed resource source domain selection differs")
        required(physical_record(ROOT / SELF) == _OWN_RECORD and pin(_OWN[0]) == helper_pin,
                 "installed resource executing helper differs")
        relation_raw, relation_mode = physical(ROOT / FIXTURE)
        required(pin(relation_raw) == fixture_pin and relation_mode == 0o644,
                 "installed resource complete source authority differs")
        relation = json.loads(relation_raw, object_pairs_hook=pairs)
        required(relation["schema"] == "hepta.hia.installed-resource-source-domains.v1"
                 and relation["original_commit"] == "bdf1e4e357fc051f9514582e2d67420f3a8ef19d",
                 "installed resource original source identity differs")
        required(tuple(sorted(relation["source_inputs"])) == tuple(sorted(SOURCE_INPUTS)),
                 "installed resource whole original input domain differs")
        raw_inputs = {name: physical(ROOT / name) for name in SOURCE_INPUTS}
        old_inputs = {name: inverse(raw_inputs[name][0], relation["source_inputs"][name])
                      for name in SOURCE_INPUTS}
        declaration = constants(raw_inputs["tools/hia_selfhost_contract.py"][0],
                                ("SOURCE_FILES", "CONTRACT_PATH"))
        names = (set(declaration["SOURCE_FILES"])
                 | set(_manifest_names(raw_inputs["MANIFEST.in"][0]))
                 | set(_manifest_names(old_inputs["MANIFEST.in"]))
                 | {declaration["CONTRACT_PATH"], SELF, FIXTURE, ORIGINAL_TEST,
                    RUNNER, "setup.py", "tools/hia_release.py",
                    "tests/hia_native_resource_bindings.py", "tests/__init__.py",
                    *NEW_TEST_SUPPORT}
                 | set(relation["support_authorities"]["source_programs"])
                 | set(relation["support_authorities"]["aarch64_selected"])
                 | set(relation["support_authorities"]["python_package_selected"]))
        names.update(path.relative_to(ROOT).as_posix()
                     for path in (ROOT / "hepta").rglob("*.py"))
        self.names = tuple(sorted(source_name(name) for name in names))
        records = {name: physical_record(ROOT / name) for name in self.names}
        self.actual = {name: value[:2] for name, value in records.items()}
        self.actual_identities = {name: value[2] for name, value in records.items()}
        required(self.actual[FIXTURE] == (relation_raw, relation_mode)
                 and all(self.actual[name] == value for name, value in raw_inputs.items()),
                 "installed resource admission inputs changed")
        required(pin(self.actual[ORIGINAL_TEST][0]) == ORIGINAL_TEST_PIN
                 and pin(self.actual["setup.py"][0]) == SETUP_PIN,
                 "installed resource original test or actual setup producer differs")
        extra = expected_support(relation, self.actual)
        current = current_program(self.actual[ORIGINAL_TEST][0], extra)
        required(inverse(current, relation["current_test"]) == self.actual[ORIGINAL_TEST][0]
                 and len(relation["current_test"]["splices"]) == 3,
                 "installed resource complete current test relation differs")
        self.data = dict(self.actual)
        if kind == "original":
            for name, raw in old_inputs.items():
                self.data[name] = (raw, self.actual[name][1])
        else:
            self.data[ORIGINAL_TEST] = (current, self.actual[ORIGINAL_TEST][1])
        self.kind, self.relation = kind, relation
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-resource-" + kind + "-")
        self.root = Path(self.temporary.name)
        try:
            for name, (raw, mode) in self.data.items():
                path = self.root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("xb") as stream:
                    stream.write(raw)
                path.chmod(mode)
            self.view_identities = {
                name: physical_record(self.root / name)[2] for name in self.names}
            self.verify()
        except BaseException:
            self.temporary.cleanup()
            raise

    def verify(self):
        required(physical_record(ROOT / SELF) == _OWN_RECORD,
                 "installed resource executing helper changed")
        current_python = {path.relative_to(ROOT).as_posix()
                          for path in (ROOT / "hepta").rglob("*.py")}
        captured_python = {name for name in self.actual
                           if name.startswith("hepta/") and name.endswith(".py")}
        required(current_python == captured_python,
                 "installed resource complete Python package source set changed")
        verify_snapshot(ROOT, self.actual, self.actual_identities)
        verify_snapshot(self.root, self.data, self.view_identities)

    def run(self, method):
        required(method in METHODS, "installed resource source method absent")
        self.verify()
        argv = [sys.executable, "-I", "-B", str(self.root / RUNNER),
                SOURCE_CLASS + "." + method]
        # The child remains in the original caller gate's process group.
        # Its outer original budget and retirement owner remain authoritative.
        result = subprocess.run(argv, cwd=self.root, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE)
        self.verify()
        return result

    def close(self):
        try:
            self.verify()
        finally:
            self.temporary.cleanup()
