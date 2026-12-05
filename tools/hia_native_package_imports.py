"""Execute native package construction imports from a complete captured Git source."""
from __future__ import annotations
import base64
import hashlib
import importlib.abc
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SELF = Path(__file__).absolute()
SELF_BYTES = SELF.read_bytes()
_ACTIVE = None
SCHEMA = "hepta.hia.native-package-captured-imports.v1"


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _physical(path, limit=64 << 20):
    path = Path(path).absolute()
    _require(path == path.resolve(strict=True), "captured import path is redirected")
    before = path.lstat()
    _require(stat.S_ISREG(before.st_mode) and (limit is None or before.st_size <= limit),
             "captured import input is not a bounded regular file")
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        identity = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_nlink,
                              s.st_size, s.st_mtime_ns, s.st_ctime_ns)
        _require(identity(os.fstat(fd)) == identity(before), "import input changed before read")
        chunks = []
        while True:
            value = os.read(fd, 1 << 20)
            if not value:
                break
            chunks.append(value)
        raw = b"".join(chunks)
        _require(len(raw) == before.st_size and identity(os.fstat(fd)) == identity(before),
                 "import input changed while reading")
    finally:
        os.close(fd)
    _require(identity(path.lstat()) == identity(before), "import input changed after read")
    return raw


def _git(root, *arguments):
    return subprocess.check_output(
        ["/usr/bin/git", "-C", str(root), *arguments],
        env={**os.environ, "GIT_OPTIONAL_LOCKS": "0", "GIT_NO_LAZY_FETCH": "1"},
        timeout=30)


def _implementation(name):
    return name in ("tools", "hepta") or name.startswith(("tools.", "hepta."))


class _CapturedLoader(importlib.abc.Loader):
    def __init__(self, owner, name, relative, package=False, namespace=False, bootstrap=False):
        self.owner, self.name, self.relative = owner, name, relative
        self.package, self.namespace, self.bootstrap = package, namespace, bootstrap

    def create_module(self, spec):
        return self.owner.bootstrap if self.bootstrap else None

    def exec_module(self, module):
        self.owner.records[self.name] = (module, self)
        if self.namespace:
            module.__path__ = [str(self.owner.root / self.relative)]
            return
        module.__file__ = str(self.owner.root / self.relative)
        module.__loader__ = self
        if self.package:
            module.__path__ = [str((self.owner.root / self.relative).parent)]
        if not self.bootstrap:
            raw = self.owner.inputs[self.relative]
            exec(compile(raw, module.__file__, "exec", dont_inherit=True, optimize=0),
                 module.__dict__)


class CapturedImportContext(importlib.abc.MetaPathFinder):
    """Private construction context; unrelated existing implementation imports are refused."""

    def __init__(self, root, *, entry_bytes, imports_bytes, entry_module, bootstrap):
        self.root = Path(root).absolute()
        _require(self.root == ROOT and self.root == self.root.resolve(strict=True),
                 "captured imports belong to another physical root")
        self.entry_module, self.bootstrap = entry_module, bootstrap
        self.entry_bytes, self.imports_bytes = entry_bytes, imports_bytes
        _require(bootstrap is sys.modules.get(__name__)
                 and imports_bytes == SELF_BYTES
                 and entry_module is sys.modules.get("__main__"),
                 "captured import bootstrap does not match the executed entry")
        _require(not any(_implementation(name) for name in sys.modules),
                 "native package entry requires a fresh implementation namespace")
        _require(not _git(self.root, "status", "--porcelain=v1", "--untracked-files=no").strip(),
                 "native package entry requires clean committed source")
        self.head = _git(self.root, "rev-parse", "HEAD").decode().strip()
        self.tree = _git(self.root, "rev-parse", "HEAD^{tree}").decode().strip()
        self.inputs, self.modes = {}, {}
        for record in _git(self.root, "ls-files", "--stage", "-z", "--", "hepta", "tools").split(b"\0"):
            if not record:
                continue
            header, name = record.split(b"\t", 1)
            if not name.endswith(b".py"):
                continue
            mode, oid, stage = header.decode("ascii").split()
            relative = name.decode("ascii")
            _require(stage == "0" and mode in ("100644", "100755")
                     and all(part not in ("", ".", "..") for part in relative.split("/")),
                     "native package Python inventory is not an exact Git index")
            raw = _physical(self.root / relative)
            actual = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
            _require(actual == oid, "Python input differs from its committed Git blob: " + relative)
            expected_mode = int(mode, 8) & 0o777
            _require(stat.S_IMODE((self.root / relative).stat().st_mode) == expected_mode,
                     "Python input mode differs from its committed Git entry: " + relative)
            self.inputs[relative] = raw
            self.modes[relative] = expected_mode
        _require(self.inputs.get("tools/hia_native_package_entry.py") == entry_bytes
                 and self.inputs.get("tools/hia_native_package_imports.py") == imports_bytes,
                 "native package entry/import owner differs from captured Git input")
        self.namespaces = set()
        for relative in self.inputs:
            parts = relative.split("/")[:-1]
            self.namespaces.update("/".join(parts[:n]) for n in range(1, len(parts) + 1))
        self.records = {}
        self._receipt = {
            "schema": SCHEMA, "source_head": self.head, "source_tree": self.tree,
            "entry_source_sha256": hashlib.sha256(entry_bytes).hexdigest(),
            "import_owner_source_sha256": hashlib.sha256(imports_bytes).hexdigest(),
            "captured_python_sources": {
                name: hashlib.sha256(raw).hexdigest() for name, raw in sorted(self.inputs.items())},
            "module_domains": ["tools", "hepta"],
            "source_execution": "compile and execute captured immutable bytes",
            "preloaded_implementation_modules_allowed": False,
            "host_execution_is_native_qualified": False,
        }

    def __enter__(self):
        global _ACTIVE
        _require(_ACTIVE is None, "native package import context is already active")
        _ACTIVE = self
        sys.meta_path.insert(0, self)
        return self

    def __exit__(self, exc_type, exc, tb):
        global _ACTIVE
        if self in sys.meta_path:
            sys.meta_path.remove(self)
        if _ACTIVE is self:
            _ACTIVE = None

    def find_spec(self, fullname, path=None, target=None):
        if not _implementation(fullname):
            return None
        stem = fullname.replace(".", "/")
        if stem + "/__init__.py" in self.inputs:
            relative, package, namespace = stem + "/__init__.py", True, False
        elif stem + ".py" in self.inputs:
            relative, package, namespace = stem + ".py", False, False
        elif stem in self.namespaces:
            relative, package, namespace = stem, True, True
        else:
            raise ModuleNotFoundError("implementation module is outside captured source: " + fullname)
        loader = _CapturedLoader(self, fullname, relative, package, namespace,
                                 fullname == "tools.hia_native_package_imports")
        spec = importlib.machinery.ModuleSpec(fullname, loader, is_package=package)
        if not namespace:
            spec.origin = str(self.root / relative)
        if package:
            spec.submodule_search_locations = [str(self.root / stem)]
        return spec

    def verify(self, captured=None):
        _require(_ACTIVE is self and self in sys.meta_path, "captured import owner is not active")
        _require(_git(self.root, "rev-parse", "HEAD").decode().strip() == self.head,
                 "captured import Git head changed")
        _require(not _git(self.root, "status", "--porcelain=v1", "--untracked-files=no").strip(),
                 "captured import source became dirty")
        for name, raw in self.inputs.items():
            _require(_physical(self.root / name) == raw
                     and stat.S_IMODE((self.root / name).stat().st_mode) == self.modes[name],
                     "captured import physical source changed: " + name)
            if captured is not None:
                _require(captured.get(name) == raw, "executed Python input lacks package custody: " + name)
        for name, module in tuple(sys.modules.items()):
            if _implementation(name):
                _require(name in self.records and self.records[name][0] is module,
                         "implementation module bypassed captured execution: " + name)
            location = getattr(module, "__file__", None)
            if not location:
                continue
            path = Path(location).absolute()
            if path.is_relative_to(self.root) and path.suffix == ".py":
                relative = path.relative_to(self.root).as_posix()
                if relative.startswith(("tools/", "hepta/")):
                    _require(module is self.entry_module or module is self.bootstrap
                             or any(module is item[0] for item in self.records.values()),
                             "implementation alias bypassed captured execution: " + name)
        for name, (module, loader) in self.records.items():
            _require(sys.modules.get(name) is module
                     and getattr(module, "__spec__", None) is not None
                     and module.__spec__.loader is loader,
                     "captured implementation module was replaced: " + name)
            if loader.package:
                directory = (self.root / loader.relative if loader.namespace
                             else (self.root / loader.relative).parent)
                _require(tuple(module.__path__) == (str(directory),)
                         and tuple(module.__spec__.submodule_search_locations) == (str(directory),),
                         "captured package search path changed")
            if not loader.namespace:
                _require(Path(module.__file__).absolute() == self.root / loader.relative
                         and module.__loader__ is loader,
                         "captured implementation loader or location changed")
        _require(_physical(SELF) == self.imports_bytes
                 and _physical(self.root / "tools/hia_native_package_entry.py") == self.entry_bytes,
                 "captured construction bootstrap changed")

    @property
    def receipt(self):
        return json.loads(json.dumps(self._receipt))


def active_context(root):
    return _ACTIVE if type(_ACTIVE) is CapturedImportContext and _ACTIVE.root == Path(root).absolute() else None


def require_context(root, captured):
    value = active_context(root)
    _require(value is not None, "native package custody requires the captured-source construction entry")
    value.verify(captured)
    return value




def _failed_source_stream(path, limit=64 << 20):
    """Read one unchanged diagnostic snapshot, with a hard byte bound even during growth."""
    path = Path(path).absolute()
    _require(path == path.resolve(strict=True), "diagnostic path is redirected")
    before = path.lstat()
    _require(stat.S_ISREG(before.st_mode) and 0 <= before.st_size <= limit,
             "diagnostic input is not a bounded regular file")
    identity = lambda value: (value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
                              value.st_size, value.st_mtime_ns, value.st_ctime_ns)
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        _require(identity(os.fstat(fd)) == identity(before), "diagnostic changed before read")
        chunks, remaining = [], before.st_size
        while remaining:
            data = os.read(fd, min(1 << 20, remaining))
            _require(data, "diagnostic ended before its original size")
            chunks.append(data)
            remaining -= len(data)
        _require(identity(os.fstat(fd)) == identity(before), "diagnostic changed during read")
        raw = b"".join(chunks)
    finally:
        os.close(fd)
    _require(len(raw) == before.st_size and identity(path.lstat()) == identity(before),
             "diagnostic changed after read")
    return raw

def _failed_source_entry(record, returncode):
    """Carry bounded, reversible original diagnostics across caller-owned temp cleanup."""
    preview_limit = 32 << 10
    diagnostic = {
        "schema": "hepta.hia.native-package-source-entry-failure.v1",
        "returncode": returncode, "record": str(record),
        "record_may_be_removed_by_caller": True,
        "stream_read_limit_bytes": 64 << 20,
        "stream_preview_limit_bytes": preview_limit, "streams": {},
    }
    for name in ("stdout", "stderr"):
        try:
            raw = _failed_source_stream(record / name)
        except Exception as error:
            diagnostic["streams"][name] = {
                "status": "unavailable", "error": type(error).__name__ + ": " + str(error),
            }
            continue
        complete = len(raw) <= preview_limit
        ranges = ((0, raw),) if complete else (
            (0, raw[:preview_limit // 2]),
            (len(raw) - preview_limit // 2, raw[-preview_limit // 2:]),
        )
        diagnostic["streams"][name] = {
            "status": "observed", "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(), "complete": complete,
            "segments": [
                {"offset": offset, "bytes": len(data),
                 "base64": base64.b64encode(data).decode("ascii")}
                for offset, data in ranges
            ],
        }
    return RuntimeError(
        "native package captured-source entry failed; "
        "HIA_NATIVE_PACKAGE_SOURCE_ENTRY_FAILURE_JSON="
        + json.dumps(diagnostic, sort_keys=True, separators=(",", ":"))
    )

def run_clean_build(root, output, compiler, cold_report):
    """Delegate an ordinary long-lived API caller to the closed fresh construction entry."""
    root = Path(root).absolute()
    _require(root == ROOT and _physical(SELF) == SELF_BYTES,
             "native package launcher differs from its executed source")
    output = Path(output).absolute()
    _require(not output.exists(), "native package output already exists")
    entry = root / "tools/hia_native_package_entry.py"
    entry_bytes, imports_bytes = _physical(entry), _physical(SELF)
    record = output.parent / (output.name + ".source-entry")
    record.mkdir(mode=0o700, parents=False, exist_ok=False)
    request = {"root": str(root), "output": str(output), "compiler": str(Path(compiler).absolute()),
               "cold_report": str(Path(cold_report).absolute()), "result": str(record / "result.json")}
    launcher = ("__file__=" + repr(str(entry)) + "\n_CAPTURING_ENTRY_BYTES=" + repr(entry_bytes)
                + "\n_CAPTURING_IMPORT_BYTES=" + repr(imports_bytes)
                + "\nexec(compile(_CAPTURING_ENTRY_BYTES,__file__,'exec',dont_inherit=True,optimize=0),globals())")
    (record / "request.json").write_text(json.dumps(request, sort_keys=True, indent=2) + "\n")
    (record / "entry.py").write_bytes(entry_bytes)
    (record / "imports.py").write_bytes(imports_bytes)
    with (record / "stdout").open("xb") as stdout, (record / "stderr").open("xb") as stderr:
        completed = subprocess.run([sys.executable, "-I", "-B", "-c", launcher, json.dumps(request)],
                                   stdout=stdout, stderr=stderr)
    (record / "returncode.json").write_text(json.dumps({"returncode": completed.returncode}) + "\n")
    if completed.returncode:
        raise _failed_source_entry(record, completed.returncode)
    result = json.loads((record / "result.json").read_bytes())
    wheel = Path(result["wheel"])
    _require(result["schema"] == "hepta.hia.native-package-source-entry-result.v1"
             and wheel.parent == output and wheel.suffix == ".whl"
             and _physical(entry) == entry_bytes and _physical(SELF) == imports_bytes,
             "native package construction result has another source identity")
    wheel_raw = _physical(wheel, None)
    report_raw = _physical(output / "build.json", None)
    _require(hashlib.sha256(wheel_raw).hexdigest() == result["wheel_sha256"]
             and hashlib.sha256(report_raw).hexdigest() == result["build_report_sha256"],
             "native package wheel or report changed after captured construction")
    return wheel
