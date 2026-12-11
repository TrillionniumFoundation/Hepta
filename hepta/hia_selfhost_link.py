"""Pinned GNU ld delivery of a bounded, pure scalar selfhost object.

The compiler owns the input object. This module never emits or rewrites machine
instructions and does not infer a correctness proof from repeatable linkage.
The selected linker image is sealed before execution; its dynamic loader and
shared-library dependencies remain trusted host components.
"""
from __future__ import annotations

from hashlib import sha256
import math
import os
from pathlib import Path
import re
import tempfile
import time

from .artifact_publication import publish_verified, verify_published, withdraw_own_link
from .elf_shared_abi import inspect_owned_shared_elf
from .hia_compiler_producer import exact_json
from .native_tool_identity import digest_executable
from .object_symbols import inspect_object_symbols


SHARED_SCALAR_LINK_V1 = "hepta.hia.agent.selfhost-shared-scalar.v1"
LINK_RECEIPT_SCHEMA = "hepta.hia.selfhost-shared-link.v1"
LINKER_FLAGS = ("-m", "elf_x86_64", "-shared", "-z", "defs", "-z", "noexecstack",
                "-z", "relro", "-z", "now", "--build-id=none", "--hash-style=both")
LINKER_ENVIRONMENT = {"PATH": os.defpath, "LC_ALL": "C", "LANG": "C"}
SCALAR_TYPES = frozenset({f"{kind}{width}" for kind in ("i", "u")
                          for width in (8, 16, 32, 64)}) | {"isize", "usize", "bool"}
PURE_OPERATIONS = frozenset({"const", "int.add.wrap", "int.sub.wrap", "int.mul.wrap",
    "bit.not", "bit.and", "bit.or", "bit.xor", "bool.not", "bool.and", "bool.or",
    "compare.eq", "compare.ne", "compare.lt", "compare.le", "compare.gt", "compare.ge",
    "select", "int.cast"})


def _reject(message, code="E_HIA_SELFHOST_SHARED_PROFILE"):
    from .hia_agent_store import reject
    reject(code, message, "codegen")


def admit_shared_scalar(program):
    """One effect-free, acyclic primitive v8 function, without hidden imports."""
    value = program.as_dict()
    if (program.structured_bytes is not None or value["schema"] != "hepta.hia.program.v8"
            or len(value["functions"]) != 1):
        _reject("shared selfhost delivery requires exactly one primitive v8 scalar function")
    function = value["functions"][0]
    if (program.scalar_entrypoints != frozenset({function["name"]})
            or function["effects"] or len(function["params"]) > 16
            or len(function["returns"]) != 1 or function["returns"][0] not in SCALAR_TYPES):
        _reject("shared selfhost delivery requires one pure scalar export and one scalar result")
    types = [param["type"] for param in function["params"]] + function["returns"]
    blocks = {block["id"]: block for block in function["blocks"]}
    for block in blocks.values():
        types.extend(param["type"] for param in block["params"])
        if block["term"]["op"] not in {"ret", "jump", "branch"}:
            _reject("shared scalar delivery does not admit trapping terminators")
        for operation in block["ops"]:
            types.extend(param["type"] for param in operation["out"])
            if (operation["op"] not in PURE_OPERATIONS or operation["op"] == "int.cast"
                    and operation["attrs"]["mode"] != "wrap"):
                _reject("operation lies outside pure scalar shared delivery: " + operation["op"])
    if any(kind not in SCALAR_TYPES for kind in types):
        _reject("resource and unit values lie outside pure scalar shared delivery")
    active, complete = set(), set()
    for name in blocks:
        pending = [(name, False)]
        while pending:
            current, finishing = pending.pop()
            if finishing:
                active.remove(current)
                complete.add(current)
                continue
            if current in complete:
                continue
            if current in active:
                _reject("loops lie outside pure scalar shared delivery")
            active.add(current)
            pending.append((current, True))
            term = blocks[current]["term"]
            children = ([term["target"]] if term["op"] == "jump" else
                        [term["then"]["target"], term["else"]["target"]] if term["op"] == "branch" else [])
            pending.extend((child, False) for child in reversed(children))
    return (function["name"],)


class PinnedScalarLinker:
    """An administrator's exact GNU ld image, version, emulation and flags."""
    def __init__(self, path, expected_sha256):
        from .hia_program_selfhost import _require_host
        from .hia_program_native import _read_artifact
        _require_host()
        if (type(expected_sha256) is not str or re.fullmatch("[0-9a-f]{64}", expected_sha256) is None
                or not Path(path).is_absolute()):
            _reject("shared linker requires an absolute administrator path and exact SHA256", "E_HIA_SELFHOST_LINKER_PIN")
        self.path = Path(path).resolve(strict=True)
        self.sha256 = expected_sha256
        self.raw = _read_artifact(self.path)
        if sha256(self.raw).hexdigest() != self.sha256 or self.raw[:4] != b"\x7fELF":
            _reject("shared linker differs from its pinned native ELF image", "E_HIA_SELFHOST_LINKER_PIN")
        self.check()
        commands = []
        result = self._invoke(["--version"], commands, timeout=10)
        self.check()
        if result.returncode != 0 or not result.stdout.startswith("GNU ld ") or result.stderr:
            _reject("shared delivery requires the pinned real GNU ld", "E_HIA_SELFHOST_LINKER")
        self.version = result.stdout.splitlines()[0]
        self.version_bytes = result.raw_stdout
        self.version_capture = commands[0]

    def check(self):
        if not os.access(self.path, os.X_OK) or digest_executable(self.path) != self.sha256:
            _reject("shared linker differs from its administrator pin", "E_HIA_SELFHOST_LINKER_PIN")

    def _invoke(self, arguments, commands, *, timeout):
        from .hia_program_native import _run_logged
        from .hia_program_selfhost import _sealed_executable
        fd, seals = _sealed_executable(self.raw)
        executable = "/proc/" + str(os.getpid()) + "/fd/" + str(fd)
        try:
            result = _run_logged([executable, *arguments], command_log=commands,
                parent_death_guard=True, timeout=timeout, stdout_limit=65536,
                stderr_limit=1048576, env=LINKER_ENVIRONMENT)
            commands[-1]["selected_tool_argv"] = [str(self.path), *arguments]
            commands[-1]["executable_image"] = {"execution": "sealed-parent-memfd-exec-v1",
                "sha256": self.sha256, "bytes": len(self.raw), "seals": seals,
                "owner_pid": str(os.getpid()), "path": executable}
            return result
        finally:
            os.close(fd)

    def description(self):
        self.check()
        return {"profile": SHARED_SCALAR_LINK_V1, "path": str(self.path), "sha256": self.sha256,
                "version": self.version, "emulation": "elf_x86_64", "flags": list(LINKER_FLAGS),
                "version_output_sha256": sha256(self.version_bytes).hexdigest(),
                "execution": "sealed-parent-memfd-exec-v1", "executable_bytes": len(self.raw),
                "environment": dict(LINKER_ENVIRONMENT),
                "trusted_dependencies": "host dynamic loader and GNU ld shared-library dependencies",
                "role": "link_selfhost_object_only", "runtime_imports": [],
                "evaluation_enabled": False, "adoption_enabled": False, "rollback_enabled": False}

    def link(self, program, object_bytes, producer_receipt, output, *, timeout_seconds):
        from .hia_program_native import _read_artifact
        from .hia_program_selfhost import _OutputDirectory, _path, MAX_OBJECT_BYTES
        if (type(timeout_seconds) not in (int, float) or not math.isfinite(timeout_seconds)
                or not 0 < timeout_seconds <= 3600):
            _reject("shared linkage requires one finite remaining deadline", "E_HIA_SELFHOST_TIMEOUT")
        deadline = time.monotonic() + timeout_seconds

        def remaining():
            value = deadline - time.monotonic()
            if value <= 0:
                _reject("shared linkage exhausted its original deadline", "E_HIA_SELFHOST_TIMEOUT")
            return value

        exports = admit_shared_scalar(program)
        if type(object_bytes) is not bytes or not 0 < len(object_bytes) <= MAX_OBJECT_BYTES:
            _reject("shared linker requires the complete bounded selfhost object")
        object_sha256 = sha256(object_bytes).hexdigest()
        binding = {"kind": "object", "core_sha256": program.sha256, "input_sha256": program.input_sha256,
                   "object_sha256": object_sha256, "artifact_sha256": object_sha256,
                   "artifact_bytes": len(object_bytes), "exports": list(exports)}
        if (type(producer_receipt) is not dict
                or any(not exact_json(producer_receipt.get(key), value) for key, value in binding.items())):
            _reject("linker input differs from its retained compiler receipt", "E_HIA_RECEIPT_BINDING")
        symbols = inspect_object_symbols(object_bytes, "ELF64", 62)
        if symbols["defined"] != frozenset(exports) or symbols["undefined"]:
            _reject("pure scalar shared delivery admits exactly one export and no runtime imports")
        destination = _path(output)
        if destination.exists() or destination.is_symlink() or not destination.parent.is_dir():
            _reject("shared output must be a new path in an existing directory")
        directory = _OutputDirectory(destination.parent)
        commands = []
        try:
            identity = self.description()
            remaining()
            with tempfile.TemporaryDirectory(prefix=".hia-selfhost-link-", dir=directory.anchor) as temporary:
                obj, artifact = Path(temporary) / "program.o", Path(temporary) / "program.so"
                with obj.open("xb") as stream:
                    stream.write(object_bytes)
                directory.check()
                linked = self._invoke([*LINKER_FLAGS, str(obj), "-o", str(artifact)], commands,
                                      timeout=remaining())
                remaining()
                if linked.returncode != 0 or linked.stdout or linked.stderr:
                    _reject("pinned GNU ld did not complete cleanly", "E_HIA_SELFHOST_LINKER")
                if _read_artifact(obj) != object_bytes:
                    _reject("selfhost object changed during linkage", "E_HIA_RECEIPT_BINDING")
                data = _read_artifact(artifact)
                inventory = inspect_owned_shared_elf(data, exports)
                if inventory["unresolved_imports"]:
                    _reject("shared result introduced runtime imports")
                if self.description() != identity:
                    _reject("linker identity changed during delivery", "E_HIA_SELFHOST_LINKER_PIN")
                directory.check()
                remaining()
                captured_destination = directory.anchor / destination.name
                publication = publish_verified(artifact, captured_destination, data)
                try:
                    self.check()
                    directory.check()
                    verify_published(artifact, destination, data)
                    remaining()
                except BaseException:
                    withdraw_own_link(artifact, captured_destination)
                    raise
        finally:
            directory.close()
        return {"schema": LINK_RECEIPT_SCHEMA, "delivery_profile": SHARED_SCALAR_LINK_V1,
                "kind": "shared", "core_sha256": program.sha256, "input_sha256": program.input_sha256,
                "object_sha256": object_sha256, "object_bytes": len(object_bytes),
                "artifact_sha256": publication["sha256"], "artifact_bytes": publication["bytes"],
                "exports": list(exports), "linker": identity, "linker_version_capture": self.version_capture,
                "commands": commands, "binary_inventory": inventory, "deadline_met": True,
                "claims": {"selfhost_object_linked": True, "python_emitter_used": False,
                    "external_linker_used": True, "external_assembler_used": False,
                    "generated_program_executed": False, "independent_refinement_proved": False,
                    "evaluation_enabled": False, "adoption_enabled": False, "rollback_enabled": False}}

    def check_receipt(self, receipt, program, object_bytes, final_bytes):
        exports = admit_shared_scalar(program)
        expected = {"schema": LINK_RECEIPT_SCHEMA, "delivery_profile": SHARED_SCALAR_LINK_V1,
            "kind": "shared", "core_sha256": program.sha256, "input_sha256": program.input_sha256,
            "object_sha256": sha256(object_bytes).hexdigest(), "object_bytes": len(object_bytes),
            "artifact_sha256": sha256(final_bytes).hexdigest(), "artifact_bytes": len(final_bytes),
            "exports": list(exports), "linker": self.description(), "deadline_met": True,
            "binary_inventory": inspect_owned_shared_elf(final_bytes, exports),
            "claims": {"selfhost_object_linked": True, "python_emitter_used": False,
                "external_linker_used": True, "external_assembler_used": False,
                "generated_program_executed": False, "independent_refinement_proved": False,
                "evaluation_enabled": False, "adoption_enabled": False, "rollback_enabled": False}}
        if (type(receipt) is not dict
                or set(receipt) != set(expected) | {"commands", "linker_version_capture"}
                or any(not exact_json(receipt.get(key), value) for key, value in expected.items())):
            _reject("shared link receipt differs from the retained object and final bytes", "E_HIA_RECEIPT_BINDING")
        commands = receipt.get("commands")
        if type(commands) is not list or len(commands) != 1:
            _reject("shared link receipt lacks its completed owned command", "E_HIA_RECEIPT_BINDING")
        command = commands[0]
        argv = command.get("selected_tool_argv") if type(command) is dict else None
        if (type(argv) is not list or len(argv) != len(LINKER_FLAGS) + 4
                or argv[:len(LINKER_FLAGS) + 1] != [str(self.path), *LINKER_FLAGS]
                or any(type(arg) is not str for arg in argv)
                or argv[-2] != "-o" or Path(argv[-3]).name != "program.o"
                or Path(argv[-1]).name != "program.so"
                or Path(argv[-3]).parent != Path(argv[-1]).parent):
            _reject("shared link command differs from the fixed pinned linkage", "E_HIA_RECEIPT_BINDING")
        self._check_capture(command, argv, b"")
        self._check_capture(receipt.get("linker_version_capture"),
                            [str(self.path), "--version"], self.version_bytes)

    def _check_capture(self, command, selected, stdout):
        from .hia_program_selfhost import REQUIRED_SEALS
        completion = {"selected_tool_argv": selected, "status": "completed", "returncode": 0,
                      "stdout_hex": stdout.hex(), "stdout_total_bytes": len(stdout), "stdout_complete": True,
                      "stderr_hex": "", "stderr_total_bytes": 0, "stderr_complete": True}
        if (type(command) is not dict
                or any(not exact_json(command.get(key), value) for key, value in completion.items())):
            _reject("shared link receipt lacks its complete owned command capture", "E_HIA_RECEIPT_BINDING")
        image = command.get("executable_image")
        if type(image) is not dict:
            _reject("shared link command lacks its sealed executable image", "E_HIA_RECEIPT_BINDING")
        owner, path = image.get("owner_pid"), image.get("path")
        if (type(owner) is not str or re.fullmatch("[1-9][0-9]*", owner) is None
                or type(path) is not str or re.fullmatch("/proc/" + owner + "/fd/[0-9]+", path) is None
                or not exact_json(image, {"execution": "sealed-parent-memfd-exec-v1",
                    "sha256": self.sha256, "bytes": len(self.raw), "seals": REQUIRED_SEALS,
                    "owner_pid": owner, "path": path})
                or command.get("argv") != [path, *selected[1:]]):
            _reject("shared link command differs from its sealed executable identity", "E_HIA_RECEIPT_BINDING")
        guard = command.get("process_guard")
        if (type(guard) is not dict or guard.get("profile") != "linux-pdeathsig-sigkill-exec-v1"
                or guard.get("module") != "hepta.hia_agent_exec"
                or guard.get("sha256") != sha256(Path(__file__).with_name("hia_agent_exec.py").read_bytes()).hexdigest()):
            _reject("shared link command lacks its source-bound process owner", "E_HIA_RECEIPT_BINDING")
        captured = guard.get("capture_argv")
        if (type(captured) is not list or len(captured) != len(selected) + 7
                or any(type(arg) is not str for arg in captured)
                or not Path(captured[0]).is_absolute()
                or captured[1:6] != ["-B", "-E", "-s", "-m", "hepta.hia_agent_exec"]
                or captured[6] != owner or captured[7:] != command["argv"]):
            _reject("shared link capture does not own the recorded command", "E_HIA_RECEIPT_BINDING")
