"""Read-only admission of a qualified initialized keyword compiler bundle.

Original records and generation bytes are consumed, not rerun. The classic
cold compiler is the recorded predecessor, never a fallback or a proof.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
from pathlib import Path

from hepta.hia_program_selfhost import _decode, _read
from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.build_hia_selfhost_keyword_bundle import frame, inspect_bundle
from tools.generate_hia_selfhost_keyword_modules import LIMIT, SOURCE_PATHS
from tools.qualify_hia_selfhost import QUALIFICATION_FAMILIES

PROFILE = "selfhost-keyword-modules-v1-linux-x86_64"
FAMILY = "keyword-modules-v1"
MAX_REPORT_BYTES = 16 << 20
OUTER_CHECKS = {
    "owned_process_completed_before_original_deadline",
    "owned_descendant_cleanup_confirmed", "nested_native_qualification_pass",
    "nested_source_identity_matches", "source_and_predecessor_custody_unchanged",
}
INITIALIZATION = {
    "table_content_authority": "exact source/image-pinned initializer on private workspace",
    "semantic_entry_validates": "header, bounds, length and token ranges; not complete record contents",
    "caller_supplied_tables_admitted": False, "bare_semantic_is_complete_compiler": False,
    "no_external_or_interstage_table_writes": True,
}


def digest(raw):
    return sha256(raw).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError("keyword compiler admission: " + message)


class KeywordCompilerAdmission:
    """Keep selected sources, receipts and native bytes under one readback."""

    def __init__(self, compiler, cold_report, qualification):
        self._snapshots = {}
        compiler_raw = self.read(compiler, LIMIT)
        cold_raw = self.read(cold_report, MAX_REPORT_BYTES)
        qualification_raw = self.read(qualification, MAX_REPORT_BYTES)
        outer = _decode(qualification_raw)
        require(type(outer) is dict, "qualification record required")
        predecessor_raw = self.pin(outer.get("compiler_predecessor"), LIMIT)
        require(self.pin(outer.get("cold_report"), MAX_REPORT_BYTES) == cold_raw,
                "selected cold record differs from the keyword predecessor record")
        self.sources = admit_cold_build(predecessor_raw, cold_raw)
        cold = _decode(cold_raw)
        require(cold.get("qualification_wall_limit_seconds") == 180
                and cold.get("cleanup_wall_limit_seconds") == 3,
                "original cold 180 + 3 second budget required")
        checks = outer.get("checks")
        require(outer.get("schema") == "hepta.hia.keyword-bundle-owned-qualification.v1"
                and outer.get("profile") == PROFILE
                and outer.get("status") == "KEYWORD_MODULE_QUALIFICATION_PASS"
                and outer.get("source_manifest") == self.sources
                and outer.get("qualification_wall_limit_seconds") == 180
                and outer.get("cleanup_wall_limit_seconds") == 3
                and outer.get("production_activated") is False
                and outer.get("whole_product_selfhost") is False
                and type(checks) is dict and set(checks) == OUTER_CHECKS
                and all(value is True for value in checks.values()),
                "completed matching-source keyword qualification required")
        nested_path = Path(outer["nested_report_path"])
        nested_raw = self.read(nested_path, MAX_REPORT_BYTES)
        require(digest(nested_raw) == outer.get("nested_report_sha256"),
                "original nested report bytes differ")
        nested = _decode(nested_raw)
        self._owner(outer, nested_path.parent)
        checks = nested.get("checks") if type(nested) is dict else None
        required = {"matching_source_cold_required", "per_image_limits_unchanged",
                    "source_generated_components_current", "bundle_B1_B2_B3_stable",
                    "modified_bundle_codegen_causality", "modified_component_wrapper_bytes",
                    "modified_bundle_keeps_fixed_adapter_extent",
                    "complete_19_family_inventory_including_component_names_elf_cli",
                    "component_aware_elf_and_cli_family_inventory",
                    "source_and_cold_custody_unchanged"}
        required.update(component + suffix for component in SOURCE_PATHS for suffix in
                        ("_B1_B2_B3_stable", "_M2_M3_stable", "_M1_M2_codegen_causality"))
        required.update("family_" + family + "_" + label + "_status"
                        for family in QUALIFICATION_FAMILIES for label in ("original", "modified"))
        require(type(nested) is dict
                and nested.get("schema") == "hepta.hia.keyword-bundle-qualification.v1"
                and nested.get("profile") == PROFILE
                and nested.get("status") == "KEYWORD_MODULE_SELFHOST_PASS"
                and nested.get("source_manifest") == self.sources
                and nested.get("compiler_predecessor") == outer["compiler_predecessor"]
                and nested.get("cold_report") == outer["cold_report"]
                and nested.get("initialization_precondition") == INITIALIZATION
                and nested.get("independent_references_before_first_component_generation") is True
                and nested.get("independent_reference_profile") == FAMILY
                and nested.get("family_profiles") == {
                    "unchanged": 16, "component_aware_names": 1, "component_aware_elf_cli": 2}
                and nested.get("production_activated") is False
                and nested.get("whole_product_selfhost") is False
                and nested.get("arbitrary_module_linker") is False
                and type(checks) is dict and required <= set(checks)
                and all(value is True for value in checks.values())
                and type(outer.get("nested_check_count")) is int
                and outer["nested_check_count"] == len(checks),
                "complete original nested qualification scope required")
        family_rows = nested.get("family_processes")
        require(type(family_rows) is list and len(family_rows) == 2 * len(QUALIFICATION_FAMILIES)
                and all(type(row) is dict for row in family_rows)
                and {(row.get("family"), row.get("compiler_label")) for row in family_rows}
                    == {(family, label) for family in QUALIFICATION_FAMILIES
                        for label in ("original", "modified")}
                and all(type(row.get("returncode")) is int and row["returncode"] == 0
                        and row.get("schema") == "hepta.hia.keyword-module-family-process.v1"
                        for row in family_rows),
                "complete original 19 by 2 family inventory required")
        generations = nested.get("original_generations")
        require(type(generations) is list and len(generations) == 3,
                "three original initialized generations required")
        previous, stable = predecessor_raw, None
        for index, generation in enumerate(generations, 1):
            images, bundle, inspection = self._generation(
                generation, "B" + str(index), previous)
            identity = {key: digest(raw) for key, raw in images.items()}
            identity["bundle"] = digest(bundle)
            require(stable is None or identity == stable, "original generations are not stable")
            stable, previous = identity, bundle
        require(compiler_raw == previous,
                "selected compiler must be the qualified complete B3 initialized bundle")
        self._provenance = {
            "schema": "hepta.hia.keyword-compiler-provenance.v1", "profile": PROFILE,
            "qualification_report_sha256": digest(qualification_raw),
            "nested_report_sha256": digest(nested_raw),
            "predecessor_compiler_sha256": digest(predecessor_raw),
            "bundle_sha256": digest(compiler_raw), "bundle_bytes": len(compiler_raw),
            "adapter_bytes": inspection["adapter_bytes"],
            "adapter_sha256": digest(compiler_raw[:inspection["adapter_bytes"]]),
            "components": {key: {
                "source_sha256": self.sources[SOURCE_PATHS[key]],
                "image_sha256": digest(raw), "image_bytes": len(raw)}
                for key, raw in images.items()},
            "initialization": "private-workspace-initializer-before-semantic",
            "qualification_wall_limit_seconds": 180, "cleanup_wall_limit_seconds": 3,
        }
        self.check()

    def read(self, path, limit):
        snapshot = _read(path, limit)
        previous = self._snapshots.get(snapshot.path)
        require(previous is None or previous[0] == snapshot, "input changed during admission")
        self._snapshots[snapshot.path] = (snapshot, limit)
        return snapshot.raw

    def pin(self, value, limit):
        require(type(value) is dict and set(value) == {"path", "sha256"}
                and type(value["path"]) is str, "original path and SHA256 pin required")
        raw = self.read(value["path"], limit)
        require(digest(raw) == value["sha256"], "original pinned bytes differ")
        return raw

    def provenance(self):
        return deepcopy(self._provenance)

    def check(self):
        require(current_sources() == self.sources, "source contract changed during build")
        for snapshot, limit in self._snapshots.values():
            require(_read(snapshot.path, limit) == snapshot, "admitted input changed during build")

    def _owner(self, outer, directory):
        owner_raw = self.read(directory / "process-owner.json", 4 << 20)
        owner = _decode(owner_raw)
        request_raw = self.read(directory / "process-owner.json.request.json", 262144)
        request = _decode(request_raw)
        qualification_request = _decode(self.read(directory / "request.json", MAX_REPORT_BYTES))
        require(type(owner) is dict and type(request) is dict
                and outer.get("process_owner") == {
                    **owner, "supervisor_returncode": 0, "receipt_sha256": digest(owner_raw)}
                and owner.get("schema") == request.get("schema") == "hepta.hia.selfhost-process-owner.v1"
                and owner.get("status") == "OWNED_PROCESS_COMPLETED"
                and type(owner.get("returncode")) is int and owner["returncode"] == 0
                and owner.get("exit_observed_before_deadline") is True
                and owner.get("timed_out") is False
                and owner.get("subreaper_enabled") is True
                and owner.get("qualification_started") is True
                and owner.get("event_overflow") is False
                and owner.get("interrupted_signals") == []
                and owner.get("qualification_seconds") == request.get("qualification_seconds") == 180
                and owner.get("cleanup_seconds") == request.get("cleanup_seconds") == 3
                and owner.get("request_sha256") == digest(request_raw)
                and owner.get("implementation_sha256") == request.get("implementation_sha256")
                    == self.sources["tools/hia_selfhost_process_owner.py"],
                "original completed process owner required")
        cleanup = owner.get("cleanup")
        require(type(cleanup) is dict and cleanup.get("complete") is True
                and cleanup.get("observed_echild") is True
                and cleanup.get("leader_reaped") is True
                and cleanup.get("deadline_exceeded") is False
                and cleanup.get("errors") == []
                and type(cleanup.get("elapsed_ns")) is int
                and 0 <= cleanup["elapsed_ns"] <= 3_000_000_000,
                "original descendant cleanup must be complete within its budget")
        command = request.get("command")
        require(type(request.get("started_ns")) is int
                and type(request.get("deadline_ns")) is int
                and request["deadline_ns"] - request["started_ns"] == 180_000_000_000
                and request.get("cwd") == str(directory / "home")
                and request.get("receipt_path") == str(directory / "process-owner.json")
                and request.get("stdout_path") == str(directory / "stdout.log")
                and request.get("stderr_path") == str(directory / "stderr.log")
                and request.get("env") == {
                    "PATH": "/usr/bin:/bin", "HOME": str(directory / "home"),
                    "TMPDIR": str(directory / "tmp"), "LANG": "C.UTF-8",
                    "LC_ALL": "C.UTF-8", "TZ": "UTC"}
                and type(command) is list and len(command) == 7
                and command[1:4] == ["-I", "-S", "-B"] and command[5] == "--worker"
                and Path(command[6]) == directory / "request.json"
                and digest(self.read(command[4], MAX_REPORT_BYTES))
                    == self.sources["tools/qualify_hia_selfhost_keyword_bundle.py"]
                and type(qualification_request) is dict
                and qualification_request.get("schema") == "hepta.hia.keyword-qualification-request.v1"
                and qualification_request.get("compiler") == outer["compiler_predecessor"]
                and qualification_request.get("cold_report") == outer["cold_report"]
                and qualification_request.get("source_manifest") == self.sources
                and qualification_request.get("directory") == str(directory)
                and qualification_request.get("output") == str(directory / "qualification.json"),
                "original request, source implementation and deadline must agree")

    def _generation(self, row, label, predecessor):
        require(type(row) is dict and row.get("label") == label
                and self.pin(row.get("predecessor"), LIMIT) == predecessor
                and type(row.get("components")) is dict
                and set(row["components"]) == set(SOURCE_PATHS),
                "original generation identity differs")
        images = {}
        for key, source_path in SOURCE_PATHS.items():
            component = row["components"][key]
            require(type(component) is dict, "component record required")
            raw = self.pin({name: component.get(name) for name in ("path", "sha256")}, LIMIT)
            source = self.read(component["source_path"], LIMIT)
            require(component.get("authored_source_path") == source_path
                    and component.get("source_sha256") == digest(source) == self.sources[source_path],
                    "component must compile the exact current authored source")
            self._compilation(component.get("native_compilation"), label + "-" + key,
                              predecessor, source, raw, Path(component["path"]))
            images[key] = raw
        bundle = self.pin(row.get("bundle"), LIMIT)
        inspection = inspect_bundle(bundle, images["initializer"], images["semantic"])
        wire = frame(images["initializer"], images["semantic"])
        require(row.get("inspection") == inspection and row.get("frame_sha256") == digest(wire),
                "complete initialized bundle composition differs")
        self._compilation(row.get("native_packing"), label + "-bundle", images["packer"],
                          wire, bundle, Path(row["bundle"]["path"]))
        return images, bundle, inspection

    def _compilation(self, receipt, label, compiler, source, output, image):
        raw_receipt = self.read(image.parent / (label + ".receipt.json"), MAX_REPORT_BYTES)
        source_raw = self.read(image.parent / (label + ".input.bin"), LIMIT)
        output_raw = self.read(image.parent / (label + ".output.bin"), LIMIT)
        request = _decode(self.read(image.parent / (label + ".request.json"), MAX_REPORT_BYTES))
        require(type(request) is dict and request.get("format") == "flat-x86-64"
                and request.get("image_sha256") == digest(compiler)
                and request.get("source_sha256") == digest(source)
                and self.pin({"path": request.get("image"),
                              "sha256": request.get("image_sha256")}, LIMIT) == compiler
                and Path(request["source"]) == image.parent / (label + ".input.bin")
                and Path(request["output"]) == image.parent / (label + ".output.bin")
                and request.get("capacity") == request.get("workspace_size") == LIMIT
                and request.get("workspace_fill") == 0,
                "original compilation request and unchanged capacities must agree")
        require(type(receipt) is dict and _decode(raw_receipt) == receipt
                and source_raw == source and len(output_raw) == LIMIT
                and output_raw[:len(output)] == output
                and receipt.get("case") == label and receipt.get("status") == "returned"
                and type(receipt.get("abi_status")) is int and receipt["abi_status"] == 0
                and type(receipt.get("core_u32")) is int and receipt["core_u32"] == len(output)
                and receipt.get("source_unchanged") is True
                and receipt.get("forbidden_compiler_modules_loaded") == []
                and receipt.get("format") == "flat-x86-64"
                and receipt.get("input_sha256") == digest(source)
                and type(receipt.get("input_bytes")) is int and receipt["input_bytes"] == len(source)
                and receipt.get("artifact_sha256") == receipt.get("image_sha256") == digest(compiler)
                and receipt.get("source_sha256") == digest(source)
                and receipt.get("output_sha256") == digest(output_raw)
                and receipt.get("runner_sha256") == self.sources["tools/hia_selfhost_child.py"]
                and receipt.get("produced_sha256") == digest(output)
                and type(receipt.get("produced_bytes")) is int and receipt["produced_bytes"] == len(output)
                and Path(receipt["produced_image"]) == image,
                "retained native compilation and exact output bytes differ")
