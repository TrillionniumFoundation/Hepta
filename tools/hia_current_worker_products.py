"""Build current Worker prerequisites from captured sources and a cold-admitted B3.

Historical sources are explicit inputs. They are compiled afresh; no historical
ELF, compiler receipt, release qualification or installation receipt is accepted.
The current owned ABI has a separate name and never certifies the v95 guard.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import struct
import threading
import weakref
from dataclasses import dataclass

from .hia_current_worker_owned_abi import verify_current_entry, PROFILE as OWNED_PROFILE
from tools.build_hia_json_preflight import admit_cold_build
from tools.hia_native_adapter_binding import elf_header, read_adapter_binding, verify_adapter
from tools.build_hia_agent_batch_commit import verify_placement
from tools import qualify_hia_selfhost as compiler_api
from tools.qualify_hia_selfhost_cli import inspect_executable

MATERIAL_SCHEMA = "hepta.hia.current-native-worker-build-materials.v1"
BUILD_SCHEMA = "hepta.hia.current-native-worker-products.v1"
OWNED = (
    "examples/hia_bootstrap/owned_reference.hepta",
    "examples/hia_bootstrap/owned_reference_cli_packer.hepta",
    "tools/hia_owned_reference_syscalls.S",
)
READ_ENTRIES = ("read", "read-store", "cost", "read-external")
READ = tuple(
    name for role in READ_ENTRIES
    for name in (
        "examples/hia_bootstrap/worker_" + role.replace("-", "_") + "_flow.hepta",
        "examples/hia_bootstrap/worker_" + role.replace("-", "_") + "_flow_packer.hepta",
        "examples/hia_bootstrap/release_stage_read_adapters/" + role + ".S",
    )
) + ("examples/hia_bootstrap/worker_read_release_packer.hepta", "tools/hia_worker_read_entry.S")
ARTIFACT_CAPTURE = ("examples/hia_bootstrap/agent_artifact_capture.hepta",
    "examples/hia_bootstrap/agent_artifact_capture_packer.hepta",
    "tools/hia_agent_artifact_capture_start.S", "tools/hia_agent_artifact_capture_read.S")
ROLE_INPUTS = {"owned-reference": OWNED, "read-carrier": READ,
               "artifact-capture": ARTIFACT_CAPTURE}
MAX_SOURCE = 8 << 20

def require(condition, message):
    if not condition:
        raise ValueError(message)

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def physical(value):
    return {key: getattr(value, key) for key in (
        "st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
        "st_size", "st_mtime_ns", "st_ctime_ns")}

_INPUT_IDENTITY_FIELDS = (
    "st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
    "st_size", "st_mtime_ns", "st_ctime_ns",
)


@dataclass(frozen=True, slots=True, weakref_slot=True)
class _InputByteWitness:
    path: str
    identity: tuple
    raw: bytes


class _InputByteStore:
    """Share storage only after a complete fresh read or complete IPC transfer."""

    def __init__(self):
        self._pid = os.getpid()
        self._lock = threading.RLock()
        self._values = weakref.WeakValueDictionary()

    def after_fork(self):
        # A child receives no parent cache authority or possibly held lock.
        self.__init__()

    def remember(self, name, raw, metadata):
        require(type(name) is str and type(raw) is bytes
                and type(metadata) is dict
                and set(metadata) == set(_INPUT_IDENTITY_FIELDS)
                and all(type(metadata[key]) is int for key in _INPUT_IDENTITY_FIELDS),
                "complete immutable input bytes and physical identity required")
        if self._pid != os.getpid():
            self.after_fork()
        identity = tuple(metadata[key] for key in _INPUT_IDENTITY_FIELDS)
        key = (name, identity)
        with self._lock:
            previous = self._values.get(key)
            if (previous is not None and type(previous) is _InputByteWitness
                    and previous.path == name and previous.identity == identity
                    and type(previous.raw) is bytes and previous.raw == raw):
                return previous
            value = _InputByteWitness(name, identity, raw)
            self._values[key] = value
            return value


_INPUT_BYTES = _InputByteStore()
if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_INPUT_BYTES.after_fork)


class Inputs:
    def __init__(self):
        self.held = {}
        self._byte_witnesses = {}

    def __getstate__(self):
        # Every original held byte and metadata field still crosses IPC. The
        # weak storage index is local and carries no admission result.
        return {name: value for name, value in self.__dict__.items()
                if name != "_byte_witnesses"}

    def __setstate__(self, state):
        require(type(state) is dict and "_byte_witnesses" not in state
                and type(state.get("held")) is dict,
                "complete original input state required")
        self.__dict__.update(state)
        self._byte_witnesses = {}
        for name, entry in self.held.items():
            require(type(entry) is tuple and len(entry) == 2,
                    "complete original held input required")
            raw, metadata = entry
            witness = _INPUT_BYTES.remember(name, raw, metadata)
            self._byte_witnesses[name] = witness
            self.held[name] = (witness.raw, metadata)

    def read(self, path, *, expected=None, limit=MAX_SOURCE):
        path = Path(path)
        before = path.lstat()
        require(path.is_absolute() and path.resolve(strict=True) == path
                and stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and 0 <= before.st_size <= limit, "bounded canonical input required")
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            require(physical(os.fstat(fd)) == physical(before), "opened input differs")
            parts, size = [], 0
            while True:
                part = os.read(fd, 1 << 20)
                if not part:
                    break
                parts.append(part); size += len(part)
                require(size <= limit, "input grew beyond its bound")
            raw = b"".join(parts)
            require(physical(os.fstat(fd)) == physical(path.lstat()) == physical(before)
                    and len(raw) == before.st_size, "input changed while held")
        finally:
            os.close(fd)
        if expected is not None:
            require(type(expected) is dict and type(expected.get("bytes")) is int
                    and expected["bytes"] == len(raw) and expected.get("sha256") == digest(raw),
                    "captured input does not match its explicit pin")
        previous = self.held.setdefault(str(path), (raw, physical(before)))
        require(previous == (raw, physical(before)), "held input changed")
        # The original complete read, explicit pin and held-identity checks
        # above always run. Only exact immutable storage can now be shared.
        witness = _INPUT_BYTES.remember(str(path), raw, previous[1])
        self._byte_witnesses[str(path)] = witness
        self.held[str(path)] = (witness.raw, previous[1])
        return witness.raw

    def close(self):
        failures = []
        for path, (raw, metadata) in tuple(self.held.items()):
            try:
                require(self.read(path) == raw and physical(Path(path).lstat()) == metadata,
                        "input changed before publication")
            except BaseException as error:
                failures.append({"path": path, "error": repr(error)})
        if failures:
            raise ValueError({"input_closure": failures})

class Outputs:
    """Keep each published file open until every role and input has closed."""
    def __init__(self):
        self.held = {}
        self.before = {}
        self.after = {}

    def retain(self, path, fd, raw, mode):
        path = Path(path)
        before = physical(os.fstat(fd))
        require(str(path) not in self.held and path.is_absolute()
                and path.resolve(strict=True) == path
                and before == physical(path.lstat())
                and stat.S_ISREG(before["st_mode"]) and before["st_nlink"] == 1
                and stat.S_IMODE(before["st_mode"]) == mode
                and before["st_size"] == len(raw), "published product identity or mode differs")
        held_fd = os.dup(fd)
        try:
            require(physical(os.fstat(held_fd)) == before,
                    "published product changed during custody")
            record = {"path": str(path), "bytes": len(raw), "sha256": digest(raw),
                      "mode": mode, "physical": before}
            self.held[str(path)] = (held_fd, raw, before, mode)
            self.before[str(path)] = record
        except BaseException:
            os.close(held_fd)
            raise
        return record

    def close(self):
        failures = []
        for name, (fd, raw, before, mode) in tuple(self.held.items()):
            path = Path(name)
            try:
                require(path.resolve(strict=True) == path
                        and physical(os.fstat(fd)) == physical(path.lstat()) == before
                        and stat.S_IMODE(os.fstat(fd).st_mode) == mode,
                        "published product identity or mode changed")
                pieces, offset = [], 0
                while True:
                    part = os.pread(fd, min(1 << 20, len(raw) - offset + 1), offset)
                    if not part:
                        break
                    pieces.append(part)
                    offset += len(part)
                    require(offset <= len(raw), "published product grew")
                actual = b"".join(pieces)
                require(actual == raw and len(actual) == before["st_size"]
                        and physical(os.fstat(fd)) == physical(path.lstat()) == before,
                        "published product bytes or identity changed")
                self.after[name] = {"path": name, "bytes": len(actual),
                    "sha256": digest(actual), "mode": mode, "physical": before}
            except BaseException as error:
                failures.append({"path": name, "error": repr(error)})
            finally:
                try:
                    os.close(fd)
                except BaseException as error:
                    failures.append({"path": name, "error": repr(error)})
                del self.held[name]
        if failures:
            raise ValueError({"output_closure": failures})
        require(self.after == self.before, "published output set did not close")
        return dict(self.after)

def write_new(path, raw, mode=0o400, *, outputs=None):
    path = Path(path)
    access = os.O_RDWR if outputs is not None else os.O_WRONLY
    fd = os.open(path, access | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, mode)
    try:
        view = memoryview(raw)
        while view:
            written = os.write(fd, view)
            require(written > 0, "short product write")
            view = view[written:]
        os.fsync(fd)
        if outputs is not None:
            return outputs.retain(path, fd, raw, mode)
    finally:
        os.close(fd)
    return {"path": str(path), "bytes": len(raw), "sha256": digest(raw)}

def json_new(path, value):
    return write_new(path, (json.dumps(value, sort_keys=True, indent=2) + "\n").encode())

def unique_object(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError("duplicate current Worker material field: " + name)
        result[name] = value
    return result

def reject_nonfinite(value):
    raise ValueError("non-finite current Worker material value: " + value)

def select_materials(raw, selected):
    require(type(selected) in (tuple, list) and 0 < len(selected) <= len(ROLE_INPUTS)
            and len(set(selected)) == len(selected)
            and all(type(role) is str and role in ROLE_INPUTS for role in selected),
            "explicit complete product role selection required")
    document = json.loads(raw, object_pairs_hook=unique_object,
                          parse_constant=reject_nonfinite)
    require(type(document) is dict and set(document) == {"schema", "sources"}
            and document["schema"] == MATERIAL_SCHEMA and type(document["sources"]) is dict,
            "closed current Worker materials manifest required")
    needed = {name for role in selected for name in ROLE_INPUTS[role]}
    require(set(document["sources"]) == needed, "missing or extra current Worker source material")
    for name, row in document["sources"].items():
        relative = PurePosixPath(name)
        require(not relative.is_absolute() and relative.as_posix() == name and ".." not in relative.parts
                and type(row) is dict and set(row) == {"path", "bytes", "sha256", "blob", "origin_commit"}
                and type(row["path"]) is str and type(row["bytes"]) is int and 0 < row["bytes"] <= MAX_SOURCE
                and all(type(row[key]) is str and len(row[key]) == length
                        and all(c in "0123456789abcdef" for c in row[key])
                        for key, length in (("sha256", 64), ("blob", 40), ("origin_commit", 40))),
                "invalid explicit source material identity")
    return document["sources"]

class NativeBuild:
    def __init__(self, output, compiler, compiler_bytes, sources, report):
        self.output, self.compiler = output, compiler
        self.compiler_bytes, self.sources, self.report = compiler_bytes, sources, report

    def compile(self, label, source, *, image=None, observe=False):
        selected = self.compiler if image is None else image
        invocation = {"label": label, "kind": "native-compile" if image is None else "native-pack",
                      "compiler_or_packer": str(selected), "input_sha256": digest(source),
                      "input_bytes": len(source), "completed": False}
        self.report["native_invocations"].append(invocation)
        try:
            image_path, receipt = compiler_api.compile_stage(
                self.output, label, selected, source, compiler_function_observation=observe)
        except BaseException as error:
            invocation["error"] = {"type": type(error).__name__, "message": str(error)}
            original = self.output / (label + ".receipt.json")
            if original.is_file():
                try:
                    raw = Inputs().read(original, limit=1 << 20)
                    invocation["failed_receipt"] = json.loads(raw)
                    invocation["failed_receipt_sha256"] = digest(raw)
                except BaseException as observation_error:
                    invocation["receipt_observation_error"] = repr(observation_error)
            raise
        raw = image_path.read_bytes()
        require(digest(raw) == receipt["produced_sha256"], "native compilation output changed")
        invocation.update(completed=True, receipt=receipt)
        return image_path, raw, receipt

    def owned_reference(self):
        source, packer_source, adapter = (self.sources[name] for name in OWNED)
        image_path, image, receipt = self.compile("owned-application", source, observe=True)
        workspace = (self.output / "owned-application.compiler-workspace.bin").read_bytes()
        entry, admission = verify_current_entry(
            source, image, workspace, receipt["compiler_function_observation"], digest(self.compiler_bytes))
        binding = read_adapter_binding(packer_source, adapter, calls=2)
        packer_path, packer, packer_receipt = self.compile("owned-packer", packer_source)
        request = struct.pack("<8s2Q", b"HIAOPK01", len(image), entry) + image
        product_path, product, link = self.compile("owned-final", request, image=packer_path)
        verify_adapter(product, image, binding, entries=(0, entry))
        at = len(elf_header()) + binding[2][1]
        require(product[at - 6:at] == b"\xba" + struct.pack("<I", 0xc0000100) + b"\xe8",
                "original adapter budget immediate differs")
        require(image_path.read_bytes() == image and packer_path.read_bytes() == packer
                and product_path.read_bytes() == product, "owned build products changed")
        return product, {"profile": OWNED_PROFILE, "entry_admission": admission,
                         "executable": inspect_executable(product), "private_entry": entry,
                         "application_sha256": digest(image), "packer_sha256": digest(packer),
                         "adapter_source_sha256": digest(adapter), "native_compile": receipt,
                         "native_packer_compile": packer_receipt, "native_link": link}

    def artifact_capture(self):
        from tools import hia_current_worker_artifact_capture as capture
        policy, packer_source, start, reader = (self.sources[name] for name in capture.MATERIALS)
        adapter = capture.adapter_source(start, reader)
        binding = read_adapter_binding(packer_source, adapter, calls=1)
        code_path, code, compiled = self.compile("capture-application", policy)
        packer_path, packer, packed = self.compile("capture-packer", packer_source)
        result_path, result, linked = self.compile("capture-final", capture.pack_request(code), image=packer_path)
        executable = capture.verify_product(result, code, binding)
        require(code_path.read_bytes() == code and packer_path.read_bytes() == packer
                and result_path.read_bytes() == result,
                "capture application, packer or complete ELF changed")
        return result, {"profile": capture.PROFILE, "executable": executable,
            "transport": capture.source_identity(start, reader),
            "application_sha256": digest(code), "packer_sha256": digest(packer),
            "adapter_source_sha256": digest(adapter), "native_compile": compiled,
            "native_packer_compile": packed, "native_link": linked}

    def read_carrier(self):
        pieces, members = {}, {}
        header_size = len(elf_header())
        for role in READ_ENTRIES:
            stem = role.replace("-", "_")
            source_name = "examples/hia_bootstrap/worker_" + stem + "_flow.hepta"
            packer_name = "examples/hia_bootstrap/worker_" + stem + "_flow_packer.hepta"
            adapter_name = "examples/hia_bootstrap/release_stage_read_adapters/" + role + ".S"
            binding = read_adapter_binding(self.sources[packer_name], self.sources[adapter_name], calls=1)
            code_path, code, code_receipt = self.compile(role + "-application", self.sources[source_name])
            packer_path, packer, packer_receipt = self.compile(role + "-packer", self.sources[packer_name])
            request = struct.pack("<8sQ", b"HIADPK01", len(code)) + code
            member_path, member, link_receipt = self.compile(role + "-final", request, image=packer_path)
            verify_adapter(member, code, binding, entries=(0,))
            geometry = inspect_executable(member)
            require(geometry["entry"] == 0x400000 + header_size and not geometry["dynamic_loader"]
                    and code_path.read_bytes() == code and packer_path.read_bytes() == packer
                    and member_path.read_bytes() == member, "Read member or native placement changed")
            pieces[role] = member[header_size:]
            members[role] = {"sha256": digest(member), "bytes": len(member), "executable": geometry,
                             "policy_compilation": code_receipt, "packer_compilation": packer_receipt,
                             "native_link": link_receipt, "source": source_name, "packer_source": packer_name,
                             "adapter_source": adapter_name}
        final_source = self.sources["examples/hia_bootstrap/worker_read_release_packer.hepta"]
        final_adapter = self.sources["tools/hia_worker_read_entry.S"]
        binding = read_adapter_binding(final_source, final_adapter, calls=4)
        frame = b"HIARLF01" + struct.pack("<4Q", *(len(x) for x in pieces.values())) + b"".join(pieces.values())
        require(len(frame) <= 1 << 20, "complete Read carrier exceeds original native packer bound")
        packer_path, packer, compilation = self.compile("read-release-packer", final_source)
        product_path, product, link = self.compile("read-release-final", frame, image=packer_path)
        verify_placement(product, binding, pieces, instructions=(b"\xe9",) * 4)
        require(packer_path.read_bytes() == packer and product_path.read_bytes() == product,
                "Read final link changed before publication")
        return product, {"profile": "current-B3-read-carrier-v1", "members": members,
                         "native_packer_compile": compilation, "native_link": link,
                         "adapter_source_sha256": digest(final_adapter),
                         "executable": inspect_executable(product)}

def build(output, compiler, compiler_sha256, cold_report, cold_sha256,
          materials, materials_sha256, selected):
    """Create new products and a complete receipt, or retain an explicit failure."""
    output, compiler, cold_report, materials = map(Path, (output, compiler, cold_report, materials))
    require(output.is_absolute() and output.parent.resolve(strict=True) == output.parent
            and not output.exists(), "new private product directory required")
    output.mkdir(mode=0o700)
    require(stat.S_IMODE(output.stat().st_mode) == 0o700, "private product mode differs")
    inputs = Inputs()
    outputs = Outputs()
    report = {"schema": BUILD_SCHEMA, "status": "STARTED", "selected": list(selected),
              "native_invocations": [], "products": {}, "closure_errors": [],
              "historical_compiler_or_binary_consumed": False,
              "legacy_v95_guard_qualified": False, "worker_release_qualified": False,
              "worker_installation_qualified": False, "worker_request_qualified": False,
              "worker_recovery_qualified": False}
    primary = None
    try:
        seed = inputs.read(compiler, limit=1 << 20)
        cold = inputs.read(cold_report)
        raw_manifest = inputs.read(materials)
        require(digest(seed) == compiler_sha256 and digest(cold) == cold_sha256
                and digest(raw_manifest) == materials_sha256, "explicit build input pin differs")
        inventory = select_materials(raw_manifest, selected)
        admitted = admit_cold_build(seed, cold)
        root = compiler_api.ROOT
        cold_sources = {}
        for name, expected_hash in admitted.items():
            path = PurePosixPath(name)
            require(not path.is_absolute() and ".." not in path.parts and path.as_posix() == name,
                    "invalid admitted cold source path")
            raw = inputs.read(root / name)
            require(digest(raw) == expected_hash, "current cold source differs")
            cold_sources[name] = {"bytes": len(raw), "sha256": digest(raw)}
        import sys
        implementation_paths = (__file__, sys.modules[verify_current_entry.__module__].__file__)
        if "artifact-capture" in selected:
            from tools import hia_current_worker_artifact_capture as capture
            require(ARTIFACT_CAPTURE == capture.MATERIALS, "capture source role declaration differs")
            implementation_paths += (capture.__file__,)
        for module_path in implementation_paths:
            raw = inputs.read(Path(module_path))
            report.setdefault("builder_sources", {})[str(module_path)] = {"bytes": len(raw), "sha256": digest(raw)}
        sources = {}
        for name, row in inventory.items():
            raw = inputs.read(row["path"], expected=row)
            require(hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == row["blob"],
                    "source material Git blob differs")
            if (root / name).exists():
                require(inputs.read(root / name) == raw, "historical material may not shadow current Core source")
            sources[name] = raw
        report.update(compiler_sha256=digest(seed), cold_report_sha256=digest(cold),
                      current_cold_sources=cold_sources, material_manifest_sha256=digest(raw_manifest),
                      materials=inventory)
        native = NativeBuild(output, compiler, seed, sources, report)
        for role in selected:
            if role == "owned-reference":
                product, details = native.owned_reference()
            elif role == "read-carrier":
                product, details = native.read_carrier()
            else:
                require(role == "artifact-capture", "closed prerequisite role required")
                product, details = native.artifact_capture()
            filenames = {"owned-reference": "hia-owned-reference-wire-current-flat-v1",
                         "read-carrier": "hia-agent-read-carrier-current-B3-v1",
                         "artifact-capture": "hia-agent-artifact-capture-current-B3-v1"}
            filename = filenames[role]
            report["products"][role] = {"file": write_new(output / filename, product, 0o500, outputs=outputs), "build": details}
        require(compiler_api.source_manifest() == admitted, "complete compiler source set changed")
    except BaseException as error:
        primary = error
        report["error"] = {"type": type(error).__name__, "message": str(error)}
    finally:
        try:
            inputs.close()
        except BaseException as error:
            report["closure_errors"].append({"scope": "captured-inputs", "error": repr(error)})
        report["outputs_before"] = dict(outputs.before)
        report["outputs_closed"] = False
        try:
            report["outputs_after"] = outputs.close()
            report["outputs_closed"] = True
        except BaseException as error:
            report["outputs_after"] = dict(outputs.after)
            report["closure_errors"].append({"scope": "published-products", "error": repr(error)})
        report["status"] = "PASS_CURRENT_NATIVE_PRODUCTS" if primary is None and not report["closure_errors"] else "FAIL"
        report["complete"] = report["status"] == "PASS_CURRENT_NATIVE_PRODUCTS"
        report["native_invocations_started"] = len(report["native_invocations"])
        report["native_invocations_completed"] = sum(row["completed"] for row in report["native_invocations"])
        receipt = json_new(output / "BUILD.json", report)
    if report["status"] != "PASS_CURRENT_NATIVE_PRODUCTS":
        raise ValueError({"build_failed": receipt, "error": report.get("error"),
                          "closure_errors": report["closure_errors"]}) from primary
    return report, receipt
