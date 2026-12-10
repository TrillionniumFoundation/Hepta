"""Bind a complete import-library package separately from native cold authority.

The native report remains unchanged.  Package and orchestration inputs are
exact committed Git blobs in a clean physical worktree; this receipt never
qualifies Python or mechanical C sources as native HIA.  A caller may use a
normal committed successor containing the exact prepared native bytes.  Its
host commit and the cold campaign's original source commit remain distinct.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import stat
import sys

from tools.hia_cold_compiler import _regular, read_cold_build_inputs
from tools.hia_component_input_custody import _canonical, _git, _git_inputs, _name
from tools.hia_native_worker_source_authority import SOURCE_SUFFIXES

ROOT = Path(__file__).resolve().parents[1]
SELF = Path(__file__).absolute()
SELF_BYTES = SELF.read_bytes()
SCHEMA = "hepta.hia.native-package-source-custody.v1"
MANIFEST = "MANIFEST.in"
# Builder data is captured separately from the installable package members.
HOST_BUILD_INPUTS = ("tools/hia_cli_unicode_tables.json",)
HOST_TRANSPORT_INCLUDES = frozenset({
    "hepta/native/carrier_cell_dispatch.inc",
    "hepta/native/carrier_image_dispatch.inc",
})
# These explicitly named target-development sources may travel in an sdist.
# MANIFEST.in remains the inclusion authority, and Git binds their actual bytes.
# Their presence does not qualify them for the admitted native compiler target.
OPTIONAL_TARGET_SOURCES = frozenset({
    "authoring/aarch64_darwin_abi/caller.S",
    "authoring/aarch64_darwin_abi/transform.hepta",
    "authoring/aarch64_darwin_cold_admission/admission.author.py",
    "authoring/aarch64_darwin_cold_construction/construction.author.py",
    "authoring/aarch64_darwin_leaf_owner/policy.author.py",
    "authoring/aarch64_darwin_leaf_owner/syscalls.S",
    "examples/hia_bootstrap/core_json_cli_aarch64_host4_packer.hepta",
    "examples/hia_bootstrap/darwin_cold_construction_admit.hepta",
    "examples/hia_bootstrap/darwin_cold_construction_owner.hepta",
    "examples/hia_bootstrap/darwin_compact_executable.hepta",
    "examples/hia_bootstrap/darwin_leaf_process_owner.hepta",
    "examples/hia_bootstrap/darwin_leaf_process_owner_packer.hepta",
    "examples/hia_bootstrap/darwin_macho_current.hepta",
    "examples/hia_bootstrap/darwin_macho_entry_executable.hepta",
    "examples/hia_bootstrap/darwin_macho_scalar_object.hepta",
    "examples/hia_bootstrap/flat_cli_aarch64_compact_packer.hepta",
    "examples/hia_bootstrap/flat_cli_aarch64_host4_packer.hepta",
    "examples/hia_bootstrap/selfhost_aarch64.hepta",
    "examples/hia_bootstrap/selfhost_aarch64_compact.hepta",
    "examples/hia_bootstrap/selfhost_aarch64_darwin_compact.hepta",
    "examples/hia_bootstrap/selfhost_aarch64_host4.hepta",
    "examples/hia_bootstrap/selfhost_aarch64_ios_macho.hepta",
    "examples/hia_bootstrap/selfhost_aarch64_macos_macho.hepta",
    "tests/hia_aarch64_codegen_abi_caller.S",
    "tests/hia_aarch64_compact_finite_entry.S",
})
# These exact archived development implementations are outside this cold
# target. Inclusion binds their bytes and Git identity, never their execution.
# They cannot become inputs of a native package builder through this receipt.
DEVELOPMENT_PACKAGE_SOURCES = frozenset({
    # Explicit primitive frontend components are archived development sources.
    # The default public native owner uses its separate admitted 1934-source domain.
    "examples/hia_bootstrap/core_primitive_json_cli_packer.hepta",
    "examples/hia_bootstrap/core_primitive_json_frontend.hepta",
    "examples/hia_bootstrap/cold_qualification_codec.hepta",
    "examples/hia_bootstrap/cold_report_admit.hepta",
    "examples/hia_bootstrap/multiversion_future_packer.hepta",
    "examples/hia_bootstrap/multiversion_intake_packer.hepta",
    "examples/hia_bootstrap/multiversion_measurement_packer.hepta",
    "examples/hia_bootstrap/multiversion_prepare_build_packer.hepta",
    "examples/hia_bootstrap/multiversion_prepare_owner_packer.hepta",
    "examples/hia_bootstrap/multiversion_prepare_proof_packer.hepta",
    "examples/hia_bootstrap/multiversion_probe_packer.hepta",
    "examples/hia_bootstrap/multiversion_retirement_packer.hepta",
    "examples/hia_bootstrap/multiversion_runtime_generation_packer.hepta",
    "examples/hia_bootstrap/multiversion_runtime_handles_packer.hepta",
    "examples/hia_bootstrap/multiversion_runtime_identity_packer.hepta",
    "examples/hia_bootstrap/multiversion_runtime_numbers_packer.hepta",
    "tests/fixtures/hia_kernel_frame_boot.S",
    "tests/fixtures/hia_kernel_invlpg_qemu_boot.S",
    "tests/fixtures/hia_kernel_iretq_user_boot.S",
    "tests/fixtures/hia_kernel_irq_boot.S",
    "tests/fixtures/hia_kernel_tr_qemu_boot.S",
    "tests/x86_privileged_qemu/boot.S",
    "tools/hia_cell_bridge_entry.S",
    "tools/hia_core_unpack_transaction.S",
    "examples/hia_bootstrap/selfhost_borrowed_adapter.hepta",
    "examples/hia_bootstrap/selfhost_borrowed_packer.hepta",
    "examples/hia_bootstrap/selfhost_borrowed_projector.hepta",
    "tools/hia_selfhost_borrowed_coordinator.S",
})
PACKAGE_SOURCE_SUFFIXES = SOURCE_SUFFIXES | {".hia"}



def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _development_physical_sources(root, captured, names):
    """Read every declared development file and retain physical boundary identity."""
    states = {}

    def retain(path, label, directory):
        info = path.lstat()
        if directory:
            _require(stat.S_ISDIR(info.st_mode),
                     "development package parent is not a physical directory: " + label)
        else:
            _require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                     and stat.S_IMODE(info.st_mode) in (0o644, 0o755),
                     "development package source has noncanonical mode or links: " + label)
        value = (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
                 info.st_size, info.st_mtime_ns, info.st_ctime_ns)
        _require(states.setdefault(label, value) == value,
                 "development package path changed during capture: " + label)

    try:
        for name in sorted(names):
            path = root
            retain(path, "directory:", True)
            parts = _name(name).split("/")
            for part in parts[:-1]:
                path = path / part
                retain(path, "directory:" + path.relative_to(root).as_posix(), True)
            path = path / parts[-1]
            retain(path, "file:" + name, False)
            _require(_regular(path, 64 << 20, allow_empty=True) == captured[name],
                     "development package bytes differ from capture: " + name)
            retain(path, "file:" + name, False)
    except OSError as exc:
        raise ValueError("development package source is missing or redirected") from exc
    return states


def _inventory(root, *, native_sources=None):
    """Use the committed package declaration and complete tracked Python domain."""
    manifest = _regular(root / MANIFEST, 16 << 20)
    names = {"setup.py", "pyproject.toml", MANIFEST}
    for line in manifest.decode("utf-8").splitlines():
        if line.startswith("include "):
            names.add(_name(line.removeprefix("include ")))
        elif line.strip() and not line.startswith("#"):
            raise ValueError("native package requires the explicit source manifest")
    tracked = _git(root, "ls-files", "-z", "--", "hepta", "tools").split(b"\0")
    host = {name.decode("ascii") for name in tracked if name.endswith(b".py")}
    _require(host and all(_name(name) == name for name in host),
             "native package has no complete tracked implementation inventory")
    names.update(name for name in host if name.startswith("hepta/"))
    execution = names | host
    if native_sources is not None:
        _require(type(native_sources) is dict and native_sources,
                 "package builder requires the complete admitted native inventory")
        execution.update(_name(name) for name in native_sources)
        execution.update(_name(name) for name in HOST_BUILD_INPUTS)
    captured = {
        name: _regular(root / name, 64 << 20, allow_empty=True)
        for name in sorted(execution)
    }
    _require(captured[MANIFEST] == manifest, "package manifest changed during capture")
    return tuple(sorted(names)), captured


def _loaded_sources(root, captured):
    """Bind tools/hepta namespaces and aliases to their actual captured root."""
    for module_name, module in tuple(sys.modules.items()):
        implementation = (module_name in ("tools", "hepta")
                          or module_name.startswith(("tools.", "hepta.")))
        location = getattr(module, "__file__", None)
        if not location:
            if implementation:
                paths = tuple(getattr(module, "__path__", ()))
                expected = root.joinpath(*module_name.split("."))
                _require(paths and all(Path(path).absolute() == expected
                         and Path(path).resolve(strict=True) == expected for path in paths),
                         "package implementation namespace escaped its source root: " + module_name)
            continue
        path = Path(location).absolute()
        if implementation:
            _require(path.suffix == ".py" and path.is_relative_to(root)
                     and path.resolve(strict=True) == path,
                     "package implementation module escaped its source root: " + module_name)
        if path.suffix != ".py" or not path.is_relative_to(root):
            continue
        relative = path.relative_to(root).as_posix()
        if relative.startswith(("tools/", "hepta/")):
            _require(relative in captured
                     and _regular(path, 64 << 20, allow_empty=True) == captured[relative],
                     "package implementation module is not captured: " + relative)
        else:
            _require(not implementation, "package module has a foreign implementation role")


def capture_package_custody(compiler_bytes, cold_bytes, sources, captured,
                            package_names, *, root, cold_source_head):
    """Recompute custody after independent native admission, without changing it."""
    from tools.hia_native_cold_admission import SCHEMA as COLD_SCHEMA, read_json

    root = Path(root).absolute()
    _require(type(captured) is dict and captured and type(sources) is dict
             and type(package_names) is tuple and package_names
             and package_names == tuple(sorted(set(package_names)))
             and set(package_names) <= set(captured),
             "native package input inventory is incomplete")
    _require(type(cold_source_head) is str and len(cold_source_head) == 40
             and all(c in "0123456789abcdef" for c in cold_source_head),
             "native package requires the original cold source commit")
    report = read_json(cold_bytes)
    _require(type(report) is dict and report.get("schema") == COLD_SCHEMA
             and report.get("source_manifest") == sources
             and type(compiler_bytes) is bytes
             and report.get("generation_sha256") == [sha256(compiler_bytes).hexdigest()] * 3,
             "package native inputs differ from independent cold admission")
    optional = set(captured) & OPTIONAL_TARGET_SOURCES - set(sources)
    if optional:
        manifest = captured.get(MANIFEST)
        _require(type(manifest) is bytes and MANIFEST in package_names,
                 "optional target source requires the captured package manifest")
        lines = manifest.decode("utf-8").splitlines()
        for line in lines:
            if line.startswith("include "):
                _name(line.removeprefix("include "))
            elif line.strip() and not line.startswith("#"):
                raise ValueError("native package requires the explicit source manifest")
        for name in sorted(optional):
            _require(name in package_names and lines.count("include " + name) == 1,
                     "optional target source is not an exact declared package member: " + name)
    development = set(captured) & DEVELOPMENT_PACKAGE_SOURCES - set(sources)
    if development:
        manifest = captured.get(MANIFEST)
        _require(type(manifest) is bytes and MANIFEST in package_names,
                 "development source requires the captured package manifest")
        lines = manifest.decode("utf-8").splitlines()
        for line in lines:
            if line.startswith("include "):
                _name(line.removeprefix("include "))
            elif line.strip() and not line.startswith("#"):
                raise ValueError("native package requires the explicit source manifest")
        for name in sorted(development):
            _require(name in package_names and lines.count("include " + name) == 1,
                     "development source is not an exact declared package member: " + name)
    for name, raw in captured.items():
        _name(name)
        _require(type(raw) is bytes, "package input must be immutable bytes: " + name)
        if name in sources:
            _require(sha256(raw).hexdigest() == sources[name],
                     "package native source differs from the original cold: " + name)
        else:
            _require(Path(name).suffix not in PACKAGE_SOURCE_SUFFIXES
                     or name in HOST_TRANSPORT_INCLUDES or name in optional
                     or name in development,
                     "package HIA implementation is absent from native authority: " + name)
    physical = _development_physical_sources(root, captured, development)
    head, tree, entries = _git_inputs(root, captured)
    _require(_development_physical_sources(root, captured, development) == physical,
             "complete development package source changed during Git custody")
    return {
        "schema": SCHEMA,
        "cold_source_head": cold_source_head,
        "host_source_head": head,
        "host_source_tree": tree,
        "compiler_sha256": sha256(compiler_bytes).hexdigest(),
        "cold_report_sha256": sha256(cold_bytes).hexdigest(),
        "native_source_manifest_sha256": sha256(_canonical(sources)).hexdigest(),
        "package_names": list(package_names),
        "native_inputs": {n: entries[n] for n in sorted(captured) if n in sources},
        "optional_target_package_inputs": {
            n: entries[n] for n in sorted(optional)},
        "development_package_inputs": {
            n: entries[n] for n in sorted(development)},
        "host_package_and_authoring_inputs": {
            n: entries[n] for n in sorted(captured)
            if n not in sources and n not in optional and n not in development},
        "development_package_is_native_qualified": False,
        "optional_target_package_is_native_qualified": False,
        "host_package_is_native_qualified": False,
        "whole_native_delivery_qualified": False,
    }


class NativePackageSourceCustody:
    """A live binding to physical B1/B2/B3, complete source inputs and Git objects."""

    def __init__(self, root, compiler, cold_report, *, sources, generation_index=None):
        self.root = Path(root).absolute()
        _require(self.root == ROOT and self.root == self.root.resolve(strict=True)
                 and SELF == self.root / "tools/hia_native_package_custody.py",
                 "package custody must execute from its selected physical source root")
        self._cold = read_cold_build_inputs(cold_report, generation_index=generation_index)
        _require(self._cold.native is True and self._cold.sources == sources,
                 "package custody requires the complete native source domain")
        self._compiler = Path(compiler).absolute()
        self._compiler_bytes = _regular(self._compiler, 1 << 20)
        _require(self._compiler_bytes == self._cold.compiler_bytes,
                 "package compiler differs from actual cold B3")
        self._names, self._captured = _inventory(self.root, native_sources=self._cold.sources)
        _require(self._captured.get("tools/hia_native_package_custody.py") == SELF_BYTES,
                 "package custody differs from its executed source")
        _loaded_sources(self.root, self._captured)
        from tools.hia_native_package_imports import require_context
        self._execution = require_context(self.root, self._captured)
        self._receipt = self._capture()
        self._receipt_bytes = _canonical(self._receipt)
        self.verify_unchanged()

    def _capture(self):
        value = capture_package_custody(
            self._compiler_bytes, self._cold.report_bytes, self._cold.sources,
            self._captured, self._names, root=self.root,
            cold_source_head=self._cold.source_head)
        value["host_execution_source_custody"] = self._execution.receipt
        value["native_generation_location_index"] = {
            "path": str(self._cold.location_path),
            "bytes": len(self._cold.location_bytes),
            "sha256": sha256(self._cold.location_bytes).hexdigest(),
            "location_index_only": True,
        }
        value["actual_native_generations"] = [
            {"name": "B" + str(number), "path": str(path),
             "bytes": len(raw), "sha256": sha256(raw).hexdigest()}
            for number, (path, raw) in enumerate(self._cold.generations, 1)
        ]
        return value

    @property
    def receipt(self):
        return json.loads(self._receipt_bytes)

    @property
    def package_inputs(self):
        return {name: self._captured[name] for name in self._names}

    @property
    def package_sources(self):
        return {name: sha256(self._captured[name]).hexdigest() for name in self._names}

    def expected_authoring_source(self, relative):
        _name(relative)
        _require(relative not in self._cold.sources
                 and relative in self._captured and relative.endswith(".py"),
                 "requested host authoring source has no separate package custody")
        return self._captured[relative]

    def verify_context(self, root, compiler_bytes, cold_bytes, sources):
        _require(Path(root).absolute() == self.root
                 and compiler_bytes == self._compiler_bytes
                 and cold_bytes == self._cold.report_bytes
                 and sources == self._cold.sources,
                 "package custody belongs to another native construction")
        self.verify_unchanged()

    def verify_unchanged(self):
        self._cold.unchanged()
        _require(_regular(self._compiler, 1 << 20) == self._compiler_bytes,
                 "package compiler changed")
        names, captured = _inventory(self.root, native_sources=self._cold.sources)
        _require(names == self._names and captured == self._captured,
                 "complete package source inventory changed")
        _loaded_sources(self.root, self._captured)
        self._execution.verify(self._captured)
        _require(_canonical(self._capture()) == self._receipt_bytes,
                 "package Git/source custody changed")
        self._cold.unchanged()
        for name, raw in self._captured.items():
            _require(_regular(self.root / name, 64 << 20, allow_empty=True) == raw,
                     "package source changed at publication: " + name)
        _require(_regular(SELF, 64 << 20) == SELF_BYTES,
                 "executed package custody changed at publication")


def verify_package_build_inputs(custody, *, root, compiler_bytes, cold_bytes,
                                sources, captured):
    """Admit a builder's inputs through the exact live package source binding.

    The native report remains the complete original native map.  A Python
    author is accepted only as an already captured Git and execution input of
    this same package construction; it never joins native cold authority.
    """
    _require(type(custody) is NativePackageSourceCustody,
             "builder requires the exact native package source custody")
    _require(type(captured) is dict and captured
             and all(type(name) is str and type(raw) is bytes
                     for name, raw in captured.items()),
             "package builder requires complete immutable captured inputs")
    custody.verify_context(root, compiler_bytes, cold_bytes, sources)
    for name, raw in captured.items():
        _name(name)
        _require(name in custody._captured and custody._captured[name] == raw,
                 "builder input differs from complete package custody: " + name)
        _require(name in sources or name not in OPTIONAL_TARGET_SOURCES,
                 "package-only target source is outside this native builder authority: " + name)
        _require(name in sources or name not in DEVELOPMENT_PACKAGE_SOURCES,
                 "package-only development source is outside this native builder authority: " + name)
        if name in sources:
            _require(sources[name] == sha256(raw).hexdigest(),
                     "builder native input differs from actual cold: " + name)
    return {
        "schema": "hepta.hia.native-package-builder-custody.v1",
        "package_input_custody_sha256": sha256(custody._receipt_bytes).hexdigest(),
        "cold_source_head": custody.receipt["cold_source_head"],
        "host_source_head": custody.receipt["host_source_head"],
        "host_source_tree": custody.receipt["host_source_tree"],
        "native_inputs": {name: sha256(raw).hexdigest()
                          for name, raw in sorted(captured.items()) if name in sources},
        "host_package_and_authoring_inputs": {
            name: sha256(raw).hexdigest()
            for name, raw in sorted(captured.items()) if name not in sources},
        "host_package_is_native_qualified": False,
        "whole_native_delivery_qualified": False,
    }
