"""Owned production goal proof using CNF bytes from one admitted native package.

This component extracts the unchanged borrowed-buffer image from the actual
package ELF only after reconstructing its complete original native-filter
envelope. It does not compile a new image, borrow a component image, modify the
installed wheel, or authorize deployment. The fixed original 5 s/4096/1024
proof policy runs inside the already fixed production-cell deadline.
"""
from __future__ import annotations

import copy
from hashlib import sha1, sha256
import importlib
from importlib.machinery import PathFinder
from importlib.util import module_from_spec
import json
import os
from pathlib import Path, PurePosixPath
import re
import resource
import stat
import struct
import sys
import threading
import time
import types

RUNTIME = "f6bfebbd3d69686d44c6914d5bf6587f66bb1369"
RUNTIME_TREE = "d7609b2323df06536f2a377127a91d26f5180ec3"
HEPTA = "411a4d71180e28af61da57d07e668673f335c651"
HEPTA_TREE = "0d027632a4f016272a422d98f392b1a02e9f54bf"
CNF_SOURCE = "examples/hia_bootstrap/cnf.hepta"
PACKER_SOURCE = "examples/hia_bootstrap/native_filter_packer.hepta"
TEMPLATE_SOURCE = "tools/generate_hia_native_filter.py"
CNF_MEMBER = "hia-proof-cnf"
BUILD_MEMBER = "hia-native-proof-build.json"
SELECTOR = "HEPTA_HIA_CNF_MANIFEST"
MAX_PROGRAM_BYTES = 8 << 20
MAX_PACKET_BYTES = MAX_PROGRAM_BYTES + 128
MAX_IMAGE_BYTES = 16 << 20
MAX_REPORT_BYTES = 64 << 20
MAX_DESCRIPTOR_BYTES = 16 << 20
MAX_CELL_NS = 180_000_000_000
MEMORY_BYTES = 536870912
POLICY = {"schema": "hepta.hia.optimization-policy.v1",
          "target": "x86_64-unknown-linux-gnu", "timeout_ms": 5000,
          "max_scalar_operations": 4096, "max_obligations": 1024,
          "preconditions": []}


def require(condition, message):
    if not condition:
        raise ValueError("production native goal: " + message)


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def strict_json(raw):
    def unique(pairs):
        out = {}
        for key, value in pairs:
            require(key not in out, "duplicate JSON object key")
            out[key] = value
        return out
    def nonfinite(value):
        raise ValueError("production native goal: nonfinite JSON number " + value)
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=nonfinite)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def _digest(value):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _pin(value, maximum, *, allow_empty=False):
    require(type(value) is dict and set(value) == {"bytes", "sha256"}
            and type(value["bytes"]) is int
            and (0 if allow_empty else 1) <= value["bytes"] <= maximum
            and _digest(value["sha256"]), "invalid complete byte identity")
    return value


def _identity(info):
    return [info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns]


def _regular(path, maximum, mode=None):
    path = Path(path)
    require(path.is_absolute() and path.parent.resolve(strict=True) == path.parent,
            "input parent must be canonical")
    descriptor = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(descriptor)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and 0 <= before.st_size <= maximum,
                "input must be one bounded ordinary file")
        require(mode is None or stat.S_IMODE(before.st_mode) == mode, "input mode differs")
        parts, total = [], 0
        while total <= maximum:
            chunk = os.read(descriptor, min(1 << 20, maximum + 1 - total))
            if not chunk:
                break
            parts.append(chunk)
            total += len(chunk)
        raw = b"".join(parts)
        identity = _identity(before)
        require(len(raw) == before.st_size and len(raw) <= maximum
                and _identity(os.fstat(descriptor)) == identity
                and _identity(path.lstat()) == identity,
                "input changed while held open")
        return raw, identity
    finally:
        os.close(descriptor)


def _write(path, raw, mode=0o600):
    require(type(raw) is bytes, "new file requires exact bytes")
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC | os.O_NOFOLLOW, mode)
    try:
        os.fchmod(descriptor, mode)
        view = memoryview(raw)
        while view:
            count = os.write(descriptor, view)
            require(count > 0, "new file write made no progress")
            view = view[count:]
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    actual, identity = _regular(path, max(1, len(raw)), mode)
    require(actual == raw, "new file readback differs")
    return identity


def _save(path, value):
    return _write(path, encoded(value) + b"\n")


def _new_folder(path, excluded):
    path = Path(path).absolute()
    require(path.parent.resolve(strict=True) == path.parent and not path.exists()
            and not path.is_symlink()
            and all(path != old and old not in path.parents for old in excluded),
            "output must be new and outside admitted inputs")
    path.mkdir(mode=0o700)
    return path


def _relative(name):
    require(type(name) is str and name and "\\" not in name and "\0" not in name
            and not name.startswith("/") and PurePosixPath(name).as_posix() == name
            and all(part not in {"", ".", ".."} for part in name.split("/")),
            "invalid closed source member path")
    return name


def _checked_tree(root, inventory, deadline_ns=None):
    """Check the complete physical observer; no extra import/cache path is admitted."""
    require(type(inventory) is dict and inventory, "complete observer inventory required")
    directories = {""}
    for name in inventory:
        _relative(name)
        directories.update(parent.as_posix() for parent in PurePosixPath(name).parents
                           if parent.as_posix() != ".")
    actual_files, actual_directories = set(), {""}
    pending = [root]
    while pending:
        if deadline_ns is not None:
            _remaining(deadline_ns)
        directory = pending.pop()
        with os.scandir(directory) as items:
            for item in items:
                if deadline_ns is not None:
                    _remaining(deadline_ns)
                name = Path(item.path).relative_to(root).as_posix()
                info = item.stat(follow_symlinks=False)
                require(not stat.S_ISLNK(info.st_mode), "symbolic link in closed observer")
                if stat.S_ISDIR(info.st_mode):
                    require(name in directories, "extra directory in closed observer")
                    actual_directories.add(name)
                    pending.append(Path(item.path))
                else:
                    require(stat.S_ISREG(info.st_mode) and name in inventory,
                            "nonregular or extra closed observer member")
                    actual_files.add(name)
    require(actual_files == set(inventory) and actual_directories == directories,
            "closed observer contains missing or extra files/directories")
    for name, row in sorted(inventory.items()):
        if deadline_ns is not None:
            _remaining(deadline_ns)
        require(type(row) is dict and type(row.get("mode")) is int
                and row["mode"] in {0o400, 0o500, 0o600, 0o644, 0o755}
                and type(row.get("identity")) is list and len(row["identity"]) == 9
                and all(type(n) is int for n in row["identity"]),
                "observer member lacks its held physical identity")
        expected = _pin({key: row.get(key) for key in ("bytes", "sha256")}, 256 << 20, allow_empty=True)
        raw, identity = _regular(root / name, max(1, expected["bytes"]), row["mode"])
        require(pin(raw) == expected and identity == row["identity"], "observer source member changed: " + name)
        if "git_blob" in row:
            require(sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == row["git_blob"],
                    "observer source Git blob differs: " + name)
    return {"files": len(inventory), "inventory": pin(encoded(inventory)),
            "complete_physical_bytes_and_modes": True, "extra_import_paths_rejected": True}


def _observer_inventory(observer):
    require(observer.source_identity == {"commit": HEPTA, "tree": HEPTA_TREE},
            "source observer is not the frozen complete D411 source")
    maps = (observer.inventory, observer.resources, observer.native_members)
    require(all(type(value) is dict for value in maps)
            and [len(value) for value in maps] == [8995, 92, 8],
            "complete original source/resource/native observer domains required")
    result = {}
    for domain in maps:
        for name, row in domain.items():
            require(name not in result, "observer inventory domains overlap")
            result[name] = {key: copy.deepcopy(row[key]) for key in ("bytes", "sha256", "mode")}
            result[name]["identity"] = list(row["observer_identity"])
            if "git_blob" in row:
                result[name]["git_blob"] = row["git_blob"]
    return result


def _extract_cnf(binary, metadata, source, packer_source, original_template):
    """Strict inverse of the original default native-filter envelope, no ELF scan."""
    require(type(binary) is bytes and 1 <= len(binary) <= MAX_IMAGE_BYTES + 4096,
            "bounded actual package CNF ELF required")
    require(type(metadata) is dict and metadata.get("schema") ==
            "hepta.hia.current-proof-native-release.v1", "wrong native proof metadata schema")
    modules = metadata.get("modules")
    require(type(modules) is list and all(type(row) is dict for row in modules),
            "complete native module declarations required")
    selected = [row for row in modules if row.get("path") == CNF_SOURCE]
    require(len(selected) == 1, "exactly one same-package CNF module required")
    row = selected[0]
    declared_source = _pin(row.get("source"), 16 << 20)
    declared_flat = _pin(row.get("flat"), MAX_IMAGE_BYTES)
    require(declared_source == pin(source)
            and type(metadata.get("source_files")) is dict
            and metadata["source_files"].get(CNF_SOURCE) == declared_source
            and metadata["source_files"].get(PACKER_SOURCE) == pin(packer_source),
            "CNF or native-filter source is not the exact current source")
    declared_compiler = _pin(metadata.get("compiler"), 64 << 20)
    prefix, calls = original_template()
    prefix = bytes(prefix)
    require(type(calls) is tuple and len(calls) == 1
            and type(calls[0]) is int and 176 < calls[0] < len(prefix) - 4
            and prefix[calls[0] - 1:calls[0] + 4] == b"\xe8\0\0\0\0"
            and len(prefix) + declared_flat["bytes"] == len(binary),
            "original native-filter template or unique call extent differs")
    payload = binary[len(prefix):]
    require(pin(payload) == declared_flat, "complete CNF payload differs from same-package flat declaration")
    rebuilt = bytearray(prefix)
    struct.pack_into("<QQ", rebuilt, 96, len(binary), len(binary))
    displacement = len(prefix) - calls[0] - 4
    struct.pack_into("<i", rebuilt, calls[0], displacement)
    require(bytes(rebuilt) + payload == binary,
            "full ELF/header/syscall prefix/relocation/payload reconstruction differs")
    return payload, {"scope": "SAME_PACKAGE_PAYLOAD_EXTRACTION",
        "complete_elf": pin(binary), "payload": pin(payload), "source": pin(source),
        "packer_source": pin(packer_source), "original_unpatched_prefix": pin(prefix),
        "payload_offset": len(prefix), "unique_call_displacement_offset": calls[0],
        "unique_call_rel32": displacement, "elf_size_fields": [96, 104],
        "whole_elf_reconstructed_equal": True, "fresh_compilation_performed": False,
        "retained_metadata_compiler_declaration": declared_compiler,
        "retained_metadata_paths_used_as_physical_authority": False}


def _remaining(deadline_ns):
    now = time.monotonic_ns()
    require(type(deadline_ns) is int and deadline_ns > now, "original absolute cell deadline exhausted")
    return (deadline_ns - now) / 1_000_000_000


def _valid_deadline(deadline_ns):
    require(type(deadline_ns) is int and time.monotonic_ns() < deadline_ns
            <= time.monotonic_ns() + MAX_CELL_NS,
            "one existing absolute cell deadline of at most 180 s required")


def _capture(consumer, command, output, *, env, packet, deadline_ns):
    """Run the exact R7 owner; preserve its raw receipt even on timeout/failure."""
    started = time.monotonic_ns()
    result = {"started_ns": started, "absolute_deadline_ns": deadline_ns,
              "automatic_retry": False, "original_owner_cleanup_seconds": 22,
              "work_deadline_extended_for_cleanup": False, "error": None}
    try:
        consumer.capture_owned(command, output, "assessor", cwd=output, env=env,
                               timeout=_remaining(deadline_ns), packet=packet)
    except BaseException as exc:
        result["error"] = {"type": type(exc).__name__, "message": str(exc)}
        if isinstance(exc, (KeyboardInterrupt, SystemExit)):
            result["interrupted"] = True
    path = output / "assessor.command.json"
    if path.exists():
        raw, _ = _regular(path, MAX_REPORT_BYTES)
        result["command"] = strict_json(raw)
        result["command_record"] = {"path": str(path), **pin(raw)}
    row = result.get("command", {})
    owner = row.get("owner", {})
    result["owned_tree_closed"] = (row.get("output_finalized") is True
        and owner.get("owned_tree_empty") is True and owner.get("closure_proof") == "waitpid_echild"
        and row.get("owner_exit_code") == 0 and "owner_cleanup_error" not in row)
    result["successful_execution"] = (result["error"] is None and result["owned_tree_closed"]
        and row.get("exit_code") == 0 and row.get("timed_out") is False
        and owner.get("cancelled") is False and owner.get("descendants_after_leader_exit") is False)
    result["outer_owner_proof_required"] = not result["owned_tree_closed"]
    result["owner_process_launched"] = "owner_pid" in row
    if not path.exists() and result["error"] is not None:
        result["launch_observation"] = "no original owner record; no terminal proof inferred"
    result["ended_ns"] = time.monotonic_ns()
    result["elapsed_ns"] = result["ended_ns"] - started
    result["absolute_deadline_exceeded"] = result["ended_ns"] > deadline_ns
    result["observation_after_work_deadline_ns"] = max(0, result["ended_ns"] - deadline_ns)
    return result


def _validate_goal(goal, source_pin, image_pin):
    require(type(goal) is dict and goal.get("schema") == "hepta.hia.agent.production-scalar-goal.v1"
            and goal.get("status") in {"proved", "refuted", "unknown"}
            and encoded(goal.get("policy")) == encoded(POLICY)
            and goal.get("finite_samples_used_as_proof") is False
            and goal.get("host_solver_fallback_allowed") is False,
            "goal result changed its original policy or proof scope")
    if goal["status"] == "unknown":
        return
    require(goal.get("native_proof_attempted") is True
            and goal.get("native_identity") == {"source_sha256": source_pin["sha256"],
                                               "image_sha256": image_pin["sha256"]},
            "goal lacks this exact package's source-bound native image")
    proof = goal.get("verification")
    require(type(proof) is dict and proof.get("solver", {}).get("name") == "HIA"
            and proof["solver"].get("library_sha256") == image_pin["sha256"]
            and type(proof.get("obligations")) is list and proof["obligations"],
            "goal proof lacks actual same-image native discharge")
    if goal["status"] == "proved":
        require(proof.get("status") == "verified"
                and proof.get("claims", {}).get("all_scalar_inputs_in_declared_widths") is True
                and all(type(row) is dict and row.get("result") == "unsat"
                    and row.get("discharge", {}).get("image_sha256") == image_pin["sha256"]
                    for row in proof["obligations"]), "goal lacks full native all-width proof")
    else:
        last = proof["obligations"][-1]
        require(proof.get("status") == "rejected" and type(last) is dict
                and last.get("result") == "sat" and "counterexample_replay" in last
                and goal.get("counterexample") == last["counterexample_replay"],
                "refuted goal lacks the actual native counterexample replay")


class GoalBinding:
    """Immutable same-package CNF selection plus external pinned original assessor."""

    def __init__(self, parent, observer, assessor_path, assessor_sha, output):
        started = time.monotonic_ns()
        self.parent, self.observer = parent, observer
        self.output = _new_folder(output, (parent.source, parent.runtime, parent.parent_path.parent,
                                          observer.root, parent.depot))
        self.report_path = self.output / "ADMISSION.json"
        self.report = {"schema": "hepta.hia.production-native-goal-admission.v1", "status": "HOLD",
            "source_tuple": {"runtime": {"commit": RUNTIME, "tree": RUNTIME_TREE},
                             "hepta": {"commit": HEPTA, "tree": HEPTA_TREE}},
            "actual_goal_executed": False, "model_or_deployment_claimed": False,
            "fresh_compilation_performed": False}
        self.captured, self.identities = {}, {}
        self.lock = threading.Lock()
        try:
            require(observer.parent is parent, "goal observer must belong to the identical admitted parent")
            require(parent.report.get("status") == "ADMITTED_ORIGINAL_INSTALLATION"
                    and parent.report.get("sources") == self.report["source_tuple"],
                    "original R7/D411 installation has not been admitted")
            observer.unchanged()  # Includes the original full parent/package admission inputs.
            self.inventory = _observer_inventory(observer)
            self.source_identity = copy.deepcopy(observer.source_identity)
            self.package_sha256 = parent.admission["package"]["sha256"]
            require(observer.package_sha256 == self.package_sha256, "observer selected another package")
            from tools.hia_native_cold_chain import collection_members
            package = parent.admission["package"]
            package_raw = parent.keep(Path(package["path"]), 512 << 20,
                                      package_sha256=self.package_sha256)
            require(pin(package_raw) == {key: package[key] for key in ("bytes", "sha256")},
                    "admitted complete package changed")
            members, _ = collection_members(package_raw, self.package_sha256)
            selected = {}
            for name, mode in ((CNF_MEMBER, 0o500), (BUILD_MEMBER, 0o400)):
                require(name in members, "HOLD: original admitted package lacks " + name)
                row = members[name]
                require(type(row["mode"]) is int and row["mode"] == mode,
                        "same-package member mode differs")
                raw = parent.keep(parent.depot / name, 64 << 20, mode)
                archive_raw = package_raw[row["offset"]:row["offset"] + row["bytes"]]
                require(raw == archive_raw and pin(raw) == {key: row[key] for key in ("bytes", "sha256")},
                        "actual depot member differs from full original package bytes")
                selected[name] = raw
            source = parent.keep(parent.source / CNF_SOURCE, 16 << 20)
            packer = parent.keep(parent.source / PACKER_SOURCE, 16 << 20)
            template_raw = parent.keep(parent.source / TEMPLATE_SOURCE, 4 << 20)
            generator = importlib.import_module("tools.generate_hia_native_filter")
            require(Path(generator.__file__).resolve(strict=True) == parent.source / TEMPLATE_SOURCE
                    and _regular(parent.source / TEMPLATE_SOURCE, 4 << 20)[0] == template_raw,
                    "native-filter template is not the admitted source module")
            # This is a source/template comparison, not a hosted image build.
            rendered_packer = generator.render_assembly(generator.document()).encode("utf-8")
            require(rendered_packer == packer, "original native-filter source differs from its full template")
            metadata = strict_json(selected[BUILD_MEMBER])
            payload, extraction = _extract_cnf(selected[CNF_MEMBER], metadata, source, packer, generator.template)
            self.source_pin, self.image_pin = pin(source), pin(payload)
            self.image = self.output / "cnf.image.bin"
            self.manifest = self.output / "manifest.json"
            manifest = {"schema": "hepta.hia.cnf-native.v1", "source_sha256": self.source_pin["sha256"],
                "image_path": self.image.name, "image_sha256": self.image_pin["sha256"],
                "compiler_sha256": extraction["retained_metadata_compiler_declaration"]["sha256"]}
            self._created(self.image, payload, 0o400)
            self._created(self.manifest, encoded(manifest) + b"\n", 0o400)
            self.assessor_path = Path(assessor_path).resolve(strict=True)
            require(_digest(assessor_sha), "complete external assessor source SHA256 required")
            assessor, assessor_identity = _regular(self.assessor_path, 4 << 20)
            require(pin(assessor)["sha256"] == assessor_sha, "external original assessor source changed")
            self._remember(self.assessor_path, assessor, assessor_identity)
            self.self_path = Path(__file__).resolve(strict=True)
            own_raw, own_identity = _regular(self.self_path, 4 << 20)
            self._remember(self.self_path, own_raw, own_identity)
            interpreter = Path(sys.executable).resolve(strict=True)
            interpreter_raw = parent.keep(interpreter, 512 << 20)
            self.interpreter = interpreter
            self.report.update(status="ADMITTED_SAME_PACKAGE_PAYLOAD_EXTRACTION",
                original_parent=copy.deepcopy(parent.report["parent"]), original_package=copy.deepcopy(package),
                source_observer={"root": str(observer.root), "source": self.source_identity,
                    "inventory": pin(encoded(self.inventory)), "files": len(self.inventory)},
                original_package_members={name: {"path": str(parent.depot / name), **pin(raw),
                    "mode": members[name]["mode"], "package_offset": members[name]["offset"]}
                    for name, raw in selected.items()}, extraction=extraction,
                template_source={"path": TEMPLATE_SOURCE, **pin(template_raw)},
                original_native_filter_source_reconstructed_equal=True,
                actual_parent_cold_compiler=copy.deepcopy(parent.admission["compiler"]),
                actual_parent_cold_report=copy.deepcopy(parent.admission["cold"]),
                compatibility_manifest={"path": str(self.manifest), **pin(self.captured[self.manifest])},
                external_assessor={"path": str(self.assessor_path), **pin(assessor)},
                subprocess_adapter={"path": str(self.self_path), **pin(own_raw)},
                interpreter={"path": str(interpreter), **pin(interpreter_raw)},
                proof_policy=copy.deepcopy(POLICY), whole_assessor_deadline="existing absolute cell deadline",
                compatibility_compiler_field_scope="retained same-package metadata declaration; not this cold compiler")
            self.unchanged()
        except BaseException as exc:
            self.report.update(status="HOLD", error={"type": type(exc).__name__, "message": str(exc)})
            raise
        finally:
            self.report["preparation_elapsed_ns"] = time.monotonic_ns() - started
            self.report_raw = encoded(self.report) + b"\n"
            self.report_identity = _write(self.report_path, self.report_raw)

    def _remember(self, path, raw, identity):
        require(path not in self.captured, "duplicate goal captured input")
        self.captured[path], self.identities[path] = raw, identity

    def _created(self, path, raw, mode):
        self._remember(path, raw, _write(path, raw, mode))

    def unchanged(self):
        self.observer.unchanged()
        require(_observer_inventory(self.observer) == self.inventory,
                "source observer authority changed")
        for path, expected in self.captured.items():
            raw, identity = _regular(path, max(1, len(expected)))
            require(raw == expected and identity == self.identities[path], "captured goal input changed")
        if hasattr(self, "report_raw"):
            raw, identity = _regular(self.report_path, MAX_REPORT_BYTES, 0o600)
            require(raw == self.report_raw == encoded(self.report) + b"\n"
                    and identity == self.report_identity,
                    "goal admission receipt changed after its complete capture")

    def assess(self, program, absolute_deadline_ns, *, output):
        started = time.monotonic_ns()
        folder = _new_folder(output, (self.parent.source, self.parent.runtime, self.parent.depot,
                                     self.parent.parent_path.parent, self.observer.root, self.output))
        result = {"schema": "hepta.hia.production-native-goal-invocation.v1", "status": "unknown",
            "admission": {"path": str(self.report_path), **pin(self.report_raw)},
            "package_sha256": self.package_sha256, "started_ns": started,
            "absolute_deadline_ns": absolute_deadline_ns, "automatic_retry": False,
            "proof_policy": copy.deepcopy(POLICY), "native": None,
            "host_solver_fallback_allowed": False, "fresh_compilation_performed": False}
        acquired = self.lock.acquire(blocking=False)
        try:
            require(acquired, "goal binding already has an active invocation")
            _valid_deadline(absolute_deadline_ns)
            self.unchanged()
            _remaining(absolute_deadline_ns)
            from hepta.hia_program import VerifiedProgram
            if isinstance(program, VerifiedProgram):
                program = program.as_dict()
            require(type(program) is dict, "goal input must be a Core document or VerifiedProgram")
            require(len(encoded(program)) <= MAX_PROGRAM_BYTES, "goal program exceeds original Core byte bound")
            packet = encoded({"schema": "hepta.hia.production-goal-input.v1", "program": program})
            require(len(packet) <= MAX_PACKET_BYTES, "goal input envelope exceeds bound")
            self.input_pin = pin(packet)
            descriptor = {"schema": "hepta.hia.production-goal-worker.v1",
                "absolute_deadline_ns": absolute_deadline_ns, "input": self.input_pin,
                "observer_root": str(self.observer.root), "inventory": self.inventory,
                "source_identity": self.source_identity, "package_sha256": self.package_sha256,
                "manifest": str(self.manifest), "image": str(self.image),
                "source_pin": self.source_pin, "image_pin": self.image_pin,
                "assessor": str(self.assessor_path), "adapter": str(self.self_path),
                "files": {str(path): {**pin(raw), "identity": self.identities[path]}
                          for path, raw in self.captured.items()},
                "policy": POLICY, "memory_bytes": MEMORY_BYTES, "output": str(folder)}
            path = folder / "descriptor.json"
            descriptor_raw = encoded(descriptor) + b"\n"
            require(len(descriptor_raw) <= MAX_DESCRIPTOR_BYTES, "complete goal descriptor exceeds bound")
            _write(path, descriptor_raw)
            env = {key: value for key, value in self.parent.environment.items()
                   if not key.startswith(("HEPTA_HIA_", "HIA_TRANSPORT_"))
                   and key not in {"PYTHONPATH", "PYTHONHOME"}}
            env.update(PYTHONDONTWRITEBYTECODE="1", HEPTA_HIA_CNF_MANIFEST=str(self.manifest))
            command = [str(self.interpreter), "-I", "-B", str(self.self_path),
                       "--worker", str(path), pin(descriptor_raw)["sha256"]]
            result["process"] = _capture(self.parent.consumer, command, folder,
                env=env, packet=packet, deadline_ns=absolute_deadline_ns)
            require(result["process"]["successful_execution"],
                    "owned goal process did not complete successfully; raw evidence retained")
            raw, _ = _regular(folder / "assessor.stdout", MAX_REPORT_BYTES)
            native = strict_json(raw)
            result["native"] = native
            require(type(native) is dict and native.get("schema") == "hepta.hia.production-goal-worker-result.v1"
                    and native.get("input") == self.input_pin
                    and native.get("source_identity") == self.source_identity
                    and native.get("package_sha256") == self.package_sha256
                    and native.get("complete_input_custody_unchanged") is True,
                    "actual goal subprocess result differs from its invocation authority")
            _validate_goal(native.get("goal"), self.source_pin, self.image_pin)
            require(native.get("same_native_selection_before_after") is True
                    and native.get("loaded_before", {}).get("image") == self.image_pin
                    and native.get("loaded_after", {}).get("image") == self.image_pin
                    and native["loaded_before"].get("read_execute_not_write") is True
                    and native["loaded_after"].get("read_execute_not_write") is True,
                    "actual source-bound loaded CNF image evidence is incomplete")
            self.unchanged()
            _remaining(absolute_deadline_ns)
            result.update(status=native["goal"]["status"], reason=native["goal"].get("reason"),
                          complete_input_custody_unchanged=True)
        except BaseException as exc:
            result.update(status="unknown", reason=type(exc).__name__ + ": " + str(exc))
            if isinstance(exc, (KeyboardInterrupt, SystemExit)):
                result["interrupted"] = True
        finally:
            if acquired:
                self.lock.release()
            ended = time.monotonic_ns()
            result.update(ended_ns=ended, elapsed_ns=ended - started,
                absolute_cell_deadline_exceeded=type(absolute_deadline_ns) is int and ended > absolute_deadline_ns)
            if result["absolute_cell_deadline_exceeded"]:
                result["status"] = "unknown"
                result["budget_status"] = "HOLD_ORIGINAL_CELL_DEADLINE_EXCEEDED"
            _save(folder / "RESULT.json", result)
        return result


def admit_goal(parent, source_observer, assessor_path, assessor_sha, output):
    require(sys.platform == "linux" and os.uname().machine == "x86_64"
            and os.geteuid() != 0 and sys.flags.isolated == 1
            and sys.dont_write_bytecode and not sys.flags.optimize,
            "original non-root Linux x86-64 Python -I -B coordinator required")
    return GoalBinding(parent, source_observer, assessor_path, assessor_sha, output)


def _check_captured(files):
    require(type(files) is dict and len(files) == 4, "exact image/manifest/assessor/adapter inputs required")
    result = {}
    for name, row in files.items():
        path = Path(name)
        expected = _pin({key: row.get(key) for key in ("bytes", "sha256")}, MAX_IMAGE_BYTES)
        raw, identity = _regular(path, expected["bytes"])
        require(pin(raw) == expected and identity == row.get("identity"), "worker captured file changed")
        result[name] = raw
    return result


def _source_imports(root, inventory, output, deadline_ns):
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode and not sys.flags.optimize,
            "goal worker requires Python -I -B")
    require(not any(name in {"hepta", "tools", "hia_mcp_catalog"}
                or name.startswith(("hepta.", "tools.")) for name in sys.modules),
            "repository modules imported before complete observer admission")
    checked = _checked_tree(root, inventory, deadline_ns)
    require(not any(Path(name).suffix.lower() in {".pyc", ".pyo", ".so", ".pyd"}
                    for name in inventory), "compiled import shadow in observer source")
    cache = output / "import-cache"
    cache.mkdir(mode=0o700)
    sys.pycache_prefix = str(cache)
    sys.path.insert(0, str(root))
    spec = PathFinder.find_spec("tools", [str(root)])
    require(spec is not None and spec.loader is None
            and list(spec.submodule_search_locations or []) == [str(root / "tools")],
            "observer tools namespace is not its exact admitted directory")
    sys.modules["tools"] = module_from_spec(spec)
    return checked


def _loaded(native, image, output, label):
    import ctypes
    require(type(native._image_address) is int and native._image_size == len(image)
            and native.image_sha256 == pin(image)["sha256"]
            and ctypes.cast(native._entry, ctypes.c_void_p).value == native._image_address,
            "NativeCnf loaded entry/image extent differs")
    start, end = native._image_address, native._image_address + len(image)
    maps = Path("/proc/self/maps").read_bytes()
    require(len(maps) <= 4 << 20, "loaded mapping inventory exceeds bound")
    ranges = []
    for line in maps.decode("utf-8").splitlines():
        fields = line.split()
        low, high = (int(value, 16) for value in fields[0].split("-"))
        if low < end and high > start:
            ranges.append((low, high, fields[1]))
    at = start
    for low, high, permissions in sorted(ranges):
        require(low <= at < high and permissions[0] == "r"
                and permissions[1] == "-" and permissions[2] == "x",
                "actual loaded CNF range is not readable executable nonwritable")
        at = min(high, end)
    require(at == end and ranges, "actual loaded CNF range is incomplete")
    actual = ctypes.string_at(start, len(image))
    require(actual == image, "complete actual loaded CNF bytes differ")
    _write(output / (label + ".maps"), maps)
    _write(output / (label + ".bin"), actual)
    return {"image": pin(actual), "maps": pin(maps), "address": start, "extent": len(image),
            "ranges": [list(row) for row in ranges], "read_execute_not_write": True,
            "entry_equals_image_start": True, "whole_loaded_bytes_equal_package_payload": True}


def _imported_sources(root, inventory):
    selected = {}
    for name, module in sorted(sys.modules.copy().items()):
        if name != "hepta" and name != "tools" and not name.startswith(("hepta.", "tools.")):
            continue
        if name == "tools":
            require(list(module.__path__) == [str(root / "tools")], "tools namespace drifted")
            continue
        path = Path(module.__file__).resolve(strict=True)
        require(root in path.parents, "goal imported repository code outside the observer")
        member = path.relative_to(root).as_posix()
        require(member in inventory and member.endswith(".py"), "goal imported an untracked module")
        raw, identity = _regular(path, 16 << 20, inventory[member]["mode"])
        require(pin(raw) == {key: inventory[member][key] for key in ("bytes", "sha256")}
                and identity == inventory[member]["identity"], "actual imported source changed")
        selected[name] = {"path": member, **pin(raw)}
    return selected


def worker(descriptor_path, expected_sha):
    started = time.monotonic_ns()
    raw, _ = _regular(Path(descriptor_path), MAX_DESCRIPTOR_BYTES, 0o600)
    require(_digest(expected_sha) and pin(raw)["sha256"] == expected_sha, "worker descriptor pin changed")
    config = strict_json(raw)
    require(type(config) is dict and config.get("schema") == "hepta.hia.production-goal-worker.v1"
            and config.get("source_identity") == {"commit": HEPTA, "tree": HEPTA_TREE}
            and encoded(config.get("policy")) == encoded(POLICY)
            and type(config.get("memory_bytes")) is int and config["memory_bytes"] == MEMORY_BYTES,
            "worker descriptor changed source or original proof policy")
    deadline = config["absolute_deadline_ns"]
    _valid_deadline(deadline)
    require(sys.platform == "linux" and os.uname().machine == "x86_64" and os.geteuid() != 0,
            "native proof requires the original non-root Linux x86-64 host")
    for kind, bound in ((resource.RLIMIT_AS, MEMORY_BYTES), (resource.RLIMIT_FSIZE, MAX_REPORT_BYTES),
                        (resource.RLIMIT_CORE, 0)):
        soft, hard = resource.getrlimit(kind)
        finite = [value for value in (soft, hard, bound) if value != resource.RLIM_INFINITY]
        resource.setrlimit(kind, (min(finite), min(finite)))
    output = Path(config["output"])
    require(output.resolve(strict=True) == output and Path.cwd() == output,
            "worker private output/cwd differs")
    files = _check_captured(config["files"])
    require(str(Path(__file__).resolve(strict=True)) == config["adapter"]
            and os.environ.get(SELECTOR) == config["manifest"]
            and {key for key in os.environ if key.startswith("HEPTA_HIA_")} == {SELECTOR},
            "worker selected another adapter or native image environment")
    packet = sys.stdin.buffer.read(MAX_PACKET_BYTES + 1)
    require(len(packet) <= MAX_PACKET_BYTES and pin(packet) == config["input"], "goal input bytes changed")
    document = strict_json(packet)
    require(type(document) is dict and set(document) == {"schema", "program"}
            and document["schema"] == "hepta.hia.production-goal-input.v1"
            and type(document["program"]) is dict, "goal packet is not one Core input")
    require(len(encoded(document["program"])) <= MAX_PROGRAM_BYTES,
            "goal Core exceeds its original byte bound")
    root = Path(config["observer_root"])
    require(root.resolve(strict=True) == root, "observer root is not canonical")
    before = _source_imports(root, config["inventory"], output, deadline)
    from hepta.hia_cnf_native import SOURCE, selected_cnf
    from hepta.hia_optimization import DEFAULT_POLICY
    require(encoded(DEFAULT_POLICY) == encoded(POLICY), "actual original optimization policy changed")
    source_raw, _ = _regular(SOURCE, 16 << 20)
    require(pin(source_raw) == config["source_pin"] and SOURCE == root / CNF_SOURCE,
            "actual NativeCnf source resource differs")
    image = files[config["image"]]
    require(pin(image) == config["image_pin"], "actual image extent differs")
    manifest = strict_json(files[config["manifest"]])
    require(manifest.get("image_path") == Path(config["image"]).name
            and Path(config["manifest"]).parent / manifest["image_path"] == Path(config["image"]),
            "compatibility manifest selected another image path")
    selected = selected_cnf()
    require(selected is not None and selected.image_sha256 == config["image_pin"]["sha256"]
            and selected.admitted_source_sha256 == config["source_pin"]["sha256"],
            "actual same-package NativeCnf selection failed")
    loaded_before = _loaded(selected, image, output, "cnf.loaded.before")
    assessor = types.ModuleType("hia_production_external_goal_assessor")
    assessor.__file__ = config["assessor"]
    exec(compile(files[config["assessor"]], config["assessor"], "exec", dont_inherit=True), assessor.__dict__)
    require(encoded(assessor.DIRECTORY_ALNUM_POLICY) == encoded(POLICY), "external assessor policy differs")
    _remaining(deadline)
    proof_started = time.monotonic_ns()
    goal = assessor.assess_directory_alnum_goal(document["program"])
    proof_ended = time.monotonic_ns()
    _validate_goal(goal, config["source_pin"], config["image_pin"])
    require(selected_cnf() is selected, "actual native selection changed during goal proof")
    loaded_after = _loaded(selected, image, output, "cnf.loaded.after")
    imports = _imported_sources(root, config["inventory"])
    after = _checked_tree(root, config["inventory"], deadline)
    require(before == after and _check_captured(config["files"]) == files,
            "complete observer or exact executable inputs changed")
    _remaining(deadline)
    result = {"schema": "hepta.hia.production-goal-worker-result.v1", "goal": goal,
        "input": config["input"], "source_identity": config["source_identity"],
        "package_sha256": config["package_sha256"], "inventory_before": before,
        "inventory_after": after, "complete_input_custody_unchanged": True,
        "same_native_selection_before_after": True, "loaded_before": loaded_before,
        "loaded_after": loaded_after, "actual_imported_sources": imports,
        "proof_policy": POLICY, "memory_bytes": MEMORY_BYTES,
        "started_ns": started, "proof_started_ns": proof_started, "proof_ended_ns": proof_ended,
        "actual_assessor_elapsed_ns": proof_ended - proof_started,
        "absolute_deadline_ns": deadline, "ended_ns": time.monotonic_ns(),
        "fresh_compilation_performed": False, "host_solver_fallback_allowed": False}
    result["elapsed_ns"] = result["ended_ns"] - started
    output_raw = encoded(result) + b"\n"
    require(len(output_raw) <= MAX_REPORT_BYTES, "goal result exceeds original bounded capture")
    sys.stdout.buffer.write(output_raw)
    sys.stdout.buffer.flush()
    return 0


if __name__ == "__main__":
    require(len(sys.argv) == 4 and sys.argv[1] == "--worker", "explicit admitted worker invocation required")
    raise SystemExit(worker(sys.argv[2], sys.argv[3]))
