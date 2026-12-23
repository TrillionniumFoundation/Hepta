"""Read-only binding of four retained M3 compiler-role copies.

Historical records remain original bytes. Installation does not restore their
physical custody or establish a fresh owned invocation. This module maps no
code and grants no process, pointer, ordinary Worker or target authority.
"""
from __future__ import annotations

from copy import deepcopy
import os
import stat
import threading

from .hia_installed_m3_core_producer import (
    InstalledM3Selection, ORIGINALS, canonical, decode, digest, hash_value, same,
)

SCHEMA = "hepta.audit.installed-word64-owner-view.v1"
GEN_SCHEMA = "hepta.audit.installed-v9-generations.v2"
GEN_PROFILE = "hia.experimental-installed-v9-generations.v2"
POLICY_SOURCE = "hepta/hia_module_compiler_v9_producer.py"
POLICY_SOURCE_SHA256 = 'f2cd2daf5fa3a370f2cf815ceddfec0ee8139460c36fa213b8646ec11752fd62'
M3_OWNER_ROWS = (
    ('graph', 'examples/hia_bootstrap/core_module_graph.hepta', '35b7a42093ea22ab67ec27c5109646cf90de21ac83209920286c4a191a549452', 'b0c888d84dacf24ca391ec6dc36fcdf2e21005476fa3f570aa8c8edce62150b8', 88396),
    ('frontend', 'experiments/hia_compiler_owners_modular/frontend_bool_ops.hepta', '193a6692827a454e1eeea004582503d36c694073ac21fa6fa286d3795c8a8e7a', 'e2955dad49e0a8da783ac5cb6adfd7239527a2d6928185c76d0c8d39bd759bcb', 264727),
    ('object', 'experiments/hia_word64_consumers/word64_sources/object_recursive_bool_word64.hepta', '8a1fa7574fc6da1ea7dd8184dc93615d2854277ea7eae04df3b4e94ef88e7083', '9698433ca0cfcb5ac37d4400789138c03f31c164171bc8c3f1bb0d0910ecc904', 442374),
    ('linker', 'experiments/hia_compiler_modules_v5/sources/compiler_module_v5_linker.hepta', '60f35b56c240f73c99957ad7bfad8b10b067b0c7cf0e34ce646f5332f67b7d16', 'e2cddff198a4bbf3ef294e168a6c7e0fb3bb17991a78f54fadd41d02acb5582f', 150697),
)
ROLES = ("graph", "frontend", "object", "linker")
_PRODUCTS = {
    "m3-owners": tuple(role + ".image.bin" for role in ROLES),
    "m3-modules": ("compiled.linked", "compiled.elf", "compiled.abi",
                   *(f"module-{index:03d}.o" for index in range(4))),
}
_PRIOR = {"m3-owners": ("m2-flat-2", "m2-modules"), "m3-modules": ("m3-owners",)}
_COUNTS = {"m3-owners": 8, "m3-modules": 10}
_IDENTITY_FIELDS = ("dev", "ino", "mode", "uid", "nlink", "size", "mtime_ns", "ctime_ns")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def owner_specs():
    """Return the original current M3 literals, never the older V5 selection."""
    return {role: {"source": source, "source_sha256": source_sha,
                   "sha256": image_sha, "bytes": size}
            for role, source, source_sha, image_sha, size in M3_OWNER_ROWS}


def _copy_pin(item):
    require(type(item.raw) is bytes and type(item.identity) is tuple
            and len(item.identity) == len(_IDENTITY_FIELDS)
            and all(type(value) is int for value in item.identity),
            "complete actual installed file capture required")
    return {"path": str(item.path), "bytes": len(item.raw), "sha256": digest(item.raw),
            "installed_copy_identity_fields": list(_IDENTITY_FIELDS),
            "installed_copy_identity": list(item.identity)}


def _original_product_pin(value, raw):
    old = value.get("identity") if type(value) is dict else None
    require(type(value) is dict and set(value) == {"bytes", "sha256", "identity"}
            and type(value["bytes"]) is int and value["bytes"] == len(raw)
            and value["sha256"] == digest(raw) and type(old) is list and len(old) == 9
            and all(type(number) is int for number in old)
            and old[5] == 1 and old[6] == len(raw) and stat.S_ISREG(old[2]) and not old[2] & 0o022,
            "retained product bytes or historical identity differs")


def _stage_record(selection, stage, inputs_sha, original_sources):
    prefix = "originals/generation/generation." + stage + "."
    raw = {name: selection.raw(prefix + name) for name in
           ("admission.json", "request.json", "native.json", "owner.json", "owner-request.json")}
    admission, request, native, owner, process = (decode(raw[name]) for name in
        ("admission.json", "request.json", "native.json", "owner.json", "owner-request.json"))
    count = _COUNTS[stage]
    prior = {name: digest(selection.raw("originals/generation/generation." + name + ".admission.json"))
             for name in _PRIOR[stage]}
    require(same(request, {"schema": GEN_SCHEMA, "profile": GEN_PROFILE, "stage": stage,
                          "inputs_sha256": inputs_sha, "prior": prior}),
            "retained M3 request does not bind its exact predecessor admissions")
    require(type(admission) is dict and set(admission) == {
        "schema", "profile", "stage", "status", "inputs_sha256", "request_sha256",
        "native_sha256", "owner", "artifacts", "native_calls", "elapsed_seconds"}
        and admission["schema"] == GEN_SCHEMA and admission["profile"] == GEN_PROFILE
        and admission["stage"] == stage and admission["status"] == "ADMITTED"
        and admission["inputs_sha256"] == inputs_sha
        and admission["request_sha256"] == digest(raw["request.json"])
        and admission["native_sha256"] == digest(raw["native.json"])
        and type(admission["native_calls"]) is int and admission["native_calls"] == count,
        "retained M3 admission is incomplete or belongs to another stage")
    declared = admission["owner"]
    require(type(declared) is dict and type(owner) is dict
            and not set(owner) & {"receipt_sha256", "supervisor_returncode"}
            and set(declared) == set(owner) | {"receipt_sha256", "supervisor_returncode"}
            and same({key: value for key, value in declared.items()
                      if key not in ("receipt_sha256", "supervisor_returncode")}, owner)
            and declared["receipt_sha256"] == digest(raw["owner.json"])
            and type(declared["supervisor_returncode"]) is int and declared["supervisor_returncode"] == 0,
            "retained M3 aggregate owner differs from original receipt bytes")
    cleanup = owner.get("cleanup")
    require(owner.get("schema") == "hepta.hia.selfhost-process-owner.v1"
            and owner.get("status") == "OWNED_PROCESS_COMPLETED"
            and type(owner.get("returncode")) is int and owner["returncode"] == 0
            and owner.get("timed_out") is False and owner.get("exit_observed_before_deadline") is True
            and owner.get("subreaper_enabled") is True and owner.get("qualification_started") is True
            and type(owner.get("qualification_seconds")) is int and owner["qualification_seconds"] == 20
            and type(owner.get("cleanup_seconds")) is int and owner["cleanup_seconds"] == 3
            and owner.get("event_overflow") is False and same(owner.get("interrupted_signals"), [])
            and type(cleanup) is dict and cleanup.get("complete") is True
            and cleanup.get("observed_echild") is True and cleanup.get("leader_reaped") is True
            and same(cleanup.get("remaining_direct_children"), []) and same(cleanup.get("errors"), []),
            "retained M3 owner lacks its original 20+3 successful terminal")
    implementation = original_sources.get("tools/hia_selfhost_process_owner.py")
    require(type(implementation) is dict and hash_value(implementation.get("sha256"))
            and type(process) is dict and process.get("schema") == owner["schema"]
            and owner.get("request_sha256") == digest(raw["owner-request.json"])
            and owner.get("implementation_sha256") == process.get("implementation_sha256") == implementation["sha256"]
            and type(process.get("qualification_seconds")) is int and process["qualification_seconds"] == 20
            and type(process.get("cleanup_seconds")) is int and process["cleanup_seconds"] == 3
            and type(process.get("started_ns")) is int and type(process.get("deadline_ns")) is int
            and process["deadline_ns"] - process["started_ns"] == 20_000_000_000
            and type(process.get("parent_pid")) is int and type(owner.get("parent_pid")) is int
            and process["parent_pid"] == owner["parent_pid"],
            "retained M3 process request, implementation or exact deadline differs")
    require(type(native) is dict and set(native) == {"schema", "stage", "result", "observations",
                "completed_native_calls", "source_unchanged", "request_sha256"}
            and native["schema"] == GEN_SCHEMA and native["stage"] == stage
            and native["request_sha256"] == digest(raw["request.json"])
            and native["source_unchanged"] is True
            and type(native["completed_native_calls"]) is int and native["completed_native_calls"] == count
            and type(native["observations"]) is list and len(native["observations"]) == count,
            "retained M3 native record differs from its request/admission")
    for row in native["observations"]:
        require(type(row) is dict and type(row.get("native_started_ns")) is int
                and type(row.get("native_finished_ns")) is int
                and process["started_ns"] <= row["native_started_ns"] <= row["native_finished_ns"] < process["deadline_ns"],
                "retained M3 invocation is outside its own original owner deadline")
    require(type(admission["artifacts"]) is dict and set(admission["artifacts"]) == set(_PRODUCTS[stage]),
            "retained M3 product inventory differs")
    for name in _PRODUCTS[stage]:
        _original_product_pin(admission["artifacts"][name], selection.raw(prefix + name))
    return admission, native, {prefix + name: digest(value) for name, value in raw.items()}


class InstalledM3FourRoleView:
    """Bind installed copies and retained M3 records without loading code."""
    def __init__(self, selection):
        require(type(selection) is InstalledM3Selection and selection.installed is True,
                "exact installed M3 selection required; caller image maps are not accepted")
        self._selection = selection
        self._owner = (os.getpid(), threading.get_ident())
        selection.check()
        binding, images = self._collect()
        self._binding, self._images = canonical(binding), images
        selection.check()

    def _collect(self):
        selected = self._selection
        require(digest(selected.source_snapshots[POLICY_SOURCE].raw) == POLICY_SOURCE_SHA256,
                "original M3 role literal source differs")
        specs = owner_specs()
        require(tuple(specs) == ROLES, "closed M3 role order differs")
        inputs_raw = selected.raw("originals/generation/generation.inputs.json")
        before = selected.raw("originals/generation/generation.source-before.json")
        after = selected.raw("originals/generation/generation.source-after.json")
        inputs, sources = decode(inputs_raw), decode(before)
        generation = selected.original_selection["module_installation"]["generation"]
        require(type(inputs) is dict and inputs.get("schema") == GEN_SCHEMA and inputs.get("profile") == GEN_PROFILE
                and before == after and inputs.get("source_map_sha256") == digest(before)
                and type(sources) is dict and type(sources.get("files")) is dict
                and type(generation) is dict and type(generation.get("generation")) is int
                and generation["generation"] == 3 and generation.get("inputs_sha256") == digest(inputs_raw)
                and generation.get("head") == selected.value["source"]["commit"]
                and generation.get("tree") == selected.value["source"]["tree"],
                "retained M3 source map and same-generation identity differ")
        records, stages = {}, {}
        for stage in ("m3-owners", "m3-modules"):
            admission, native, hashes = _stage_record(selected, stage, digest(inputs_raw), sources["files"])
            stages[stage] = (admission, native)
            records.update(hashes)
        require(generation.get("m3_admission_sha256") == records[
                    "originals/generation/generation.m3-modules.admission.json"],
                "selected M3 identity does not name these exact module/owner stages")
        owners, owner_native = stages["m3-owners"]
        _modules, module_native = stages["m3-modules"]
        sequence = ("graph", "frontend", "object", "frontend", "object",
                    "frontend", "object", "frontend", "object", "linker")
        for index, (row, role) in enumerate(zip(module_native["observations"], sequence, strict=True)):
            require(row.get("role") == role and type(row.get("sequence")) is int and row["sequence"] == index
                    and row.get("image_sha256") == specs[role]["sha256"]
                    and all(row.get(key) is True for key in ("full_RAX_zero_extended_u32", "source_unchanged",
                        "guards_unchanged", "RX_bytes_unchanged", "actual_backings_disjoint")),
                    "retained module calls do not use these four original M3 owners")
        rows, images = {}, {}
        for index, (role, spec) in enumerate(specs.items()):
            source = selected.source_snapshots.get(spec["source"])
            image_name = "originals/generation/generation.m3-owners." + role + ".image.bin"
            image = selected.snapshots[image_name]
            require(source is not None and digest(source.raw) == spec["source_sha256"]
                    and same(selected.value["package_sources"].get(spec["source"]),
                             {"bytes": len(source.raw), "sha256": spec["source_sha256"]})
                    and same(sources["files"].get(spec["source"]),
                             {"bytes": len(source.raw), "sha256": spec["source_sha256"]})
                    and type(image.raw) is bytes and len(image.raw) == spec["bytes"]
                    and digest(image.raw) == spec["sha256"],
                    "installed M3 role image or original/current source bytes differ: " + role)
            product = owners["artifacts"][role + ".image.bin"]
            candidate, reference = owner_native["observations"][2 * index:2 * index + 2]
            for side, row in (("candidate", candidate), ("reference", reference)):
                require(row.get("name") == role + "-" + side
                        and row.get("source_sha256") == spec["source_sha256"]
                        and type(row.get("C_status")) is int and row["C_status"] == 0
                        and type(row.get("core_u32")) is int and row["core_u32"] == len(image.raw)
                        and row.get("output_sha256") == digest(image.raw + b"\xa5" * ((1 << 20) - len(image.raw)))
                        and all(row.get(key) is True for key in ("source_unchanged", "slots_unchanged",
                            "guards_unchanged", "actual_backings_disjoint", "Core_result_zero_extended_u32")),
                        "retained owner output does not bind its original source/image bytes")
            require(hash_value(candidate.get("workspace_sha256"))
                    and candidate["workspace_sha256"] == reference.get("workspace_sha256"),
                    "retained original paired owner workspaces differ")
            rows[role] = {"specification": spec, "image_member": image_name,
                "installed_source": _copy_pin(source), "installed_image": _copy_pin(image),
                "retained_original_product_pin": deepcopy(product)}
            images[role] = image.raw
        for name in ("generation.inputs.json", "generation.report.json", "generation.result.json",
                     "generation.source-before.json", "generation.source-after.json"):
            member = "originals/generation/" + name
            records[member] = digest(selected.raw(member))
        return {"schema": SCHEMA, "installed_manifest_sha256": selected.sha256,
            "source": deepcopy(selected.value["source"]), "generation": deepcopy(generation),
            "original_source_admission_sha256": digest(selected.raw(ORIGINALS["admission"])),
            "role_literal_source_sha256": POLICY_SOURCE_SHA256, "roles": rows, "retained_records": records,
            "scope": {"installed_copy_identity_bound": True, "original_record_bytes_bound": True,
                "historical_process_terminals_reexecuted": False, "historical_mutable_storage_reconciled_here": False,
                "original_inode_custody_restored": False, "fresh_process_owner_qualified": False,
                "target_execution_authority": False, "default_or_MCP_selection_added": False}}, images

    def check(self):
        require(self._owner == (os.getpid(), threading.get_ident()),
                "installed four-role view belongs to its original process and thread")
        self._selection.check()
        binding, images = self._collect()
        require(canonical(binding) == self._binding and images == self._images,
                "installed four-role source, copy identity or original lineage changed")
        self._selection.check()

    def identity(self):
        self.check()
        return deepcopy(decode(self._binding))

    def _image_for_owner(self, role):
        require(type(role) is str and role in ROLES and self._owner == (os.getpid(), threading.get_ident()),
                "fixed M3 role in its original owned process required")
        # The caller surrounds the complete composition by check(). These
        # immutable bytes come from the captured view, never its native caller.
        raw = self._images[role]
        spec = owner_specs()[role]
        require(type(raw) is bytes and len(raw) == spec["bytes"] and digest(raw) == spec["sha256"],
                "captured fixed M3 role image changed")
        return raw
