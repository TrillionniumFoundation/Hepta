"""Retain the package guard with its complete original builder source.

This is a test-input history view. It never changes a current producer, native
cold admission, an original assertion, or a product qualification decision.
"""
from contextlib import contextmanager
from hashlib import sha256, sha1
import ast
import importlib.util
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_native_package_source_history.py"
CONTROL = "tests/test_hia_native_package_custody.py"
PROFILE = "tests/fixtures/hia_native_package_source_map_cdc4f9.json"
PROFILE_PIN = {'bytes': 7739, 'sha256': '139c5a72890c5e01e4ab0ca795da25f344488ba8221984760472a7088caf78ea', 'git_blob': '7903fb868c1a7b96d55fdba46955f8a8cc3462a1'}
SOURCE = "tools/build_hia_source_build.py"
HELPER = "tools/hia_sqlite_build_inputs.py"
SCOPE = "EXPLICIT_ORIGINAL_PACKAGE_SOURCE_MAP_GUARD_ONLY"
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()
_MISSING = object()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, "package history requires complete immutable bytes")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest(),
            "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def load_profile(root=ROOT):
    raw = (Path(root) / PROFILE).read_bytes()
    require(pin(raw) == PROFILE_PIN, "complete package source history profile changed")
    value = json.loads(raw)
    require(value["schema"] == "hepta.hia.native-package-source-map-original.v1"
            and value["scope"] == SCOPE, "package history scope changed")
    return value


def rewrite(raw, profile, *, inverse=False):
    before, after = ("current_source", "original_source") if inverse else ("original_source", "current_source")
    source_offset, source_hex, target_offset, target_hex = (
        ("new_offset", "new_hex", "old_offset", "old_hex") if inverse
        else ("old_offset", "old_hex", "new_offset", "new_hex"))
    require(pin(raw) == profile[before], "complete package source builder input differs")
    cursor = 0
    output = bytearray()
    for hunk in profile["hunks"]:
        offset = hunk[source_offset]
        old, new = bytes.fromhex(hunk[source_hex]), bytes.fromhex(hunk[target_hex])
        require(type(offset) is int and cursor <= offset <= len(raw),
                "package source history hunk ordering differs")
        output.extend(raw[cursor:offset])
        require(len(output) == hunk[target_offset] and raw[offset:offset + len(old)] == old,
                "package source history complete hunk differs")
        output.extend(new)
        cursor = offset + len(old)
    output.extend(raw[cursor:])
    result = bytes(output)
    require(pin(result) == profile[after], "complete package source builder output differs")
    return result


def original_source(raw, profile):
    previous = rewrite(raw, profile, inverse=True)
    require(rewrite(previous, profile) == raw,
            "package source builder complete forward replay differs")
    return previous


def original_control_class(raw, profile):
    require(type(raw) is bytes, "package control source must be complete bytes")
    text = raw.decode("utf-8")
    classes = [node for node in ast.parse(text).body
               if isinstance(node, ast.ClassDef) and node.name == profile["original_control_class"]["name"]]
    require(len(classes) == 1, "original package control class inventory differs")
    node = classes[0]
    retained = b"".join(raw.splitlines(keepends=True)[node.lineno - 1:node.end_lineno])
    require(pin(retained) == profile["original_control_class"]["pin"],
            "complete original package control class changed")
    names = sorted("tests.test_hia_native_package_custody." + node.name + "." + method.name
                   for method in node.body
                   if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef))
                   and method.name.startswith("test_"))
    require(names == profile["original_control_ids"], "original package method inventory changed")
    return retained


def _witness(info):
    return (info.st_dev, info.st_ino, stat.S_IMODE(info.st_mode), info.st_uid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _read(path):
    path = Path(path)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and stat.S_IMODE(before.st_mode) == 0o644,
            "package history requires a canonical single-link source file")
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        opened = os.fstat(fd)
        require(_witness(opened) == _witness(before), "package history source changed while opening")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            raw = stream.read()
        after = os.fstat(fd)
        require(_witness(after) == _witness(before)
                and _witness(path.lstat()) == _witness(before) and len(raw) == before.st_size,
                "package history source changed while reading")
        return raw, _witness(before)
    finally:
        os.close(fd)


def _verify(captured):
    for path, expected in captured.items():
        require(_read(path) == expected, "package history physical source changed: " + str(path))


@contextmanager
def original_builder_view(root=ROOT, *, install=True):
    """Materialize the six retained input paths; only the builder is historical."""
    root = Path(root).resolve(strict=True)
    captured = {}

    def take(name):
        path = root / name
        if path not in captured:
            captured[path] = _read(path)
        return captured[path][0]

    profile_bytes = take(PROFILE)
    require(pin(profile_bytes) == PROFILE_PIN, "complete package source history profile changed")
    profile = json.loads(profile_bytes)
    require(profile["scope"] == SCOPE, "package history scope changed")
    require(take(SELF) == _EXECUTED_SOURCE
            and _read(_EXECUTED_PATH)[0] == _EXECUTED_SOURCE,
            "package history executing reader differs")
    captured[_EXECUTED_PATH] = _read(_EXECUTED_PATH)
    original_control_class(take(CONTROL), profile)
    current = take(SOURCE)
    require(pin(take(HELPER)) == profile["current_helper"], "current package input helper changed")
    previous = original_source(current, profile)
    sources = {name: take(name) for name in profile["original_source_names"]}
    require(sources[SOURCE] == current, "current package builder was not physically captured")
    sources[SOURCE] = previous
    # The current seventh input stays physical. It is tested separately, never
    # presented as an input that existed in the original six-source guard.
    require(profile["current_source_names"] == profile["original_source_names"] + [HELPER],
            "package builder input inventory relation changed")
    with tempfile.TemporaryDirectory(prefix="hia-original-package-source-map-") as directory:
        view = Path(directory)
        materialized = {}
        for name, raw in sources.items():
            path = view / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(raw)
            path.chmod(0o644)
            materialized[path] = _read(path)
        source_path = view / SOURCE
        spec = importlib.util.spec_from_file_location("tools.build_hia_source_build", source_path)
        module = importlib.util.module_from_spec(spec)
        # Compile the complete independently recovered old file, not a patched
        # function or a replacement result for its guard.
        exec(compile(previous, str(source_path), "exec"), module.__dict__)
        require(tuple(module.SOURCES) == tuple(profile["original_source_names"]),
                "executed original package builder inventory differs")
        require(Path(module.__file__).resolve() == source_path.resolve()
                and module._build_captured.__code__.co_filename == str(source_path),
                "executed original package builder source identity differs")
        import tools
        old_module = sys.modules.get("tools.build_hia_source_build", _MISSING)
        old_attribute = getattr(tools, "build_hia_source_build", _MISSING)
        record = {
            "schema": "hepta.hia.native-package-original-source-view.v1", "scope": SCOPE,
            "original_commit": profile["original_commit"],
            "transition_commit": profile["transition_commit"],
            "current_reviewed_commit": profile["current_reviewed_commit"],
            "retained_control_id": profile["retained_control_id"],
            "complete_original_control_class": profile["original_control_class"],
            "original_control_ids": profile["original_control_ids"],
            "complete_current_builder": pin(current), "complete_original_builder": pin(previous),
            "current_helper": profile["current_helper"],
            "complete_inverse_and_forward_replay_verified": True,
            "physical_current_sources": {str(path): pin(value[0]) for path, value in captured.items()},
            "materialized_guard_inputs": {name: pin(raw) for name, raw in sources.items()},
            "projected_source_paths": [SOURCE],
            "nonprojected_inputs_are_current_physical_bytes": True,
            "historical_native_input_bytes_claimed": False,
            "current_producer_files_rewritten": False, "original_assertions_rewritten": False,
            "current_product_execution_qualified": False, "whole_native_stack_qualified": False,
            "terminal_reread_identical": False, "current_module_restored": False,
        }
        record_before = json.dumps(record, sort_keys=True)
        _verify(captured)
        if install:
            sys.modules["tools.build_hia_source_build"] = module
            tools.build_hia_source_build = module
        try:
            yield module, record, view
        finally:
            aliases_ok = (not install or
                          (sys.modules.get("tools.build_hia_source_build") is module
                           and getattr(tools, "build_hia_source_build", None) is module))
            if install:
                if old_module is _MISSING:
                    sys.modules.pop("tools.build_hia_source_build", None)
                else:
                    sys.modules["tools.build_hia_source_build"] = old_module
                if old_attribute is _MISSING:
                    delattr(tools, "build_hia_source_build")
                else:
                    tools.build_hia_source_build = old_attribute
            require(aliases_ok, "package history module selection changed")
            require(json.dumps(record, sort_keys=True) == record_before,
                    "package history source review changed")
            _verify(captured)
            _verify(materialized)
            require(_read(_EXECUTED_PATH)[0] == _EXECUTED_SOURCE,
                    "package history executing reader changed at terminal")
            record["terminal_reread_identical"] = True
            record["current_module_restored"] = True


class OriginalSourceMapSuite(unittest.TestSuite):
    """Keep the original TestCase and ID visible to the unchanged gate runner."""
    def __init__(self, test, root):
        super().__init__([test])
        self.root = Path(root)
        self.review = None
        self.cli_review = None

    def run(self, result, debug=False):
        from tools.hia_native_package_cli_history import original_cli_guard_view
        with original_builder_view(self.root) as (_, review, _):
            with original_cli_guard_view(self.root) as (_, cli_review, _):
                super().run(result, debug=debug)
        self.review = review
        self.cli_review = cli_review
        return result


def _cases(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from _cases(item)
        else:
            require(isinstance(item, unittest.TestCase), "package history discovered a non-test")
            yield item


def retain_original_guard_suite(suite, root=ROOT):
    profile = load_profile(root)
    original_control_class((Path(root) / CONTROL).read_bytes(), profile)
    before = tuple(test.id() for test in _cases(suite))
    target = profile["retained_control_id"]
    require(before.count(target) == 1 and len(before) == len(set(before))
            and set(profile["original_control_ids"]) <= set(before),
            "complete original package source-map test inventory differs")

    def wrap(group):
        result = unittest.TestSuite()
        for item in group:
            if isinstance(item, unittest.TestSuite):
                result.addTest(wrap(item))
            elif item.id() == target:
                result.addTest(OriginalSourceMapSuite(item, root))
            else:
                result.addTest(item)
        return result

    selected = wrap(suite)
    require(tuple(test.id() for test in _cases(selected)) == before
            and selected.countTestCases() == suite.countTestCases(),
            "package history changed the declared test plan")
    return selected

