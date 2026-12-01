"""Bind the original SQLite metadata oracle to its complete retained scanner.

This is a QA adapter. The original thirteen test methods and their helper body
remain unchanged. The current HIA products and current public preflight
selector are never replaced. Only the Store reference function used while the
original metadata helper runs receives the captured 831110 preflight module.
"""
from __future__ import annotations

from contextlib import contextmanager
from functools import wraps
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import sys
import types
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/hia_sqlite_original_preflight_831110.py.txt"
ORIGINAL_TEST = ROOT / "tests/test_hia_sqlite_store.py"
PREFLIGHT_SHA = "a416fd10b755bbc0ae106e57076a940ee9c4732bd6a156ccf6bd50872d7b6f30"
TEST_SHA = "ba7ac52e9fa1619c163572beb7ee20174f551f49d74f876d7c233ebdaf16dda5"
CURRENT_PREFLIGHT_SHA = "44f40592d633707fa217089978e21dde6d3c535bda44982c432d1439a656db2a"
CURRENT_STORE_SHA = "b66af50d2b6a7459b849ac6263186c57cad1c0940822219366845b1391cfadfd"
_SELF_PATH = Path(__file__).resolve()
_SELF_BYTES = _SELF_PATH.read_bytes()
_SELECTOR = "HEPTA_HIA_JSON_PREFLIGHT_MANIFEST"
_HELPER = "assert_actual_artifact_metadata_chain"


def _capture(path, digest=None):
    path = Path(path)
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError("SQLite reference input is not a private regular source")
    raw = path.read_bytes()
    after = path.lstat()
    key = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mode,
                     s.st_mtime_ns, s.st_ctime_ns)
    if key(before) != key(after) or len(raw) != before.st_size:
        raise ValueError("SQLite reference source changed while captured")
    if digest is not None and sha256(raw).hexdigest() != digest:
        raise ValueError("SQLite reference source differs from its complete pin")
    return raw, key(after)


def _code_child(parent, name):
    found = [item for item in parent.co_consts
             if type(item) is types.CodeType and item.co_name == name]
    if len(found) != 1:
        raise ValueError("SQLite reference has no unique original code object")
    return found[0]


def retained_preflight(raw):
    if type(raw) is not bytes or len(raw) != 9696 or sha256(raw).hexdigest() != PREFLIGHT_SHA:
        raise ValueError("SQLite original preflight is not the complete 831110 source")
    namespace = {
        "__name__": "_hepta_sqlite_original_preflight_831110",
        "__file__": str(FIXTURE),
        "__package__": "",
    }
    exec(compile(raw, str(FIXTURE), "exec", dont_inherit=True), namespace)
    return namespace["preflight_hia_json"]


@contextmanager
def original_metadata_reference(test_module, *, evidence):
    """Run the original metadata comparison with its explicit original oracle.

    No selector is removed or rewritten. The old helper still writes exactly
    the same three empty selectors; the captured original scanner interprets
    those bytes using its original semantics. Current production admission
    remains independently observable before, during and after this scope.
    """
    if (type(test_module) is not types.ModuleType
            or test_module.__name__ != "tests.test_hia_sqlite_store"
            or sys.modules.get(test_module.__name__) is not test_module
            or Path(test_module.__file__).resolve() != ORIGINAL_TEST):
        raise ValueError("SQLite reference requires the selected original test module")
    from hepta import hia_agent_store as store
    from hepta import hia_json_preflight as preflight
    from hepta.hia_loaded_source import _code_shape

    paths = (
        (_SELF_PATH, sha256(_SELF_BYTES).hexdigest()),
        (FIXTURE, PREFLIGHT_SHA),
        (ORIGINAL_TEST, TEST_SHA),
        (ROOT / "hepta/hia_json_preflight.py", CURRENT_PREFLIGHT_SHA),
        (ROOT / "hepta/hia_agent_store.py", CURRENT_STORE_SHA),
    )
    captured = {path: _capture(path, digest) for path, digest in paths}
    if captured[_SELF_PATH][0] != _SELF_BYTES:
        raise ValueError("SQLite reference adapter changed after import")
    original = getattr(test_module.SqliteStoreNativeTests, _HELPER)
    expected = _code_child(_code_child(
        compile(captured[ORIGINAL_TEST][0], str(ORIGINAL_TEST), "exec",
                dont_inherit=True, optimize=sys.flags.optimize),
        "SqliteStoreNativeTests"), _HELPER)
    if (type(original) is not types.FunctionType
            or original.__globals__ is not test_module.__dict__
            or _code_shape(original.__code__) != _code_shape(expected)):
        raise ValueError("SQLite original metadata helper code was replaced")

    public = preflight.preflight_hia_json
    public_code = public.__code__
    if store.preflight_hia_json is not public:
        raise ValueError("SQLite reference Store already has a replaced scanner")
    old_reference = retained_preflight(captured[FIXTURE][0])
    evidence = Path(evidence)
    evidence.mkdir(mode=0o700)
    record = {
        "schema": "hepta.qa.sqlite-current-original-metadata-reference.v1",
        "original_head": "831110b8659a48bf9636997212ca67d5360530f9",
        "original_test_sha256": TEST_SHA,
        "original_preflight_sha256": PREFLIGHT_SHA,
        "current_preflight_sha256": CURRENT_PREFLIGHT_SHA,
        "current_store_sha256": CURRENT_STORE_SHA,
        "test_methods_changed": False,
        "test_helper_body_changed": False,
        "current_public_selector_changed": False,
        "selector_environment_rewritten": False,
        "method_calls": 0,
        "preflight_calls": [],
    }

    def invoke_reference(text, *, max_nodes, max_depth):
        if os.environ.get(_SELECTOR) != "":
            raise ValueError("SQLite original oracle requires its explicit empty selector")
        ordinal = len(record["preflight_calls"])
        wire = text.encode("utf-8")
        wire_name = "preflight-%04d.wire" % ordinal
        with (evidence / wire_name).open("xb") as stream:
            stream.write(wire)
        item = {"ordinal": ordinal, "wire": wire_name, "bytes": len(wire),
                "sha256": sha256(wire).hexdigest(),
                "max_nodes": max_nodes, "max_depth": max_depth,
                "selector_present": _SELECTOR in os.environ, "selector": ""}
        record["preflight_calls"].append(item)
        try:
            result = old_reference(text, max_nodes=max_nodes, max_depth=max_depth)
        except BaseException as error:
            item["outcome"] = {"exception_type": type(error).__name__,
                               "message": str(error)}
            raise
        else:
            if result is not None:
                raise ValueError("SQLite original scanner produced an unexpected value")
            item["outcome"] = {"returned": None}
            return result

    @wraps(original)
    def observed_method(self, *args, **kwargs):
        record["method_calls"] += 1
        with patch.object(store, "preflight_hia_json", invoke_reference):
            return original(self, *args, **kwargs)

    try:
        with patch.object(test_module.SqliteStoreNativeTests, _HELPER, observed_method):
            yield record
    finally:
        checks = []
        try:
            if (store.preflight_hia_json is not public
                    or preflight.preflight_hia_json is not public
                    or public.__code__ is not public_code
                    or getattr(test_module.SqliteStoreNativeTests, _HELPER) is not original):
                raise ValueError("SQLite current/original dispatch was not restored")
            for path, digest in paths:
                current = _capture(path, digest)
                if current != captured[path]:
                    raise ValueError("SQLite reference source changed before completion")
                checks.append(str(path.relative_to(ROOT)))
            record["source_unchanged"] = True
            record["dispatch_restored"] = True
        finally:
            record["terminal_checked_sources"] = checks
            with (evidence / "reference.json").open("x") as stream:
                json.dump(record, stream, sort_keys=True, indent=2)
                stream.write("\n")
