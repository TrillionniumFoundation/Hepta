"""Strict script-fixture scope for the original NDU transport tests.

These executables test actual pipes, seals, deadlines and process retirement.
They are not NDU implementations. Only the two pinned test classes substitute
their own admission; the production native reader and response roles stay
unchanged. Fixture responses use the current, explicit native wire identity so
the original transport still reaches the actual HIA response-binding role.
"""
from __future__ import annotations

import ast
from contextlib import ExitStack
from copy import deepcopy
from functools import wraps
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from hepta import hia_ndu_evaluator_native as native
from hepta import hia_ndu_optimizer as optimizer

SELF = Path(__file__).resolve()
SELF_BYTES = SELF.read_bytes()
SCHEMA = "hepta.test.ndu-current-transport-fixture.v1"
PROVENANCE = "UNQUALIFIED_TEST_PROCESS_FIXTURE"
HOOK = (b"\nfrom tests.hia_ndu_current_transport_fixture import install as _install_current_transport_fixture\n"
        b"_install_current_transport_fixture(globals())\n\n")
KNOWN = {
    "test_hia_ndu_optimizer_transport.py":
        (12722, "a5293a3fc798be127ee429c7e63c8386b45c331dbd4ccce43ac24bc3c68d3397",
         "NDUOptimizerTransportTests", "one-shot"),
    "test_hia_ndu_persistent_ranker.py":
        (24624, "826bad4e9c5a45f8d5b1e56958708430c25356f96a873a29b15e9ea89e7d3ee1",
         "PersistentRankerTests", "persistent"),
}


def _unchanged():
    if SELF.read_bytes() != SELF_BYTES:
        raise ValueError("executed NDU script fixture helper changed")


def fixture_receipt(raw):
    if type(raw) is not bytes:
        raise TypeError("fixture image must be exact bytes")
    return {"schema": SCHEMA, "binary_sha256": sha256(raw).hexdigest(),
            "provenance": PROVENANCE}


def admit_fixture(bridge, *, expected_image=None, expected_paths=None, guard=_unchanged):
    """Admit only this test schema, with complete bytes and named-file re-read."""
    guard()
    if type(bridge) is not dict or set(bridge) != {"binary", "build_receipt"}:
        optimizer._reject("invalid test fixture paths")
    if any(type(bridge[name]) is not str for name in bridge):
        optimizer._reject("invalid test fixture path type")
    paths = {name: Path(value).absolute() for name, value in bridge.items()}
    if expected_paths is not None and paths != expected_paths:
        optimizer._reject("test fixture paths differ from the owning test")
    receipt_raw = optimizer._read_file(paths["build_receipt"], 4096)
    receipt = optimizer._json(receipt_raw)
    raw = optimizer._read_file(paths["binary"], 8 << 20)
    if (receipt != fixture_receipt(raw)
            or receipt_raw != optimizer._bytes(fixture_receipt(raw))
            or expected_image is not None and raw != expected_image):
        optimizer._reject("test fixture executable differs from its recorded build")
    if (optimizer._read_file(paths["build_receipt"], 4096) != receipt_raw
            or optimizer._read_file(paths["binary"], 8 << 20) != raw):
        optimizer._reject("test fixture changed during identity admission")
    guard()
    return optimizer._VerifiedBridgeImage(paths["binary"], raw), {
        "upstream_commit": native.UPSTREAM,
        "binary_sha256": sha256(raw).hexdigest(),
        "build_receipt_sha256": sha256(receipt_raw).hexdigest(),
        "build_inputs_sha256": sha256(optimizer._bytes({"fixture": True})).hexdigest(),
        "source_attestation": PROVENANCE,
        "implementation": PROVENANCE,
    }


def _splice(raw, changes):
    lines = raw.splitlines(keepends=True)
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line))
    pieces = []
    for node, replacement in changes:
        start = offsets[node.lineno - 1] + node.col_offset
        end = offsets[node.end_lineno - 1] + node.end_col_offset
        pieces.append((start, end, replacement))
    last = len(raw)
    for start, end, replacement in sorted(pieces, reverse=True):
        if not 0 <= start < end <= last:
            raise ValueError("overlapping test fixture protocol locations")
        raw = raw[:start] + replacement + raw[end:]
        last = start
    ast.parse(raw)
    return raw


def current_script(raw, kind):
    """Change only explicit identity fields in the original fixture producer."""
    _unchanged()
    tree = ast.parse(raw)
    if kind == "one-shot":
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
                 and ast.unparse(n.func) == "sys.stdout.buffer.write"]
        if (len(calls) != 1 or len(calls[0].args) != 1
                or not isinstance(calls[0].args[0], ast.Constant)
                or type(calls[0].args[0].value) is not bytes):
            raise ValueError("unknown original one-shot fixture response")
        node = calls[0].args[0]
        response = optimizer._json(node.value)
        if type(response) is not dict:
            raise ValueError("unknown original fixture response object")
        if response.get("schema") == "hepta.hia.ndu-response.v1":
            response["schema"] = native.RESPONSE_SCHEMA
        if response.get("entry_point") == native.REFERENCE_ENTRY_POINT:
            response["entry_point"] = native.ENTRY_POINT
        response.setdefault("reference_entry_point", native.REFERENCE_ENTRY_POINT)
        result = _splice(raw, [(node, repr(optimizer._bytes(response)).encode())])
    elif kind == "persistent":
        changes = []
        for name, old_schema, new_schema in (
                ("hello", "hepta.hia.ndu-stream-hello.v1", "hepta.hia.ndu-native-stream-hello.v1"),
                ("response", "hepta.hia.ndu-response.v1", native.RESPONSE_SCHEMA)):
            nodes = [n.value for n in ast.walk(tree) if isinstance(n, ast.Assign)
                     and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
                     and n.targets[0].id == name and isinstance(n.value, ast.Dict)]
            if len(nodes) != 1:
                raise ValueError("unknown original persistent fixture response")
            node = nodes[0]
            replacement = deepcopy(node)
            fields = {key.value: value for key, value in zip(replacement.keys, replacement.values)
                      if isinstance(key, ast.Constant) and type(key.value) is str}
            if (len(fields) != len(replacement.keys)
                    or not isinstance(fields.get("schema"), ast.Constant)
                    or fields["schema"].value != old_schema
                    or not isinstance(fields.get("entry_point"), ast.Constant)
                    or fields["entry_point"].value != native.REFERENCE_ENTRY_POINT
                    or "reference_entry_point" in fields):
                raise ValueError("original persistent fixture identity differs")
            fields["schema"].value = new_schema
            fields["entry_point"].value = native.ENTRY_POINT
            replacement.keys.append(ast.Constant("reference_entry_point"))
            replacement.values.append(ast.Constant(native.REFERENCE_ENTRY_POINT))
            changes.append((node, ast.unparse(replacement).encode()))
        result = _splice(raw, changes)
    else:
        raise ValueError("unknown NDU script fixture kind")
    _unchanged()
    return result


def install(namespace):
    """Wrap fixture setup only; all original test methods and budgets remain."""
    _unchanged()
    path = Path(namespace["__file__"]).resolve(strict=True)
    if path.parent != SELF.parent or path.name not in KNOWN:
        raise ValueError("unreviewed NDU script fixture source root")
    raw = path.read_bytes()
    if raw.count(HOOK) != 1 or namespace.get("_hia_ndu_current_fixture_installed"):
        raise ValueError("NDU script fixture registration differs")
    size, digest, name, kind = KNOWN[path.name]
    original = raw.replace(HOOK, b"", 1)
    if len(original) != size or sha256(original).hexdigest() != digest:
        raise ValueError("original NDU script fixture source changed")
    cls = namespace[name]
    original_setup, original_write = cls.setUp, cls.write_fixture
    from hepta import hia_ndu_prepared_ranker as prepared
    paths = [SELF, path, Path(optimizer.__file__), Path(native.__file__), Path(prepared.__file__)]
    captured = {p: p.read_bytes() for p in paths}

    def guard():
        _unchanged()
        if any(p.read_bytes() != value for p, value in captured.items()):
            raise ValueError("NDU script fixture or production source changed")

    if kind == "one-shot":
        image_bytes = cls.image_bytes

        @wraps(image_bytes)
        def image(self, *args, **kwargs):
            guard()
            return current_script(image_bytes(self, *args, **kwargs), kind)

        cls.image_bytes = image
        old = "from hepta.hia_ndu_optimizer import OptimizationRejected, _bridge_identity"
        replacement = ("from hepta.hia_ndu_optimizer import OptimizationRejected\n"
                       "from tests.hia_ndu_current_transport_fixture import admit_fixture as _bridge_identity")
        if namespace["_READER"].count(old) != 1:
            raise ValueError("original FIFO fixture reader differs")
        namespace["_READER"] = namespace["_READER"].replace(old, replacement, 1)

    @wraps(original_write)
    def write(self, *args, **kwargs):
        guard()
        result = original_write(self, *args, **kwargs)
        raw = self.binary.read_bytes()
        if kind == "persistent":
            raw = current_script(raw, kind)
            self.binary.write_bytes(raw)
        receipt = self.receipt if kind == "one-shot" else self.receipt_file
        receipt.write_bytes(optimizer._bytes(fixture_receipt(raw)))
        self._hia_ndu_current_fixture_image = raw
        guard()
        return result

    @wraps(original_setup)
    def setup(self):
        guard()
        closing = ExitStack()

        def cleanup():
            try:
                closing.close()
            finally:
                guard()

        self.addCleanup(cleanup)

        def admit(bridge):
            receipt = self.receipt if kind == "one-shot" else self.receipt_file
            return admit_fixture(bridge, expected_image=self._hia_ndu_current_fixture_image,
                expected_paths={"binary": self.binary.absolute(),
                                "build_receipt": receipt.absolute()}, guard=guard)

        closing.enter_context(patch.object(optimizer, "_bridge_identity", side_effect=admit))
        closing.enter_context(patch.object(prepared, "_bridge_identity", side_effect=admit))
        original_setup(self)
        guard()

    cls.setUp, cls.write_fixture = setup, write
    namespace["_hia_ndu_current_fixture_installed"] = True
    guard()
    if kind == "persistent":
        from tests.hia_ndu_reference_source_fixture import install as install_reference
        install_reference(namespace)
