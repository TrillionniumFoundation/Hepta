"""Identity and completeness checks for the optional, pinned Z3 installation.

A distribution version and pip check do not establish that native payloads
exist. Some supported importlib.metadata implementations filter missing paths
from Distribution.files, so completeness is checked against raw wheel RECORD.
The solver remains optional: non-SMT tools can discover an unavailable state,
while proof callers receive an explicit failure before issuing any query.

This is an observed on-disk identity, not signed provenance or an attestation of
loaded memory. Python, the loader and a non-tampering host remain assumptions.
"""
from __future__ import annotations

import base64
import csv
from email.parser import BytesParser
from hashlib import sha256
import importlib
from importlib import metadata
import io
import json
import os
from pathlib import Path, PurePosixPath
import stat
import sys

# Install the existing first-import monitor before discovery can import Z3.
# It retains the original refusal to authorize a preloaded binding/library.
from .hia_solver_identity import (VerifiedSolverRejected,
                                 solver_identity as _controlled_solver_identity)
from .hia_loaded_source import register_loaded_module as _register_loaded_source

SCHEMA = "hepta.hia.solver-installation.v1"
DISTRIBUTION_VERSION = "4.15.4.0"
SOLVER_VERSION = "4.15.4"
MAX_FILE_BYTES = 128 * 1024 * 1024
MAX_RECORD_BYTES = 1024 * 1024
MAX_METADATA_BYTES = 1024 * 1024
MAX_PACKAGE_BYTES = 256 * 1024 * 1024


class SolverEnvironmentError(ImportError):
    """The optional solver cannot establish its qualified installation."""

    def __init__(self, code, message, observation=None):
        super().__init__("E_HIA_SOLVER_ENVIRONMENT: " + code + ": " + message)
        self.code = code
        self.observation = observation


def _fail(code, message, observation):
    raise SolverEnvironmentError(code, message, observation)


def _read_file(path, limit, observation):
    flags = (os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
             | getattr(os, "O_NONBLOCK", 0))
    try:
        with os.fdopen(os.open(path, flags), "rb") as handle:
            before = os.fstat(handle.fileno())
            if not stat.S_ISREG(before.st_mode) or before.st_size > limit:
                _fail("payload_bounds", "solver payload is not a bounded regular file", observation)
            data = handle.read(limit + 1)
            after = os.fstat(handle.fileno())
        fields = ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns")
        if len(data) > limit or len(data) != before.st_size or any(
                getattr(before, key) != getattr(after, key) for key in fields):
            _fail("payload_changed", "solver payload changed during capture", observation)
        return data
    except OSError as error:
        _fail("payload_unavailable", "required solver payload cannot be read: " + type(error).__name__, observation)


def _metadata_snapshot(observation):
    try:
        distribution = metadata.distribution("z3-solver")
    except metadata.PackageNotFoundError:
        _fail("distribution_missing", "install the declared verification extra", observation)
    # The public read_text/version APIs may read an unbounded file or wait on a
    # FIFO. This profile accepts the selected standard filesystem distribution
    # only. CPython exposes its metadata path through _path; bind that path to
    # the public package-root locator before opening any metadata ourselves.
    if type(distribution) is not metadata.PathDistribution:
        _fail("distribution_layout", "a standard filesystem wheel installation is required", observation)
    directory = getattr(distribution, "_path", None)
    root = distribution.locate_file("")
    canonical = "z3_solver-" + DISTRIBUTION_VERSION + ".dist-info"
    if not isinstance(directory, Path) or not isinstance(root, Path):
        _fail("distribution_layout", "wheel metadata must use filesystem paths", observation)
    if (directory.name != canonical or directory.is_symlink()
            or directory.parent.resolve() != root.resolve()
            or directory.resolve().parent != root.resolve()):
        _fail("distribution_layout", "selected metadata is outside the canonical pinned wheel layout", observation)
    raw_metadata = _read_file(directory / "METADATA", MAX_METADATA_BYTES, observation)
    headers = BytesParser().parsebytes(raw_metadata, headersonly=True)
    if headers.get_all("Name", []) != ["z3-solver"] or len(headers.get_all("Version", [])) != 1:
        _fail("metadata_identity", "wheel metadata must identify exactly one z3-solver version", observation)
    observation["distribution_version"] = headers["Version"]
    observation["metadata_sha256"] = sha256(raw_metadata).hexdigest()
    if headers["Version"] != DISTRIBUTION_VERSION:
        _fail("distribution_version", "z3-solver distribution is outside the pinned profile", observation)
    raw_record = _read_file(directory / "RECORD", MAX_RECORD_BYTES, observation)
    if not raw_record:
        _fail("record_unavailable", "a bounded, complete wheel RECORD is required", observation)
    observation["record_sha256"] = sha256(raw_record).hexdigest()
    return distribution, directory, raw_metadata, raw_record


def _package_snapshot(observation):
    distribution, directory, raw_metadata, raw_record = _metadata_snapshot(observation)
    try:
        rows = list(csv.reader(io.StringIO(raw_record.decode("utf-8")), strict=True))
    except (csv.Error, UnicodeError):
        _fail("record_malformed", "wheel RECORD is not valid CSV", observation)
    if not rows or len(rows) > 2048:
        _fail("record_bounds", "wheel RECORD row count is outside the profile", observation)
    records = {}
    for row in rows:
        if len(row) != 3 or not row[0] or row[0] in records:
            _fail("record_malformed", "wheel RECORD contains malformed or duplicate paths", observation)
        records[row[0]] = row[1:]
    suffix = "dll" if sys.platform in ("win32", "cygwin") else "dylib" if sys.platform == "darwin" else "so"
    native_name = "z3/lib/libz3." + suffix
    required = ("z3/__init__.py", "z3/z3.py", "z3/z3core.py",
                "z3/z3types.py", "z3/z3consts.py", native_name)
    if any(name not in records for name in required):
        _fail("required_payload_unrecorded", "wheel RECORD must identify the binding and bundled native library", observation)
    package_root = Path(distribution.locate_file("z3")).resolve()
    observation["package_root"] = str(package_root)
    observed_files = observation["files"] = {}
    binding_bytes = {}
    native_bytes = None
    total = 0
    for name, (encoded_hash, size_text) in sorted(records.items()):
        if not name.startswith("z3/"):
            continue
        relative = PurePosixPath(name)
        if relative.is_absolute() or ".." in relative.parts or "\\" in name:
            _fail("record_path", "solver payload path is outside its package", observation)
        if not encoded_hash and name.endswith(".pyc"):
            continue  # Interpreter caches are not wheel payload or proof inputs.
        try:
            algorithm, value = encoded_hash.split("=", 1)
            expected = base64.b64decode(value + "=" * (-len(value) % 4), altchars=b"-_", validate=True)
            expected_size = int(size_text)
        except (ValueError, TypeError):
            _fail("record_hash", "every solver payload needs a SHA256 and size", observation)
        if algorithm != "sha256" or len(expected) != 32 or not 0 <= expected_size <= MAX_FILE_BYTES:
            _fail("record_hash", "solver payload identity is outside the SHA256 profile", observation)
        path = Path(distribution.locate_file(name))
        if path.parent.resolve() != package_root and package_root not in path.parent.resolve().parents:
            _fail("record_path", "solver payload resolves outside its package", observation)
        row = observed_files[name] = {"expected_sha256": expected.hex(), "expected_bytes": expected_size}
        data = _read_file(path, MAX_FILE_BYTES, observation)
        row.update(sha256=sha256(data).hexdigest(), bytes=len(data))
        if len(data) != expected_size or row["sha256"] != expected.hex():
            _fail("payload_identity", "solver payload differs from wheel RECORD: " + name, observation)
        total += len(data)
        if total > MAX_PACKAGE_BYTES:
            _fail("package_bounds", "solver package exceeds the identity budget", observation)
        if name == native_name:
            native_bytes = data
        if name.endswith(".py"):
            binding_bytes[name] = data
    actual_sources = {"z3/" + str(path.relative_to(package_root)).replace(os.sep, "/")
                      for path in package_root.rglob("*.py")}
    if actual_sources != set(binding_bytes):
        _fail("unrecorded_binding", "Python binding source inventory differs from wheel RECORD", observation)
    if _read_file(directory / "RECORD", MAX_RECORD_BYTES, observation) != raw_record:
        _fail("record_changed", "wheel RECORD changed during payload capture", observation)
    if _read_file(directory / "METADATA", MAX_METADATA_BYTES, observation) != raw_metadata:
        _fail("metadata_changed", "wheel METADATA changed during payload capture", observation)
    digest = sha256()
    for name, data in sorted(binding_bytes.items()):
        digest.update(name.removeprefix("z3/").encode() + b"\0" + data + b"\0")
    return {"package_root": package_root, "library": Path(distribution.locate_file(native_name)).resolve(),
            "binding_sha256": digest.hexdigest(), "library_sha256": observed_files[native_name]["sha256"],
            "library_bytes": native_bytes}


def _loaded_identity(module, package, observation):
    try:
        if Path(module.__file__).resolve() != package["package_root"] / "__init__.py":
            _fail("binding_origin", "imported Z3 binding differs from the recorded package", observation)
        function = module.z3core.Z3_get_version.__defaults__[0].f
        libraries = [value for value in function._objects.values() if hasattr(value, "_name")]
        if len(libraries) != 1:
            _fail("loaded_library_ambiguous", "actual ctypes solver library is ambiguous", observation)
        library = Path(libraries[0]._name).resolve(strict=True)
        observation["loaded_library_path"] = str(library)
        if library != package["library"]:
            _fail("loaded_library_origin", "actual ctypes library differs from the bundled native payload", observation)
        actual = _read_file(library, MAX_FILE_BYTES, observation)
        # Retain the full post-import reread. Equality with this observation's
        # immutable, RECORD-checked bytes is stronger than recomputing their
        # digest, and avoids hashing the large native payload twice. These
        # bytes are not returned in observations/identities or cached across
        # calls; the proof boundary still performs a fresh complete capture.
        if actual != package["library_bytes"]:
            _fail("loaded_library_changed", "native payload changed after package capture", observation)
        version = module.get_version_string()
        observation["loaded_solver_version"] = version
        if version != SOLVER_VERSION:
            _fail("loaded_solver_version", "native Z3 version differs from the pinned binding profile", observation)
        installed = {"name": "Z3", "version": version,
                     "binding_sha256": package["binding_sha256"], "library_sha256": package["library_sha256"]}
        try:
            controlled = _controlled_solver_identity(module, expected_version=SOLVER_VERSION)
        except VerifiedSolverRejected as error:
            _fail("controlled_import_unavailable", str(error), observation)
        if any(controlled.get(name) != value for name, value in installed.items()):
            _fail("controlled_identity_mismatch", "controlled import differs from the recorded installation", observation)
        return controlled
    except SolverEnvironmentError:
        raise
    except (AttributeError, IndexError, TypeError, ValueError, OSError) as error:
        _fail("loaded_identity_unavailable", "cannot identify actual Z3 binding/library: " + type(error).__name__, observation)


def _observe(module=None):
    observation = {"schema": SCHEMA, "status": "unavailable",
                   "expected_distribution_version": DISTRIBUTION_VERSION,
                   "expected_solver_version": SOLVER_VERSION}
    try:
        package = _package_snapshot(observation)
    except SolverEnvironmentError:
        raise
    except (OSError, ValueError, TypeError, UnicodeError) as error:
        _fail("installation_unavailable", "solver installation capture failed: " + type(error).__name__, observation)
    if module is None:
        try:
            module = importlib.import_module("z3")
        except Exception as error:
            _fail("binding_load_failed", "qualified solver import failed: " + type(error).__name__, observation)
    observation["solver"] = _loaded_identity(module, package, observation)
    observation["status"] = "available"
    return module, observation


def load_pinned_solver():
    """Load only a complete, byte-checked bundle; failures never run a query."""
    return _observe()[0]


def load_pinned_solver_with_identity(*, include_path=False):
    """Return the module and identity from one fresh qualified capture.

    Proof callers can consume the load-time identity without immediately
    rereading the same complete package. Nothing is cached between calls;
    solver_identity still performs the independent final-boundary recheck.
    """
    module, observed = _observe()
    return module, _identity_from_observation(observed, include_path=include_path)


def _identity_from_observation(observed, *, include_path):
    result = json.loads(json.dumps(observed["solver"]))
    if include_path:
        result["library_path"] = observed["loaded_library_path"]
    return result


def solver_identity(module, *, include_path=False):
    """Recheck the exact binding/native payload at the proof boundary."""
    observed = _observe(module)[1]
    return _identity_from_observation(observed, include_path=include_path)


def inspect_solver_installation():
    """Read-only operator preflight, retaining unavailable state and diagnostics."""
    try:
        return _observe()[1]
    except SolverEnvironmentError as error:
        result = dict(error.observation or {"schema": SCHEMA, "status": "unavailable"})
        result.update(code=error.code, diagnostic=str(error))
        return result


def solver_installation_fingerprint():
    """Stable content identity for worker pins, including missing dependencies."""
    observed = inspect_solver_installation()
    # Exclude diagnostic path names, while retaining the actual controlled
    # load binding: a relocated installation acquires new file custody.
    identity = {key: value for key, value in observed.items()
                if key not in {"package_root", "loaded_library_path", "diagnostic"}}
    return sha256(json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def main():
    result = inspect_solver_installation()
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "available" else 2


_register_loaded_source(__name__)


if __name__ == "__main__":
    raise SystemExit(main())
