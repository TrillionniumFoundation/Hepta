"""Closed composition of the complete-object compiler and three HIA owners.

The actual installed complete compiler emits the existing Core admission and
private JSON images. Their retained construction binds the original supervised
calls and every backing byte. This grants no target execution or public resource
ABI, and does not migrate host lifecycle or publication into HIA.
"""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
import os
from pathlib import Path
import threading
from uuid import uuid4

from . import hia_object_compiler_producer as object_install
from . import hia_module_compiler_v9_core_producer as core_install
from . import hia_module_compiler_v9_generation_json_producer as json_install
from . import hia_module_compiler_v9_generation_producer as chain
from .hia_module_core_json_intake import OBJECT_PROFILE as PROFILE, private_owner_scope, validate_intake
from .hia_producer_scope_state import COMPILER_PRODUCER
from .hia_program_selfhost import SelfhostBuildRejected

module = object_install.module
ROOT, LIMIT = module.ROOT, module.LIMIT
digest, wire, same = object_install.digest, object_install.wire, object_install.same
SCHEMA = "hepta.audit.complete-object-native-json-core-installation.v1"
BUILD_SCHEMA = "hepta.audit.complete-object-native-json-core-build.v1"
WORKER_PROFILE = "complete-object-regenerated-v9-native-json-core-object-development-v1"
MANIFEST_NAME = "object-json-core-manifest.json"
BUILDER = "experiments/hia_compiler_object_closure/build_json_core_installation.py"
ROLES = {
    "core_admission": ("core-admission", core_install.CORE_SOURCE, core_install.core.SCHEMA),
    **json_install.ROLES,
}
STAGES = {"core": ("core_admission",), "json": ("json_decode", "json_canonical")}
CALLS = {role: "object-compile-" + spec[0] for role, spec in ROLES.items()}
FILES = tuple(sorted(("source-map.json", "core-helpers.json", "private-json-owners.json",
    *(prefix + suffix for prefix, _source, _schema in ROLES.values()
      for suffix in (".input.bin", ".image.bin", ".manifest.json")),
    *(stage + "-" + suffix + ".json" for stage in STAGES
      for suffix in ("request", "native", "owner", "build")))))
MANIFEST_KEYS = frozenset(("schema", "profile", "target", "qualification", "scope", "checkout",
    "source_map_sha256", "object_manifest", "object_manifest_sha256", "controller", "files"))
ROW_FIELDS = frozenset(("name", "core_u32", "C_status", "ABI", "source_sha256", "output_sha256",
    "workspace_sha256", "output_storage", "workspace_storage", "output_identity", "workspace_identity",
    "source_unchanged", "slots_unchanged", "guards_unchanged", "actual_backings_disjoint",
    "Core_result_zero_extended_u32", "image_sha256", "native_started_ns", "native_finished_ns"))


def require(value, message):
    if not value:
        raise SelfhostBuildRejected("E_HIA_COMPLETE_OBJECT_JSON_CORE_INSTALLATION", message)


def scope():
    return {"default_selected": False, "release_qualified": False, "execution_authority": False,
        "object_only_runtime": True, "compiler_origin": "ordinary-worker-complete-object",
        "primitive_schemas": ["hepta.hia.program.v8", "hepta.hia.program.v9"],
        "complete_compiler_functions": 126, "complete_compiler_blocks": 1520,
        "complete_compiler_operations": 8057, "object_closure_native_calls": 34,
        "object_installation_native_calls": 3, "core_native_compile_calls": 1,
        "json_native_compile_calls": 2, "native_wall_seconds_per_stage": 20,
        "native_cpu_seconds_per_stage": 10, "native_address_bytes": 256 << 20,
        "native_stack_bytes": 8 << 20, "controller_wall_seconds": 180, "cleanup_seconds": 3,
        "raw_artifact_callers": ["agent_program", "agent_candidate_import"],
        "raw_bytes_limit": 8 << 20, "raw_nodes_limit": 262144, "edit_depth_limit": 128,
        "core_depth_limit": 64, "native_core_owners": 1, "private_json_owners": 2,
        "successful_raw_intake_completed_calls": {"json_decode": 3, "json_canonical": 1, "core_admission": 1},
        "json_environment_selectors": False, "output_kinds": ["object"], "codegen_kinds": ["canonical"],
        "public_resource_exports_enabled": False, "arbitrary_object_loading": False,
        "hosted_boundaries": ["RPC and metadata JSON", "bounded public dict snapshots",
            "UTF-8 and foreign integer materialization", "composite expansion", "VerifiedProgram custody",
            "scratch allocation", "process ownership", "publication", "worker journal"],
        "whole_worker_self_hosted": False, "all_input_refinement_proved": False,
        "retained_observation_restores_physical_custody": False, "operator_pin_is_correctness_proof": False}


def capture_sources():
    raw, snapshots = module.capture_sources()
    files = module._decode(raw)["files"]
    require({BUILDER, "hepta/hia_object_core_json_producer.py", "hepta/hia_module_core_json_intake.py",
        "tests/test_hia_complete_object_core_json.py",
        "experiments/hia_compiler_object_closure/run_json_core_worker_qualification.py",
        "docs/HIA_COMPLETE_OBJECT_NATIVE_JSON_CORE.md", *(spec[1] for spec in ROLES.values())} <= set(files),
        "complete object/Core/JSON source roster required")
    require(files[core_install.CORE_SOURCE]["sha256"] == core_install.CORE_SOURCE_SHA,
            "original whole primitive Core source required")
    return raw, snapshots


def check_header(value):
    require(type(value) is dict and set(value) == MANIFEST_KEYS
        and value["schema"] == SCHEMA and value["profile"] == PROFILE
        and value["target"] == module.TARGET and value["qualification"] == "development"
        and same(value["scope"], scope()) and module._digest(value["source_map_sha256"])
        and type(value["object_manifest"]) is str and module._digest(value["object_manifest_sha256"])
        and type(value["files"]) is dict and set(value["files"]) == set(FILES),
        "closed explicit complete-object/Core/JSON development installation required")


def request_value(stage, selected, manifest, source_raw, inputs, *, interrupted):
    require(type(stage) is str and stage in STAGES and type(interrupted) is bool,
            "closed construction stage and exact interruption boolean required")
    require(type(inputs) is dict and set(inputs) ==
        {"object-compiler.image.bin", *(ROLES[role][0] + ".input.bin" for role in STAGES[stage])},
        "whole fixed stage input inventory required")
    return {"schema": BUILD_SCHEMA, "profile": PROFILE, "stage": stage,
        "source": deepcopy(selected.checkout), "source_map_sha256": digest(source_raw),
        "object_manifest": str(manifest), "object_manifest_sha256": selected.sha256,
        "compiler_image_sha256": object_install.OBJECT_IMAGE_SHA,
        "inputs": deepcopy(inputs), "interrupted": interrupted}


def descriptor(manifests):
    return {"schema": "hepta.hia.complete-object-private-json-owners.v1", "target": module.TARGET,
        "compiler_sha256": object_install.OBJECT_IMAGE_SHA, "json_environment_selectors": False,
        "owners": {role: {"manifest_path": prefix + ".manifest.json",
                          "manifest_sha256": digest(manifests[role])}
                   for role, (prefix, _source, _schema) in ROLES.items()}}


def check_native(stage, request_raw, native, process, products, sources, captures, folder):
    """Reconcile the complete original compiler calls, without mapping any image."""
    from experiments.hia_compiler_modules_v9_worker import build
    request = module._decode(request_raw)
    roles = STAGES[stage]
    require(type(native) is dict and set(native) == {"schema", "profile", "stage", "request_sha256",
        "compiler_image_sha256", "native_calls", "observations", "interrupted", "product_admitted",
        "source_unchanged"} and native["schema"] == BUILD_SCHEMA and native["profile"] == PROFILE
        and native["stage"] == stage and native["request_sha256"] == digest(request_raw)
        and native["compiler_image_sha256"] == object_install.OBJECT_IMAGE_SHA
        and type(native["native_calls"]) is int and native["native_calls"] == len(roles)
        and native["interrupted"] is request["interrupted"] and native["product_admitted"] is False
        and native["source_unchanged"] is True and type(native["observations"]) is list
        and len(native["observations"]) == len(roles),
        "complete original object-compiler native stage required")
    rows = native["observations"]
    previous_finish = None
    for role, row in zip(roles, rows, strict=True):
        name, source, product = CALLS[role], sources[role], products[role]
        require(type(row) is dict and set(row) == ROW_FIELDS, "closed original compiler observation required")
        module.check_classic_call(row, name, object_install.OBJECT_IMAGE_SHA, digest(source), product=product)
        require(0 < len(product) <= LIMIT, "complete bounded emitted owner image required")
        chain.check_storage_sizes(row, LIMIT, LIMIT)
        chain.call_interval(row, process)
        require(previous_finish is None or previous_finish <= row["native_started_ns"],
                "original compiler call order changed")
        previous_finish = row["native_finished_ns"]
        before = module._decode(captures.take(folder / ("invoke-" + name + ".request.json"), maximum=65536))
        require(same(before, {"name": name, "image_sha256": object_install.OBJECT_IMAGE_SHA,
            "source_sha256": digest(source), "source_bytes": len(source),
            "output_bytes": LIMIT, "workspace_bytes": LIMIT,
            "output_initial_sha256": digest(b"\xa5" * LIMIT),
            "workspace_initial_sha256": digest(bytes(LIMIT)), "slot_abi": False}),
            "pre-entry image, source, ABI or initialized buffers differ")
        require(captures.take(folder / ("case-" + name + ".source.bin"), maximum=LIMIT) == source
            and same(module._decode(captures.take(folder / ("invoke-" + name + ".observation.json"),
                maximum=65536)), row), "original invocation source or observation changed")
        for buffer in ("output", "workspace"):
            raw = captures.take(folder / row[buffer + "_storage"], maximum=LIMIT + 32)
            require(len(raw) == LIMIT + 32 and raw[:16] == b"\xa7" * 16 and raw[-16:] == b"\x7a" * 16
                and digest(raw[16:-16]) == row[buffer + "_sha256"],
                "complete original guarded backing differs")
            if buffer == "output":
                require(raw[16:-16] == product + b"\xa5" * (LIMIT - len(product)),
                        "owner image is not the complete emitted prefix and untouched tail")
    build.reconcile_calls(folder, rows, captures.selection)


def check_stage(files, stage, selected, manifest, captures, *, interrupted=False):
    from experiments.hia_compiler_modules_v9_generations import run as generation
    require(type(interrupted) is bool and stage in STAGES, "exact original stage required")
    source_raw = files["source-map.json"]
    proof = module._decode(files[stage + "-build.json"])
    request_raw = files[stage + "-request.json"]
    request, native = module._decode(request_raw), module._decode(files[stage + "-native.json"])
    roles = STAGES[stage]
    require(type(proof) is dict and set(proof) == {"schema", "profile", "stage", "source",
        "source_map_sha256", "native_directory", "request_sha256", "native_sha256", "owner",
        "native_calls", "interrupted"} and proof["schema"] == BUILD_SCHEMA and proof["profile"] == PROFILE
        and proof["stage"] == stage and same(proof["source"], selected.checkout)
        and proof["source_map_sha256"] == digest(source_raw)
        and proof["request_sha256"] == digest(request_raw)
        and proof["native_sha256"] == digest(files[stage + "-native.json"])
        and type(proof["native_calls"]) is int and proof["native_calls"] == len(roles)
        and proof["interrupted"] is interrupted, "whole original native construction proof required")
    require(type(request) is dict and type(request.get("inputs")) is dict
        and same(request, request_value(stage, selected, manifest, source_raw, request["inputs"],
                                        interrupted=interrupted)), "original stage request differs")
    generation.validate_owner(proof["owner"], interrupted=interrupted)
    owner_raw = files[stage + "-owner.json"]
    require(digest(owner_raw) == proof["owner"]["receipt_sha256"]
        and same(module._decode(owner_raw), {k: v for k, v in proof["owner"].items()
            if k not in ("receipt_sha256", "supervisor_returncode")}), "original native owner changed")
    folder = object_install.canonical_external_directory(proof["native_directory"])
    process = object_install.check_owned_request(folder, "owner.json", "child", proof["owner"],
        ["-I", "-S", "-B", str(ROOT / BUILDER), "--output", str(folder),
         "--child", "--stage", stage, "--request-sha256", digest(request_raw)], 20, captures)
    for installed, original in ((stage + "-request.json", "request.json"),
            (stage + "-native.json", "interrupted-native.json" if interrupted else "native-result.json"),
            (stage + "-owner.json", "owner.json")):
        require(captures.take(folder / original, maximum=LIMIT) == files[installed],
                "retained stage differs from its original physical file")
    require(captures.take(folder / "child.stderr.raw", maximum=LIMIT) == b"", "original child stderr must be empty")
    sources, products = {}, {}
    image = captures.take(selected.base_path.parent / "object-compiler.image.bin",
                          object_install.OBJECT_IMAGE_SHA, LIMIT)
    expected = {"object-compiler.image.bin": image}
    for role in roles:
        prefix, source_path, schema = ROLES[role]
        source = captures.take(ROOT / source_path, maximum=LIMIT)
        require(files[prefix + ".input.bin"] == source, "complete original owner source changed")
        expected[prefix + ".input.bin"] = sources[role] = source
        products[role] = files[prefix + ".image.bin"]
        require(same(module._decode(files[prefix + ".manifest.json"]), {"schema": schema,
            "source_sha256": digest(source), "image_path": prefix + ".image.bin",
            "image_sha256": digest(products[role]), "compiler_sha256": object_install.OBJECT_IMAGE_SHA}),
            "owner manifest differs from this actual object compilation")
    for name, raw in expected.items():
        require(captures.take(folder / name, request["inputs"][name], LIMIT) == raw,
                "original native compiler input was substituted")
    check_native(stage, request_raw, native, process, products, sources, captures, folder)
    if interrupted:
        require(not (folder / "native-result.json").exists(),
                "interrupted native owner published a successful native marker")
    return proof


def check_controller(files, selected, manifest, binding, captures):
    from experiments.hia_compiler_modules_v9_generations import run as generation
    require(type(binding) is dict and set(binding) == {"directory", "owner", "report_sha256"}
        and module._digest(binding["report_sha256"]), "closed completed controller binding required")
    generation.validate_owner(binding["owner"], seconds=180)
    folder = object_install.canonical_external_directory(binding["directory"])
    request = object_install.check_owned_request(folder, "controller-owner.json", "controller", binding["owner"],
        ["-I", "-S", "-B", str(ROOT / BUILDER), "--expected-head", selected.checkout["head"],
         "--object-manifest", str(manifest), "--object-manifest-sha256", selected.sha256,
         "--output", str(folder), "--controller"], 180, captures)
    owner_raw = captures.take(folder / "controller-owner.json", binding["owner"]["receipt_sha256"], LIMIT)
    require(same(module._decode(owner_raw), {k: v for k, v in binding["owner"].items()
        if k not in ("receipt_sha256", "supervisor_returncode")})
        and captures.take(folder / "controller.stderr.raw", maximum=LIMIT) == b"",
        "completed original controller files changed")
    report = module._decode(captures.take(folder / "report.json", binding["report_sha256"], LIMIT))
    owners = {stage: module._decode(files[stage + "-build.json"])["owner"] for stage in STAGES}
    require(type(report) is dict and set(report) == {"schema", "profile", "status", "native_calls",
        "source", "object_manifest", "object_manifest_sha256", "owners", "installed", "prepared_files",
        "original_owned_storage_reconciled_after_ECHILD", "production_activated", "public_resource_exports_enabled"}
        and report["schema"] == BUILD_SCHEMA and report["profile"] == PROFILE
        and report["status"] == "COMPLETE_OBJECT_JSON_CORE_INSTALLATION_PREPARED"
        and type(report["native_calls"]) is int and report["native_calls"] == 3
        and same(report["source"], selected.checkout) and report["object_manifest"] == str(manifest)
        and report["object_manifest_sha256"] == selected.sha256 and same(report["owners"], owners)
        and report["installed"] is False and report["production_activated"] is False
        and report["public_resource_exports_enabled"] is False
        and report["original_owned_storage_reconciled_after_ECHILD"] is True
        and type(report["prepared_files"]) is dict and set(report["prepared_files"]) == set(FILES),
        "whole completed controller must precede installation publication")
    require(type(binding["owner"].get("qualification_pid")) is int
        and binding["owner"]["qualification_pid"] > 0, "actual controller PID required")
    previous = None
    for stage in STAGES:
        owner = owners[stage]
        require(type(owner.get("parent_pid")) is int and
            owner["parent_pid"] == binding["owner"]["qualification_pid"],
            "native stage belongs to another controller")
        process = module._decode(captures.take(Path(module._decode(files[stage + "-build.json"])["native_directory"])
            / "owner.json.request.json", owner["request_sha256"], 65536))
        require(request["started_ns"] <= process["started_ns"] < process["deadline_ns"] <= request["deadline_ns"],
                "native stage lies outside the original controller interval")
        if previous is not None:
            require(previous <= process["started_ns"], "native stages were reordered")
        previous = max(row["native_finished_ns"] for row in module._decode(files[stage + "-native.json"])["observations"])
    for name, raw in files.items():
        require(same(report["prepared_files"][name], {"bytes": len(raw), "sha256": digest(raw)})
            and captures.take(folder / "prepared-files" / name, maximum=LIMIT) == raw,
            "prepared file differs from the completed controller: " + name)
    return report


def check_identity(value, object_identity):
    """Consume the closed installed identity without executing or mapping code."""
    fields = {"schema", "profile", "manifest_sha256", "source_map_sha256", "qualification", "scope",
        "module_installation", "native_helpers_sha256", "private_json_owner_descriptor_sha256",
        "core_admission", "owner_binding"}
    require(type(value) is dict and set(value) == fields and value["schema"] == SCHEMA
        and value["profile"] == PROFILE and value["qualification"] == "development"
        and same(value["scope"], scope()) and same(value["module_installation"], object_identity)
        and all(module._digest(value[key]) for key in ("manifest_sha256", "source_map_sha256",
            "native_helpers_sha256", "private_json_owner_descriptor_sha256")),
        "closed explicit object/Core/JSON identity required")
    require(type(object_identity) is dict and object_identity.get("schema") == object_install.SCHEMA
        and object_identity.get("profile") == object_install.PROFILE
        and same(object_identity.get("scope"), object_install.scope())
        and type(object_identity.get("complete_object_lineage")) is dict
        and type(object_identity["complete_object_lineage"].get("construction_native_calls")) is int
        and object_identity["complete_object_lineage"]["construction_native_calls"] == 34
        and object_identity["complete_object_lineage"].get("selected_image_sha256") == object_install.OBJECT_IMAGE_SHA,
        "three-owner identity lost its actual complete object compiler")
    owners = value["owner_binding"]
    require(type(owners) is dict and set(owners) == {*(role + "_identity" for role in ROLES), "compiler_sha256"}
        and owners["compiler_sha256"] == object_install.OBJECT_IMAGE_SHA,
        "three owners must bind the actual complete object compiler image")
    identity_fields = {"schema", "host", "manifest_path", "manifest_sha256",
        "source_sha256", "image_path", "image_sha256", "compiler_sha256"}
    for role, (_prefix, source, schema) in ROLES.items():
        identity = owners[role + "_identity"]
        require(type(identity) is dict and set(identity) == identity_fields
            and identity["schema"] == schema and identity["host"] == "linux-x86_64-lp64"
            and all(module._digest(identity[key]) for key in
                ("manifest_sha256", "source_sha256", "image_sha256", "compiler_sha256"))
            and identity["compiler_sha256"] == object_install.OBJECT_IMAGE_SHA
            and all(type(identity[key]) is str and Path(identity[key]).is_absolute()
                and str(Path(identity[key])) == identity[key] for key in ("manifest_path", "image_path")),
            "closed actual owner identity required: " + role)
    require(same(value["core_admission"], owners["core_admission_identity"]),
            "Core helper and private raw intake differ")
    return owners



class CompleteObjectCoreJsonSelection:
    def __init__(self, path, expected_sha256):
        path = Path(path)
        require(path.is_absolute() and path.resolve(strict=True) == path and path.name == MANIFEST_NAME
            and path.parent.name == "installation-files" and ROOT not in path.parents
            and module._digest(expected_sha256), "completed external manifest and exact operator pin required")
        manifest = module._read(path, module.MANIFEST_LIMIT)
        require(digest(manifest.raw) == expected_sha256, "outer manifest differs from its operator pin")
        value = module._decode(manifest.raw)
        check_header(value)
        self.object_manifest = Path(value["object_manifest"])
        self.captures = object_install.Captures()
        self.captures.take(self.object_manifest, value["object_manifest_sha256"], module.MANIFEST_LIMIT)
        self.module_selection = object_install.CompleteObjectSelection(
            self.object_manifest, value["object_manifest_sha256"])
        require(same(value["checkout"], self.module_selection.checkout), "object and three-owner sources differ")
        self.root, self.value, self.sha256 = path.parent, value, expected_sha256
        self.compiler_sha256 = object_install.OBJECT_IMAGE_SHA
        self.snapshots = [(manifest, module.MANIFEST_LIMIT)]
        files = {}
        for name in FILES:
            item = module._read(self.root / name, LIMIT)
            require(same(value["files"][name], {"bytes": len(item.raw), "sha256": digest(item.raw)}),
                    "selected three-owner artifact differs: " + name)
            files[name] = item.raw
            self.snapshots.append((item, LIMIT))
        require(sum(map(len, files.values())) <= 8 << 20, "three-owner installation exceeds its finite bound")
        source_raw, _sources = capture_sources()
        require(files["source-map.json"] == source_raw and value["source_map_sha256"] == digest(source_raw)
            and source_raw == module._read(self.module_selection.base_path.parent / "source-map.json", LIMIT).raw,
            "all selected source rosters must be identical")
        for stage in STAGES:
            check_stage(files, stage, self.module_selection, self.object_manifest, self.captures)
        check_controller(files, self.module_selection, self.object_manifest, value["controller"], self.captures)
        manifests = {role: files[prefix + ".manifest.json"] for role, (prefix, _source, _schema) in ROLES.items()}
        require(files["core-helpers.json"] == wire(core_install.helper_value(digest(manifests["core_admission"])))
            and files["private-json-owners.json"] == wire(descriptor(manifests)),
            "closed single-Core helper or private three-owner descriptor differs")
        self.core_manifest_path = self.root / "core-admission.manifest.json"
        self.core_manifest = module._decode(manifests["core_admission"])
        self.json_manifests = {role: module._decode(manifests[role]) for role in ("json_decode", "json_canonical")}
        self.helper_path, self.helper_sha256 = self.root / "core-helpers.json", digest(files["core-helpers.json"])
        self._fixed_module_selection = self.module_selection
        self._preimage = wire(self._metadata())
        self.check()

    def _metadata(self):
        return {"manifest": self.value, "core": self.core_manifest, "json": self.json_manifests,
            "compiler_sha256": self.compiler_sha256, "root": str(self.root),
            "object_manifest": str(self.object_manifest), "core_manifest_path": str(self.core_manifest_path),
            "helper_path": str(self.helper_path), "helper_sha256": self.helper_sha256}

    def check_json_files(self):
        require(self.module_selection is self._fixed_module_selection
            and wire(self._metadata()) == self._preimage, "three-owner selection metadata changed")
        for prior, maximum in self.snapshots:
            require(module._read(prior.path, maximum) == prior, "three-owner selected file changed")
        self.captures.recheck()

    def check(self):
        self.module_selection.check()
        self.check_json_files()

    def owner_identities(self):
        result = {"compiler_sha256": self.compiler_sha256}
        for role, (prefix, _source, _schema) in ROLES.items():
            value = self.core_manifest if role == "core_admission" else self.json_manifests[role]
            result[role + "_identity"] = {"schema": value["schema"], "host": "linux-x86_64-lp64",
                "manifest_path": str(self.root / (prefix + ".manifest.json")),
                "manifest_sha256": self.value["files"][prefix + ".manifest.json"]["sha256"],
                "source_sha256": value["source_sha256"], "image_path": str(self.root / value["image_path"]),
                "image_sha256": value["image_sha256"], "compiler_sha256": value["compiler_sha256"]}
        return deepcopy(result)

    def _identity_fields(self, module_identity):
        return deepcopy({"schema": SCHEMA, "profile": PROFILE, "manifest_sha256": self.sha256,
            "source_map_sha256": self.value["source_map_sha256"], "qualification": "development",
            "scope": scope(), "module_installation": module_identity,
            "native_helpers_sha256": self.helper_sha256,
            "private_json_owner_descriptor_sha256": self.value["files"]["private-json-owners.json"]["sha256"],
            "core_admission": self.owner_identities()["core_admission_identity"],
            "owner_binding": self.owner_identities()})

    def identity(self):
        self.check()
        return self._identity_fields(self.module_selection._identity_fields())


class CompleteObjectCoreJsonProducer(json_install.ModuleV9GenerationJsonProducer):
    """Reuse the original per-call Core and raw JSON seals, with a new selector."""
    def __init__(self, manifest, manifest_sha256):
        self.json_composition = CompleteObjectCoreJsonSelection(manifest, manifest_sha256)
        self.composition = self.json_composition
        self.module_selection = self.composition.module_selection
        module.SelfhostProducer.__init__(self, self.module_selection.base_path,
                                        self.module_selection.value["compiler_manifest_sha256"])
        self.binding = self.core_image = self.json_owner = None
        self.owner = (os.getpid(), threading.get_ident())
        self.observation_scope, self.sequence = uuid4().hex, 0

    def check_selection(self):
        require(self.json_composition is self.composition,
                "complete-object Core and JSON selections no longer share original custody")
        core_install.ModuleV9CoreProducer.check_selection(self)
        if self.json_owner is not None:
            self.json_owner.check_state()

    def description(self):
        # This profile owns one shared Core/JSON composition. Build its pure
        # identity fields between complete entry and exit custody checks; do not
        # re-admit the same history only to copy an already assembled identity.
        self.check_selection()
        value = module.SelfhostProducer.description(self)
        module_identity = self.module_selection._identity_fields()
        composition_identity = self.composition._identity_fields(module_identity)
        value["module_installation"] = module_identity
        value["native_core_installation"] = composition_identity
        value["native_json_installation"] = deepcopy(composition_identity)
        self.check_selection()
        return value

    def check_raw_core_intake(self, observation, raw, program, artifact_ref):
        from .hia_agent_store import reject
        self.check_selection()
        try:
            self.require_core(program)
            validate_intake(observation, raw, program.canonical_bytes, artifact_ref,
                            self.json_composition.owner_identities(), profile=PROFILE)
        except (ValueError, SelfhostBuildRejected) as exc:
            reject("E_HIA_RECEIPT_BINDING", str(exc), "verification")


@contextmanager
def complete_object_core_json_scope(manifest, manifest_sha256):
    require(COMPILER_PRODUCER.get() is None, "another compiler producer is selected")
    producer = CompleteObjectCoreJsonProducer(manifest, manifest_sha256)
    with core_install.helpers.native_helpers_scope(
            str(producer.composition.helper_path), producer.composition.helper_sha256) as binding:
        producer.bind(binding)
        token = COMPILER_PRODUCER.set(producer)
        try:
            with private_owner_scope(producer, profile=PROFILE):
                yield producer
                producer.check_selection()
        finally:
            COMPILER_PRODUCER.reset(token)
