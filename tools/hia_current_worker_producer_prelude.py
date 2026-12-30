"""Admit current native producers and publish explicit prepared product names.

This reader does not execute a native product. It binds original current-source
build reports to their complete child requests, streams, buffers and published
files. The caller must retain ordinary Git admission and its original owner.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

ROOT = Path(__file__).resolve().parents[1]
READER = "tools/hia_current_worker_producer_prelude.py"
CAPACITY = 1 << 20
LIMITS = {"address_bytes": 256 << 20, "core_dumpable": False,
          "cpu_seconds": 10, "output_capacity": CAPACITY,
          "stack_bytes": 8 << 20, "workspace_bytes": CAPACITY}
SUFFIXES = (".input.bin", ".output.bin", ".request.json", ".stdout.log",
            ".stderr.log", ".receipt.json", ".image.bin")
SCHEMA = "hepta.hia.current-worker-producer-admission.v2"
SCOPE = {"worker_installation_qualified": False, "worker_request_qualified": False,
         "worker_recovery_qualified": False, "native_executions_during_admission": 0,
         "original_receipts_rewritten": False, "requires_original_process_owner": True}
PREREQUISITES = ("owned-reference", "read-carrier", "artifact-capture")
PREREQUISITE_NAMES = {"owned-reference": "hia-owned-reference-wire",
                      "read-carrier": "hia-agent-read-carrier",
                      "artifact-capture": "hia-agent-artifact-capture"}
PREREQUISITE_FILES = {"owned-reference": "hia-owned-reference-wire-current-flat-v1",
                      "read-carrier": "hia-agent-read-carrier-current-B3-v1",
                      "artifact-capture": "hia-agent-artifact-capture-current-B3-v1"}
MCP_NAMES = ("hia-mcp-job-bridge", "hia-mcp-service", "hia-mcp-service-jobs-v1",
             "hia-mcp-job-control-v1.json", "HIA_JOB_CONTROL_V1_CATALOG_EXTENSION.json")
STAGES = {"prerequisites": "examples/hia_bootstrap/release_stage_current_worker_prerequisites.hiastd",
          "mcp": "examples/hia_bootstrap/release_stage_current_worker_mcp_products.hiastd"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    require(type(raw) is bytes, "complete bytes required")
    return hashlib.sha256(raw).hexdigest()


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def same(left, right):
    try:
        return encoded(left) == encoded(right)
    except (TypeError, ValueError):
        return False


def document(raw):
    def unique(pairs):
        result = {}
        for name, value in pairs:
            require(name not in result, "duplicate producer field: " + name)
            result[name] = value
        return result
    def nonfinite(value):
        raise ValueError("non-finite producer value: " + value)
    require(type(raw) is bytes, "JSON requires captured complete bytes")
    return json.loads(raw, object_pairs_hook=unique, parse_constant=nonfinite)


def pin(path, raw):
    require(type(raw) is bytes, "complete pinned bytes required")
    return {"path": str(path), "bytes": len(raw), "sha256": digest(raw)}


def canonical_path(value, *, fresh=False):
    require(type(value) in (str, Path) or isinstance(value, Path), "explicit path required")
    path = Path(value)
    require(path.is_absolute(), "absolute producer path required")
    if fresh:
        require(path.parent.resolve(strict=True) == path.parent
                and not path.exists() and not path.is_symlink(), "new canonical producer path required")
    else:
        require(path.resolve(strict=True) == path, "canonical producer path required")
    return path


def modules():
    from tools import hia_current_worker_products as products
    from tools import hia_current_worker_controller_products as controller
    from tools import hia_current_worker_job_products as jobs
    from tools import hia_current_worker_manifest as manifest
    return products, controller, jobs, manifest


def read_bounded(capture, path, limit):
    require(type(limit) is int and 0 < limit <= 64 << 20, "original positive file bound required")
    path = canonical_path(path)
    require(path.lstat().st_size <= limit, "input exceeds its original bound")
    retained = getattr(capture, "limits", {}).get(str(path), limit)
    raw = capture.read(path, limit=retained)
    require(len(raw) <= limit, "complete input exceeds its original bound")
    return raw


def current_context(context, compiler, cold_report):
    products, controller, _, manifest = modules()
    capture = controller.Capture()
    try:
        controller.checked_pin(compiler); controller.checked_pin(cold_report)
        root, rows, _ = manifest.core_inputs(capture, context)
        require(root == ROOT == products.compiler_api.ROOT.resolve(strict=True),
                "producer and compiler must belong to the selected Core checkout")
        require(getattr(products.compiler_api, "NATIVE_OBSERVER", None) is None,
                "this producer consumes the original disposable child transport")
        seed, cold = capture.pinned(compiler), capture.pinned(cold_report)
        require(0 < len(seed) <= CAPACITY, "original B3 image capacity exceeded")
        sources = products.admit_cold_build(seed, cold)
        require(type(sources) is dict and sources and READER in sources,
                "complete matching cold and current reader required")
        for name, expected in sources.items():
            manifest.relative_name(name)
            require(name in rows and rows[name]["sha256"] == expected,
                    "cold input is absent from the actual source tree: " + name)
            raw = capture.read(root / name)
            row = rows[name]
            require(len(raw) == row["bytes"] and digest(raw) == expected
                    and hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == row["blob"],
                    "complete cold source bytes differ: " + name)
        require(same(products.compiler_api.source_manifest(), sources),
                "current cold source domain differs")
        return capture, root, rows, sources, seed, cold
    except BaseException:
        capture.close()
        raise


def native_stage(capture, folder, label, predecessor, predecessor_bytes, source, runner_sha256,
                 *, observation=False, extension=".image.bin"):
    """Read the original compile invocation without dispatching another child."""
    require(type(label) is str and label and all(c in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for c in label),
            "fixed native stage label required")
    require(type(observation) is bool and extension in (".image.bin", ".bundle.bin", ".elf"),
            "explicit original compile variant required")
    folder, predecessor = canonical_path(folder), canonical_path(predecessor)
    require(type(source) is bytes and 0 < len(source) <= CAPACITY,
            "original native input capacity exceeded")
    require(type(predecessor_bytes) is bytes and 0 < len(predecessor_bytes) <= CAPACITY
            and read_bounded(capture, predecessor, CAPACITY) == predecessor_bytes,
            "original compiler or packer changed")
    suffixes = (*SUFFIXES[:-1], extension)
    paths = {suffix: folder / (label + suffix) for suffix in suffixes}
    raw = {suffix: read_bounded(capture, path, CAPACITY) for suffix, path in paths.items()}
    request, child, receipt = (document(raw[suffix]) for suffix in
                               (".request.json", ".stdout.log", ".receipt.json"))
    wanted = {"format": "flat-x86-64", "image": str(predecessor),
              "image_sha256": digest(predecessor_bytes), "source": str(paths[".input.bin"]),
              "source_sha256": digest(source), "capacity": CAPACITY,
              "workspace_size": CAPACITY, "workspace_fill": 0,
              "output": str(paths[".output.bin"])}
    extra = {"case", "input_sha256", "input_bytes", "artifact_sha256", "format",
             "runner_sha256", "wall_elapsed_ns", "produced_image", "produced_bytes", "produced_sha256"}
    captured_observation = None
    if observation:
        from tools import hia_selfhost_compiler_observation as observer
        captured_observation = observer.capture(predecessor_bytes, source)
        wanted["compiler_function_observation"] = captured_observation.request
        extra.add("compiler_function_observation")
        path = folder / (label + ".compiler-workspace.bin")
        paths[".compiler-workspace.bin"] = path
        raw[".compiler-workspace.bin"] = read_bounded(capture, path, CAPACITY)
    image = raw[extension]
    require(same(request, wanted) and type(child) is dict and type(receipt) is dict
            and set(receipt) == set(child) | extra
            and all(same(receipt[k], v) for k, v in child.items())
            and receipt.get("case") == label and receipt.get("status") == "returned"
            and type(receipt.get("abi_status")) is int and receipt["abi_status"] == 0
            and type(receipt.get("core_u32")) is int and receipt["core_u32"] == len(image)
            and 0 < len(image) <= CAPACITY
            and type(receipt.get("result_u64")) is int and receipt["result_u64"] == len(image)
            and receipt.get("return_encoding") == "zero-extended-u32"
            and receipt.get("source_unchanged") is True
            and type(receipt.get("forbidden_compiler_modules_loaded")) is list
            and receipt["forbidden_compiler_modules_loaded"] == []
            and same(receipt.get("limits"), LIMITS)
            and receipt.get("source_sha256") == receipt.get("input_sha256") == digest(source)
            and type(receipt.get("input_bytes")) is int and receipt["input_bytes"] == len(source)
            and receipt.get("artifact_sha256") == receipt.get("image_sha256") == digest(predecessor_bytes)
            and receipt.get("format") == "flat-x86-64"
            and receipt.get("runner_sha256") == runner_sha256
            and type(receipt.get("wall_elapsed_ns")) is int
            and 0 < receipt["wall_elapsed_ns"] < 20_000_000_000
            and receipt.get("produced_image") == str(paths[extension])
            and type(receipt.get("produced_bytes")) is int and receipt["produced_bytes"] == len(image)
            and receipt.get("produced_sha256") == digest(image)
            and raw[".input.bin"] == source and raw[".stderr.log"] == b""
            and len(raw[".output.bin"]) == CAPACITY
            and raw[".output.bin"][:len(image)] == image
            and raw[".output.bin"][len(image):] == b"\xa5" * (CAPACITY - len(image))
            and receipt.get("output_sha256") == digest(raw[".output.bin"]),
            "original native request, complete streams, bounds or image relationship differs")
    if observation:
        verified = observer.verify(folder, label, captured_observation, receipt, source, raw[".output.bin"])
        require(same(receipt["compiler_function_observation"], verified),
                "original owned ABI observation differs from current complete verification")
    return paths[extension], image, receipt, {suffix: pin(path, raw[suffix]) for suffix, path in paths.items()}


def _closed_product(capture, reference, before, after, *, mode=0o500):
    _, controller, _, _ = modules()
    controller.checked_pin(reference)
    require(type(before) is dict and same(before, after) and set(after) == {reference["path"]},
            "single actual producer output closure required")
    row = after[reference["path"]]
    require(type(row) is dict and set(row) == {"path", "bytes", "sha256", "mode", "physical"}
            and same({k: row[k] for k in ("path", "bytes", "sha256")}, reference)
            and type(row["mode"]) is int and row["mode"] == mode,
            "producer output pin or exact mode differs")
    raw = capture.pinned(reference)
    identity = capture.held[reference["path"]][1]
    require(same(identity, row["physical"]) and stat.S_IMODE(identity["st_mode"]) == mode,
            "producer output physical custody differs")
    return raw


def _implementation(capture, sources, names):
    result = {}
    for name in names:
        path = ROOT / name
        raw = capture.read(path)
        require(sources.get(name) == digest(raw), "producer implementation is outside matching cold: " + name)
        result[str(path)] = {"bytes": len(raw), "sha256": digest(raw)}
    return result


def _materials(capture, context, role):
    products, _, _, _ = modules()
    require(role in PREREQUISITES, "explicit current prerequisite required")
    sources = {}
    for name in products.ROLE_INPUTS[role]:
        raw = capture.read(ROOT / name)
        sources[name] = {**pin(ROOT / name, raw),
            "blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest(),
            "origin_commit": context["core"]["head"]}
    return {"schema": products.MATERIAL_SCHEMA, "sources": sources}


def build_one(role, output, context, compiler, cold_report):
    """Run the unchanged original current prerequisite producer once."""
    products, _, _, _ = modules()
    capture, root, rows, sources, seed, cold = current_context(context, compiler, cold_report)
    output = canonical_path(output, fresh=True)
    require(not output.is_relative_to(ROOT), "product output overlaps Core")
    output.mkdir(mode=0o700)
    try:
        material = _materials(capture, context, role)
        require(all(sources.get(name) == row["sha256"] for name, row in material["sources"].items()),
                "prerequisite material is outside current cold source")
        ref = products.json_new(output / "MATERIALS.json", material)
        require(capture.pinned(ref) == encoded(material), "source material publication differs")
        return products.build(output / "native", Path(compiler["path"]), compiler["sha256"],
            Path(cold_report["path"]), cold_report["sha256"], Path(ref["path"]), ref["sha256"], [role])
    finally:
        capture.close()
        require(same(products.compiler_api.source_manifest(), sources), "complete current source changed")


def _replay_prerequisite(capture, root, context, compiler, cold_report, sources, seed, cold, role):
    products, _, _, _ = modules()
    root = canonical_path(root)
    require(not root.is_relative_to(ROOT) and {p.name for p in root.iterdir()} == {"MATERIALS.json", "native"},
            "closed original prerequisite build root required")
    folder = canonical_path(root / "native")
    material_raw = capture.read(root / "MATERIALS.json")
    material = document(material_raw)
    require(same(material, _materials(capture, context, role)),
            "original materials must bind the current source and commit")
    inventory = products.select_materials(material_raw, [role])
    actual_sources = {name: capture.read(row["path"], expected=row) for name, row in inventory.items()}
    require(all(sources.get(name) == digest(raw) for name, raw in actual_sources.items()),
            "prerequisite source is outside the matching cold domain")
    recorded = document(capture.read(folder / "BUILD.json"))
    trace, stage_files = {"native_invocations": []}, {}
    runner = digest(capture.read(products.compiler_api.CHILD))

    class ReadOriginal(products.NativeBuild):
        def compile(self, label, source, *, image=None, observe=False):
            selected = self.compiler if image is None else image
            predecessor = read_bounded(capture, selected, CAPACITY)
            path, raw, receipt, files = native_stage(capture, folder, label, selected,
                predecessor, source, runner, observation=observe)
            stage_files[label] = files
            self.report["native_invocations"].append({"label": label,
                "kind": "native-compile" if image is None else "native-pack",
                "compiler_or_packer": str(selected), "input_sha256": digest(source),
                "input_bytes": len(source), "completed": True, "receipt": receipt})
            return path, raw, receipt

    native = ReadOriginal(folder, Path(compiler["path"]), seed, actual_sources, trace)
    methods = {"owned-reference": native.owned_reference, "read-carrier": native.read_carrier,
               "artifact-capture": native.artifact_capture}
    product, details = methods[role]()
    product_path = folder / PREREQUISITE_FILES[role]
    ref = pin(product_path, product)
    require(capture.pinned(ref) == product, "complete prerequisite product differs")
    product_record = {**ref, "mode": 0o500, "physical": capture.held[str(product_path)][1]}
    require(stat.S_IMODE(product_record["physical"]["st_mode"]) == 0o500,
            "original prerequisite product mode differs")
    closed = {str(product_path): product_record}
    implementation_paths = ("tools/hia_current_worker_products.py", "tools/hia_current_worker_owned_abi.py")
    if role == "artifact-capture":
        implementation_paths += ("tools/hia_current_worker_artifact_capture.py",)
    impl = _implementation(capture, sources, implementation_paths)
    expected = {"schema": products.BUILD_SCHEMA, "status": "PASS_CURRENT_NATIVE_PRODUCTS",
        "selected": [role], "native_invocations": trace["native_invocations"],
        "products": {role: {"file": product_record, "build": details}}, "closure_errors": [],
        "historical_compiler_or_binary_consumed": False, "legacy_v95_guard_qualified": False,
        "worker_release_qualified": False, "worker_installation_qualified": False,
        "worker_request_qualified": False, "worker_recovery_qualified": False,
        "builder_sources": impl, "compiler_sha256": digest(seed), "cold_report_sha256": digest(cold),
        "current_cold_sources": {name: {"bytes": len(capture.read(ROOT / name)), "sha256": value}
                                 for name, value in sources.items()},
        "material_manifest_sha256": digest(material_raw), "materials": inventory,
        "outputs_before": closed, "outputs_after": closed, "outputs_closed": True,
        "complete": True, "native_invocations_started": len(trace["native_invocations"]),
        "native_invocations_completed": len(trace["native_invocations"])}
    require(same(recorded, expected), "complete original prerequisite build report differs")
    wanted = {"BUILD.json", product_path.name}
    for files in stage_files.values():
        wanted.update(Path(row["path"]).name for row in files.values())
    require({p.name for p in folder.iterdir()} == wanted, "original prerequisite build membership differs")
    return ref, {"root": str(root), "original_report": pin(folder / "BUILD.json", capture.read(folder / "BUILD.json")),
                 "original_admission": recorded, "original_stages": stage_files}


@dataclass(frozen=True)
class AdmittedProducts:
    kind: str
    context: dict
    compiler: dict
    cold_report: dict
    capture: object
    sources: dict
    records: dict
    metadata: dict
    report: dict

    def recheck(self):
        self.capture.close()
        require(same(modules()[0].compiler_api.source_manifest(), self.sources),
                "complete producer source closure changed")

    def prelude(self):
        from tools.hia_release_prelude_recipe import PreludeRecipe
        require(self.kind in STAGES, "explicit prepared consumer kind required")
        self.recheck()
        r = PreludeRecipe()
        declared = {**self.records, **{name: {"bytes": len(raw), "sha256": digest(raw)}
                                      for name, raw in self.metadata.items()}}
        expected = tuple(PREREQUISITE_NAMES.values()) if self.kind == "prerequisites" else MCP_NAMES
        require(set(declared) == set(expected), "complete closed logical product set required")
        for name in expected:
            ref = declared[name]
            value = r.import_product("current-producer-" + name)
            r.node(8, (r.length(value), r.q(ref["bytes"])))
            r.node(9, (value,), bytes.fromhex(ref["sha256"]))
            r.publish(name, value, ref["sha256"])
        self.recheck()
        return r


def admit_prerequisites(context, compiler, cold_report, producers):
    require(type(producers) is dict and set(producers) == set(PREREQUISITES),
            "all three actual prerequisite producer roots required")
    capture, root, rows, sources, seed, cold = current_context(context, compiler, cold_report)
    try:
        records, evidence = {}, {}
        for role in PREREQUISITES:
            reference, detail = _replay_prerequisite(capture, producers[role], context,
                compiler, cold_report, sources, seed, cold, role)
            records[PREREQUISITE_NAMES[role]] = reference
            evidence[role] = detail
        report = {"schema": SCHEMA, "kind": "prerequisites", "context": context,
            "compiler": compiler, "cold_report": cold_report, "producer_config": producers,
            "original_producers": evidence, "products": records, "metadata": {}, **SCOPE}
        selected = AdmittedProducts("prerequisites", context, compiler, cold_report,
            capture, sources, records, {}, report)
        selected.recheck()
        return selected
    except BaseException:
        capture.close()
        raise


def _reader_source_snapshot(authority, early):
    """Observe this reader's own source set without reusing a producer's set."""
    manifest = modules()[3]
    require(all(same(authority.pins.get(name), value) for name, value in early.items()),
            "early current source snapshot is absent from the complete loaded source closure")
    result = dict(early)
    for name, module in sorted(tuple(sys.modules.items())):
        value = getattr(module, "__file__", None)
        if value is None:
            continue
        path = Path(value)
        if path.is_absolute() and path.is_relative_to(authority.root):
            relative = path.relative_to(authority.root).as_posix()
            manifest._current(authority.capture, authority.root, authority.rows, relative, result)
    return dict(sorted(result.items()))


def _producer_source_observation(capture, folder, reported, role, context, variant,
                                 compiler, cold_report, reader_sources):
    """Read the producer's separately retained final observation and every source."""
    _, _, jobs, manifest = modules()
    require(reported.get("schema") == jobs.SCHEMA,
            "explicit v2 original job producer report with source observation required")
    required = {"loaded_source_observation", "loaded_source_observation_before",
                "loaded_source_observation_after", "loaded_source_observation_closed"}
    require(required.issubset(reported) and reported["loaded_source_observation_closed"] is True,
            "complete original producer source observation required")
    reference = reported["loaded_source_observation"]
    require(type(reference) is dict and reference.get("path") == str(folder / jobs.SOURCE_OBSERVATION_NAME),
            "fixed original producer source observation path required")
    raw = _closed_product(capture, reference, reported["loaded_source_observation_before"],
                          reported["loaded_source_observation_after"], mode=0o400)
    observation = document(raw)
    require(type(observation) is dict and type(observation.get("loaded_current_source_pins")) is dict,
            "complete producer source observation document required")
    root, rows, _ = manifest.core_inputs(capture, context)
    require(root == ROOT and str(root) == variant["core_root"],
            "producer observation belongs to another Core")
    loaded = {}
    for name, value in observation["loaded_current_source_pins"].items():
        jobs.source_pin(value)
        manifest._current(capture, root, rows, name, loaded)
        require(same(loaded[name], value), "original producer source observation pin differs from Core")
    expected = jobs.source_observation_document(variant, role, compiler["sha256"],
                                                cold_report["sha256"], loaded)
    require(same(observation, expected), "complete producer source observation document differs")
    require(same(reported.get("loaded_current_source_pins"), loaded),
            "reported producer source set differs from its original observation")
    require(all(same(reader_sources.get(name), value)
                for name, value in variant["current_source_pins"].items()),
            "reader lost an early current source declaration")
    closed = {reference["path"]: {**reference, "mode": 0o400,
                                  "physical": capture.held[reference["path"]][1]}}
    return loaded, {"loaded_source_observation": reference,
                    "loaded_source_observation_before": closed,
                    "loaded_source_observation_after": closed,
                    "loaded_source_observation_closed": True}


def _controller_report(capture, reference, family, role, context, compiler, cold_report,
                       sources, seed, cold, plan, variant, generated, dependencies, loaded_sources):
    """Rebuild the current producer's complete report from retained original files."""
    products, base, jobs, _ = modules()
    base.checked_pin(reference)
    folder = canonical_path(Path(reference["path"]).parent)
    require(Path(reference["path"]).name == "BUILD.json" and not folder.is_relative_to(ROOT),
            "original current controller build report required")
    reported_raw = capture.pinned(reference)
    reported = document(reported_raw)
    require(type(reported) is dict and role in base.PRODUCTS and family in ("base", "current-jobs"),
            "closed current controller producer selection required")
    selected = family == "current-jobs"
    actual_module = jobs if selected else base
    producer_sources, observation_fields = ({}, {})
    if selected:
        producer_sources, observation_fields = _producer_source_observation(
            capture, folder, reported, role, context, variant, compiler, cold_report, loaded_sources)
    spec = base.checked_spec(plan, role)
    runner = digest(capture.read(products.compiler_api.CHILD))
    invocations, stages = [], {}

    def compile_original(label, source):
        path, image, receipt, files = native_stage(capture, folder, label,
            Path(compiler["path"]), seed, source, runner)
        base.validate_compile_receipt(receipt, source, digest(seed), image)
        stages[label] = files
        invocations.append({"label": label, "kind": "native-compile",
            "compiler_or_packer": compiler["path"], "input_sha256": digest(source),
            "input_bytes": len(source), "completed": True, "receipt": receipt})
        return image, {"source_pin": base.pin(source), "object": pin(path, image), "receipt": receipt}

    def current_source(which, name):
        if selected:
            return jobs.selected_source(capture, variant, generated, which, name)
        source = plan["products"][which]["part_sources"][name]
        return capture.read(ROOT / source, expected=plan["source_pins"][source])

    recomposed, embedded = {}, {}
    if role == "service":
        require(set(dependencies) == {"bridge", "audit"}, "both fully admitted dependency products required")
        for dependency in ("bridge", "audit"):
            dependency_ref, dependency_raw = dependencies[dependency]
            dependency_spec = base.checked_spec(plan, dependency)
            objects, object_records = {}, {}
            for index, name in enumerate(dependency_spec["roles"]):
                source = current_source(dependency, name)
                image, record = compile_original("dependency-%s-%02d" % (dependency, index), source)
                objects[name] = image
                if selected:
                    object_records[name] = {"selected_source": variant["selected_parts"][dependency][name], **record}
                else:
                    source_name = dependency_spec["part_sources"][name]
                    object_records[name] = {"source": source_name, **record}
            wire, parts = base.frame(plan, dependency, objects, {})
            locations = base.inspect_product(plan, dependency, parts, dependency_raw)
            evidence = {"construction_evidence": "fresh-original-B3-compilation-and-whole-byte-comparison",
                "objects": object_records, "frame": base.pin(wire), "role_locations": locations,
                "complete_expected_elf": base.pin(base.expected_product(plan, dependency, parts)),
                "matched_producer_output": dependency_ref, "receipt_alone_admits_source_to_bytes": False}
            if selected:
                evidence.update(selected_variant=jobs.PROFILE, base_geometry_qualifies_variant=False)
            recomposed[dependency], embedded[dependency] = evidence, dependency_raw
    else:
        require(not dependencies, "unrequested controller dependency")

    objects, records = {}, {}
    if selected:
        for index, name in enumerate(n for n in spec["roles"] if n in spec["part_sources"]):
            image, record = compile_original("current-jobs-%02d" % index, current_source(role, name))
            objects[name] = image
            records[name] = {"selected_source": variant["selected_parts"][role][name], **record}
        packer_source = capture.read(ROOT / spec["packer"], expected=plan["source_pins"][spec["packer"]])
        packer, packer_record = compile_original("current-packer", packer_source)
    else:
        compiled = {}
        for index, name in enumerate(dict.fromkeys((*spec["part_sources"].values(), spec["packer"]))):
            source = capture.read(ROOT / name, expected=plan["source_pins"][name])
            image, record = compile_original("controller-%02d" % index, source)
            compiled[name] = image
            records[name] = {"source": record["source_pin"], "object": record["object"], "receipt": record["receipt"]}
        objects = {name: compiled[path] for name, path in spec["part_sources"].items()}
        packer = compiled[spec["packer"]]
    wire, parts = base.frame(plan, role, objects, embedded)
    product = base.expected_product(plan, role, parts)
    product_path = folder / actual_module.PRODUCT_NAMES[role]
    product_ref = pin(product_path, product)
    require(capture.pinned(product_ref) == product, "entire current controller ELF differs from its actual objects")
    identity = capture.held[str(product_path)][1]
    require(stat.S_IMODE(identity["st_mode"]) == 0o500, "current controller output mode differs")
    closed = {str(product_path): {**product_ref, "mode": 0o500, "physical": identity}}
    locations = base.inspect_product(plan, role, parts, product)
    calls = [{"case": "accepted", "input": base.pin(wire), "return_u32": len(product), "output": base.pin(product)}]
    calls.extend({"case": label, "input": base.pin(data), "return_u32": 0xffffffff, "output": base.pin(b"")}
                 for label, data in base.malformed_frames(role, wire))
    common = {"schema": actual_module.SCHEMA, "profile": actual_module.PROFILE, "role": role,
        "status": "PASS_CURRENT_NATIVE_JOB_CONTROL_PRODUCT" if selected else "PASS_CURRENT_NATIVE_CONTROLLER_PRODUCT",
        "native_invocations": invocations, "native_packer_calls": calls, "closure_errors": [],
        "historical_binary_consumed": False, "host_assembler_in_product": False,
        "source_admission_scope": modules()[3].source_admission_scope(),
        **{name: False for name in actual_module.QUALIFICATION_FLAGS},
        "core": context["core"]["head"], "core_tree": context["core"]["tree"],
        "compiler_sha256": digest(seed), "cold_report_sha256": digest(cold),
        "cold_source_count": len(sources), "objects": records, "product": product_ref,
        "role_locations": locations, "original_compiler_seconds": 20,
        "original_compiler_image_capacity": CAPACITY,
        "separate_native_composition_capacity": spec["output_capacity"],
        "native_object_compilations": len(invocations), "native_rejections": len(calls) - 1,
        "outputs_before": closed, "outputs_after": closed, "outputs_closed": True, "complete": True}
    if role == "service":
        common["dependency_recompilations"] = recomposed
    if selected:
        implementation = {}
        for name in jobs.IMPLEMENTATIONS:
            rel = name.replace(".", "/") + ".py"
            raw = capture.read(ROOT / rel)
            require(sources.get(rel) == digest(raw), "job producer implementation differs from cold")
            implementation[name] = base.pin(raw)
        authored = {}
        for name, data in sorted(generated.items()):
            path = folder / "authored" / name
            require(capture.read(path) == data, "complete producer-authored policy bytes differ")
            physical = capture.held[str(path)][1]
            require(stat.S_IMODE(physical["st_mode"]) == 0o400, "authored current policy mode differs")
            authored[name] = {**pin(path, data), "mode": 0o400, "physical": physical}
        authored_closed = {row["path"]: row for row in authored.values()}
        common.update(variant=variant, generated_sources=authored, implementation_pins=implementation,
            implementation_paths={name: str(ROOT / (name.replace(".", "/") + ".py")) for name in jobs.IMPLEMENTATIONS},
            historical_receipt_consumed=False, original_catalog_replaced=False, packer=packer_record,
            loaded_current_source_pins=producer_sources, **observation_fields, native_composition_executed=True,
            inputs_closed=True, authored_sources_before=authored_closed,
            authored_sources_after=authored_closed, authored_sources_closed=True)
        jobs.retained_authored_sources(capture, common, variant, generated)
        actual_files = {str(p) for p in (folder / "authored").rglob("*") if not p.is_dir()}
        require(actual_files == set(authored_closed), "authored source membership differs")
    else:
        common.update(plan=plan, builder_sources=_implementation(capture, sources,
            ("tools/hia_current_worker_controller_products.py", "tools/hia_current_worker_products.py",
             "tools/hia_current_worker_manifest.py")))
    require(same(reported, common), "complete original current controller report differs")
    wanted = {"BUILD.json", product_path.name} | ({"authored", jobs.SOURCE_OBSERVATION_NAME} if selected else set())
    for files in stages.values():
        wanted.update(Path(row["path"]).name for row in files.values())
    require({p.name for p in folder.iterdir()} == wanted, "original controller build membership differs")
    _closed_product(capture, product_ref, reported["outputs_before"], reported["outputs_after"])
    return product_ref, product, {"original_report": reference, "original_admission": reported,
                                 "original_stages": stages}


def inspect_mcp_producers(capture, context, compiler, cold_report, sources, seed, cold, producers):
    products, base, jobs, _ = modules()
    require(type(producers) is dict and set(producers) == {"base", "current-jobs"}
            and all(type(rows) is dict and set(rows) == set(base.PRODUCTS) for rows in producers.values()),
            "all six original current MCP producer reports required")
    plan = base.current_plan(capture, context)
    variant, generated, authority = jobs.current_variant(capture, context)
    require(same(plan, variant["base_geometry"]), "current base and job geometries differ")
    retained, evidence = {}, {}
    try:
        authority.close_loaded_sources()
        loaded_sources = _reader_source_snapshot(authority, variant["current_source_pins"])
        require(all(same(loaded_sources.get(name), value)
                    for name, value in variant["current_source_pins"].items()),
                "early current source snapshot is absent from the complete loaded source closure")
        for family in ("base", "current-jobs"):
            admitted, family_evidence = {}, {}
            for role in base.PRODUCTS:
                reference, raw, proof = _controller_report(capture, producers[family][role], family, role,
                    context, compiler, cold_report, sources, seed, cold, plan, variant, generated,
                    admitted if role == "service" else {}, loaded_sources)
                admitted[role] = (reference, raw)
                family_evidence[role] = proof
            retained[family], evidence[family] = admitted, family_evidence
        authority.close_loaded_sources()
        require(same(_reader_source_snapshot(authority, variant["current_source_pins"]), loaded_sources),
                "current job-control author source closure changed")
        return retained, evidence, variant, generated
    finally:
        authority.close_loaded_sources()


def admit_mcp(context, compiler, cold_report, producers):
    capture, root, rows, sources, seed, cold = current_context(context, compiler, cold_report)
    try:
        retained, evidence, variant, generated = inspect_mcp_producers(capture, context,
            compiler, cold_report, sources, seed, cold, producers)
        from tools import generate_hia_worker_install_mcp_profile as author
        _implementation(capture, sources, ("tools/generate_hia_worker_install_mcp_profile.py",))
        metadata, profile_relation = author._artifacts(capture, context, compiler, cold_report,
            sources, producers, retained, evidence, variant, generated)
        require(set(metadata) == set(MCP_NAMES[3:]) and all(type(value) is bytes for value in metadata.values()),
                "both exact current metadata artifacts required")
        records = {MCP_NAMES[0]: retained["base"]["bridge"][0],
                   MCP_NAMES[1]: retained["base"]["service"][0],
                   MCP_NAMES[2]: retained["current-jobs"]["service"][0]}
        report = {"schema": SCHEMA, "kind": "mcp", "context": context,
            "compiler": compiler, "cold_report": cold_report, "producer_config": producers,
            "original_producers": evidence, "products": records,
            "metadata": {name: {"bytes": len(raw), "sha256": digest(raw)} for name, raw in metadata.items()},
            "profile_relation": profile_relation, **SCOPE}
        result = AdmittedProducts("mcp", context, compiler, cold_report, capture, sources, records, metadata, report)
        result.recheck()
        return result
    except BaseException:
        capture.close()
        raise


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--action", choices=("build-prerequisite", "admit-prerequisites", "admit-mcp"), required=True)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--output", type=Path)
    args = p.parse_args(argv)
    cfg = document(args.input.read_bytes())
    shared = {"context", "compiler", "cold_report"}
    if args.action == "build-prerequisite":
        require(type(cfg) is dict and set(cfg) == shared | {"role"} and args.output is not None,
                "explicit single original prerequisite build required")
        report, ref = build_one(output=args.output, **cfg)
        print(json.dumps({"original_report": ref, "status": report["status"]}, sort_keys=True))
    else:
        require(type(cfg) is dict and set(cfg) == shared | {"producers"} and args.output is None,
                "explicit read-only producer admission required")
        selected = (admit_prerequisites if args.action == "admit-prerequisites" else admit_mcp)(**cfg)
        print(json.dumps(selected.report, sort_keys=True))


if __name__ == "__main__":
    main()
