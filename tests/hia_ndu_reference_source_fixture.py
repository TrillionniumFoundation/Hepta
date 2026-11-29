"""Run retained Rust-native NDU controls in their exact reference source view.

Only the original NativePersistentRankerTests class selects this fixture, and
only when its explicitly supplied build receipt is the original Rust profile.
The current product's HIA admission is unchanged.  The existing HIA installed
campaign keeps its own profile and uses the physical current implementations.
"""
from contextlib import ExitStack, contextmanager
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
from types import ModuleType
from unittest.mock import patch

from tests import hia_hosted_contract_source_fixture as imports

SELF = Path(__file__).resolve(strict=True)
ROOT = SELF.parents[1]
SELF_BYTES = SELF.read_bytes()
IMPORTS_PATH = Path(imports.__file__).resolve(strict=True)
IMPORTS_BYTES = IMPORTS_PATH.read_bytes()
READ = imports._read
IMPORT_SCOPE = imports._project_imports
READ_CODE, IMPORT_CODE = READ.__code__, IMPORT_SCOPE.__wrapped__.__code__
IMPORT_WRAPPER_CODE = IMPORT_SCOPE.__code__
RELATION = "tests/fixtures/hia_ndu_reference_transport_v1/relation.json"
RELATION_PIN = (1708, 'b84cf97547f23dc75a5fdeb7fe3ab6fffbbbc7788e05533d623b1cb7dd4bd8e0')
ORIGINAL_TEST = "tests/test_hia_ndu_persistent_ranker.py"
HOOK = (b"\nfrom tests.hia_ndu_current_transport_fixture import install as _install_current_transport_fixture\n"
        b"_install_current_transport_fixture(globals())\n\n")
ORIGINAL_TEST_PIN = (24624, "826bad4e9c5a45f8d5b1e56958708430c25356f96a873a29b15e9ea89e7d3ee1")
REFERENCE_SCHEMA = "hepta.hia.ndu-build.v1"
CURRENT_SCHEMA = "hepta.hia.ndu-native-build.v1"
OWNED = (
    "tests/hia_ndu_reference_source_fixture.py",
    "tests/test_hia_ndu_reference_source_fixture.py",
    RELATION,
    "tests/fixtures/hia_ndu_reference_transport_v1/prepared.py.txt",
    "tests/fixtures/hia_ndu_reference_transport_v1/persistent.py.txt",
)


def _pin(raw):
    return len(raw), sha256(raw).hexdigest()


def _json(raw):
    def pairs(values):
        result = {}
        for key, value in values:
            if key in result:
                raise ValueError("duplicate NDU reference fixture key")
            result[key] = value
        return result
    def invalid(value):
        raise ValueError("non-finite NDU reference fixture JSON: " + value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)


def _executed():
    if (Path(__file__).resolve(strict=True) != SELF or SELF.read_bytes() != SELF_BYTES
            or Path(imports.__file__).resolve(strict=True) != IMPORTS_PATH
            or IMPORTS_PATH != ROOT / "tests/hia_hosted_contract_source_fixture.py"
            or IMPORTS_PATH.read_bytes() != IMPORTS_BYTES
            or imports._read is not READ or READ.__code__ is not READ_CODE
            or imports._project_imports is not IMPORT_SCOPE
            or IMPORT_SCOPE.__code__ is not IMPORT_WRAPPER_CODE
            or IMPORT_SCOPE.__wrapped__.__code__ is not IMPORT_CODE):
        raise ValueError("executing NDU reference fixture reader changed")


def _inventory(root):
    root = Path(root).absolute()
    if root != root.resolve(strict=True):
        raise ValueError("NDU reference source root is redirected")
    def git(*args):
        result = subprocess.run(["git", "-C", str(root), *args], capture_output=True,
                                env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_PAGER": "cat"},
                                check=True)
        return result.stdout
    top = git("rev-parse", "--show-toplevel").decode().strip()
    if top != str(root):
        raise ValueError("NDU reference fixture requires its actual Git root")
    head = git("rev-parse", "HEAD").decode().strip()
    index = git("ls-files", "--stage", "-z")
    names = []
    for record in index.split(b"\0"):
        if not record:
            continue
        metadata, name = record.split(b"\t", 1)
        mode, blob, stage = metadata.decode().split()
        if mode not in ("100644", "100755") or stage != "0":
            raise ValueError("NDU reference fixture has a non-file or unmerged source")
        names.append(name.decode())
    if len(names) != len(set(names)):
        raise ValueError("NDU reference fixture repeats a tracked source")
    return head, index, tuple(sorted(set(names) | set(OWNED)))


def _relation(root, captured):
    raw = captured[RELATION][0]
    if RELATION_PIN is None or _pin(raw) != RELATION_PIN:
        raise ValueError("NDU reference source relation changed")
    relation = _json(raw)
    if (relation.get("schema") != "hepta.test.ndu-original-native-source-view.v1"
            or relation.get("reference_commit") != "d6472b33644f93e8a36256f9ce8b1c8b9aa29a26"
            or relation.get("current_production_implementation") != "HIA"
            or relation.get("reference_sources_are_product_inputs") is not False
            or set(relation["sources"]) != {
                "hepta/hia_ndu_optimizer.py", "hepta/hia_ndu_prepared_ranker.py",
                "hepta/hia_ndu_persistent_ranker.py"}):
        raise ValueError("unreviewed NDU reference source relation")
    projected = {}
    for name, row in relation["sources"].items():
        current, mode = captured[name]
        reference = captured[row["fixture"]][0]
        if (_pin(current) != (row["current"]["bytes"], row["current"]["sha256"])
                or _pin(reference) != (row["reference"]["bytes"], row["reference"]["sha256"])
                or sha1(b"blob " + str(len(reference)).encode() + b"\0" + reference).hexdigest()
                   != row["reference"]["git_blob"]):
            raise ValueError("NDU current or exact reference source differs: " + name)
        projected[name] = reference, mode
    original = captured[ORIGINAL_TEST][0]
    if original.count(HOOK) != 1 or _pin(original.replace(HOOK, b"", 1)) != ORIGINAL_TEST_PIN:
        raise ValueError("original native NDU test source changed")
    if (captured["tests/hia_ndu_reference_source_fixture.py"][0] != SELF_BYTES
            or captured["tests/hia_hosted_contract_source_fixture.py"][0] != IMPORTS_BYTES):
        raise ValueError("NDU reference view does not contain its actual readers")
    return relation, projected


@contextmanager
def reference_source(root):
    """Capture current Git sources, substitute three exact oracle files, reread."""
    _executed()
    root = Path(root).absolute()
    identity = _inventory(root)
    captured = {name: READ(root, name) for name in identity[2]}
    relation, projected = _relation(root, captured)
    expected = {**captured, **projected}
    with tempfile.TemporaryDirectory(prefix="hia-original-ndu-source-") as temporary:
        view = Path(temporary) / "source"
        view.mkdir(mode=0o700)
        for name, (raw, mode) in expected.items():
            destination = view / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open("xb") as stream:
                stream.write(raw)
            destination.chmod(mode)

        def verify():
            _executed()
            if _inventory(root) != identity:
                raise ValueError("NDU reference Git identity or source inventory changed")
            names = tuple(sorted(path.relative_to(view).as_posix()
                                 for path in view.rglob("*") if path.is_file() or path.is_symlink()))
            if names != identity[2]:
                raise ValueError("NDU reference view source inventory changed")
            for name, record in captured.items():
                if READ(root, name) != record:
                    raise ValueError("current NDU fixture source changed: " + name)
            for name, record in expected.items():
                if READ(view, name) != record:
                    raise ValueError("retained NDU fixture source changed: " + name)
            _executed()

        verify()
        proof = {"scope": "ORIGINAL_RUST_NATIVE_NDU_REFERENCE_TESTS",
                 "reference_commit": relation["reference_commit"],
                 "current_head": identity[0], "source_count": len(captured),
                 "relation_sha256": sha256(captured[RELATION][0]).hexdigest(),
                 "current_product_qualified": False, "terminal_inputs_stable": False}
        try:
            yield view, proof
        finally:
            verify()
            proof["terminal_inputs_stable"] = True


def _external(path, limit):
    path = Path(path).absolute()
    if path != path.resolve(strict=True):
        raise ValueError("NDU reference input is redirected")
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode) or not 0 < before.st_size <= limit:
            raise ValueError("NDU reference input exceeds its original regular-file bound")
        chunks = []
        remaining = before.st_size + 1
        while remaining:
            raw = os.read(descriptor, min(remaining, 1024 * 1024))
            if not raw:
                break
            chunks.append(raw)
            remaining -= len(raw)
        raw = b"".join(chunks)
        after = os.fstat(descriptor)
        fields = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_size",
                  "st_mtime_ns", "st_ctime_ns")
        if (len(raw) != before.st_size
                or any(getattr(before, name) != getattr(after, name) for name in fields)):
            raise ValueError("NDU reference input changed during its bounded read")
        return path, (raw, stat.S_IMODE(before.st_mode))
    finally:
        os.close(descriptor)


def install(namespace):
    """Bind only original NativePersistentRankerTests, after its existing hook."""
    _executed()
    module = sys.modules.get(namespace.get("__name__"))
    if (not isinstance(module, ModuleType) or vars(module) is not namespace
            or Path(namespace["__file__"]).resolve(strict=True) != ROOT / ORIGINAL_TEST):
        raise ValueError("unreviewed NDU reference test module or root")
    raw = (ROOT / ORIGINAL_TEST).read_bytes()
    if raw.count(HOOK) != 1 or _pin(raw.replace(HOOK, b"", 1)) != ORIGINAL_TEST_PIN:
        raise ValueError("original native NDU test source changed")
    cls = namespace["NativePersistentRankerTests"]
    if cls.__module__ != namespace["__name__"] or "setUpClass" in cls.__dict__:
        raise ValueError("NDU reference class setup was already replaced")

    @classmethod
    def setup_class(case_class):
        _executed()
        selected = (os.environ.get("HEPTA_NDU_BRIDGE"), os.environ.get("HEPTA_NDU_BUILD"))
        if not all(selected):
            raise ValueError("original native NDU reference inputs were not supplied")
        receipt_path, receipt = _external(Path(selected[1]) / "build-receipt.json", 4 * 1024 * 1024)
        schema = _json(receipt[0]).get("schema")
        if schema == CURRENT_SCHEMA:
            # Existing current-HIA qualification keeps its own actual owner.
            # This does not reinterpret the Rust-only original hello assertion.
            return
        if schema != REFERENCE_SCHEMA:
            raise ValueError("unreviewed NDU native test input profile")
        binary_path, binary = _external(selected[0], 128 * 1024 * 1024)
        stack = ExitStack()
        case_class.addClassCleanup(stack.close)
        view, proof = stack.enter_context(reference_source(ROOT))

        def terminal():
            if ((os.environ.get("HEPTA_NDU_BRIDGE"), os.environ.get("HEPTA_NDU_BUILD")) != selected
                    or _external(binary_path, 128 * 1024 * 1024)[1] != binary
                    or _external(receipt_path, 4 * 1024 * 1024)[1] != receipt):
                raise ValueError("original native NDU external inputs changed")
            _executed()
        stack.callback(terminal)
        stack.enter_context(patch.object(sys, "dont_write_bytecode", True))
        stack.enter_context(IMPORT_SCOPE(view))
        from hepta import hia_ndu_optimizer as original
        from hepta.hia_ndu_prepared_ranker import PreparedNduRanker
        from hepta.hia_ndu_persistent_ranker import PersistentNduRanker
        admitted, identity = original._bridge_identity({
            "binary": str(binary_path), "build_receipt": str(receipt_path)})
        if (admitted.data != binary[0]
                or identity["binary_sha256"] != sha256(binary[0]).hexdigest()
                or identity["build_receipt_sha256"] != sha256(receipt[0]).hexdigest()):
            raise ValueError("original native NDU admission did not bind actual inputs")
        for name, value in (("PreparedNduRanker", PreparedNduRanker),
                            ("PersistentNduRanker", PersistentNduRanker),
                            ("_bytes", original._bytes),
                            ("_run_bounded_shadow", original._run_bounded_shadow)):
            stack.enter_context(patch.object(module, name, value))
        proof.update(binary_sha256=sha256(binary[0]).hexdigest(),
                     receipt_sha256=sha256(receipt[0]).hexdigest())
        case_class._hia_original_native_reference = proof

    cls.setUpClass = setup_class
