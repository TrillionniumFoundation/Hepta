"""Explicit current-G3 plus complete word64-object selection and custody.

The only replacement is an actual complete-source current-G3 consumer output.
Source generation is not native admission. The parent replays the original
compiler receipt and every guarded product before freezing the child handoff.
"""
from __future__ import annotations
import importlib
import importlib.util
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
PROFILE = "hia.explicit-current-G3-word64-consumer.v1"
SELECTION_SCHEMA = "hepta.audit.current-G3-word64-owner-selection.v1"
REQUEST_SCHEMA = "hepta.audit.current-G3-word64-consumer-request.v1"
CHILD_SCHEMA = "hepta.audit.current-G3-word64-consumer-child.v1"
REPORT_SCHEMA = "hepta.audit.current-G3-word64-consumer.v1"
STATUS = "CURRENT_G3_WORD64_COMPLETE_CONSUMER_COMPILED_UNEXECUTED"
SOURCE_NAME = "word64_sources/object_recursive_bool_word64.hepta"
METADATA_NAME = "word64_sources/object_recursive_bool_word64.json"
SOURCE_FILES = (
    "README.md", "build_word64_owner.py", "generate_word64_object.py", "generate_word64_workspace.py",
    "run_word64_consumer.py", "verify_word64_selfhost.py", "test_word64_consumers.py", "word64_admission.py",
    "word64_consumer_partition.py", "word64_partition_binding.py", "word64_pipeline.py",
    "word64_products.py", "word64_workspace_protocol.py", "word64_workspace_sources.json",
    "word64_effect_cases.py", "word64_unsigned_cases.py", "word64_type_child.py",
    "qualify_word64_effects.py", "qualify_word64_custody.py", "word64_custody_child.py",
    "generate_word64_frontend.py", "build_word64_frontend.py", "word64_frontend_admission.py",
    "word64_frontend_cases.py", "qualify_word64_frontend.py", "test_word64_frontend.py",
    "word64_sources/frontend_import_effects.hepta", "word64_sources/frontend_import_effects.json",
    SOURCE_NAME, METADATA_NAME,
)
EXTRA_BINDINGS = ("word64_driver_source_map_sha256", "current_g3_selection_sha256",
                  "object_report_sha256", "object_source_metadata_sha256")


def current_driver():
    path = HERE.parent / "hia_current_g3_consumers/run_current_consumer.py"
    name = "_hia_word64_current_consumer_driver"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    driver = sys.modules[name]
    if Path(driver.__file__).resolve() != path:
        raise ValueError("current-G3 driver import origin differs")
    return driver


def current():
    return current_driver().admission_module()


def sibling(name):
    module = importlib.import_module("." + name, __package__)
    current().require(Path(module.__file__).resolve() == HERE / (name + ".py"),
                      "word64 module did not originate in the explicit driver directory")
    return module


def snapshot(selection, observer):
    a = current()
    tree = a.EvidenceTree(HERE, selection)
    a.require(set(tree.files) == set(SOURCE_FILES), "closed complete word64 source inventory required")
    captures = tuple(selection.capture_file(HERE / name, a.LIMIT) for name in SOURCE_FILES)
    raw = observer.canonical({"schema": "hepta.audit.current-G3-word64-source-map.v1",
        "root": str(HERE), "files": {str(item.path.relative_to(HERE)): {
            "bytes": len(item.raw), "sha256": a.digest(item.raw)} for item in captures}})
    return raw, (*captures, tree)


def current_source(selection):
    a = current()
    source = selection.capture_file(HERE / SOURCE_NAME, a.LIMIT)
    facts = selection.capture_file(HERE / METADATA_NAME, 65536)
    value = a.document(facts.raw)
    a.require(value["schema"] == "hepta.audit.explicit-recursive-bool-word64-object-source.v1"
        and value["profile"] == "hia.explicit-recursive-bool-word64-object.v1"
        and value["source_sha256"] == a.digest(source.raw) and value["source_bytes"] == len(source.raw)
        and value["accepted_target_schemas"] == ["hepta.hia.program.v8", "hepta.hia.program.v9"]
        and value["word_operations_require_schema_v9"] is True
        and value["complete_width_checked_before_address_and_access"] is True
        and value["target_helpers_or_frames_added"] is False
        and value["target_CFG_or_operations_changed"] is False
        and value["default_profile_changed"] is False,
        "complete current word64 object source/metadata differs")
    return source, facts


def metadata(report, report_sha):
    abi = report["entry"]
    return {"role": "object", "kind": "modular_successor",
        "image_sha256": abi["image_sha256"], "image_bytes": report["child"]["result"]["linked_image_bytes"],
        "entry_offset": abi["callable_offset"], "source_sha256": report["source_sha256"],
        "origin_report_sha256": report_sha, "workspace_sha256": report["workspace_sha256"]}


def selection_document(original, original_sha, origin, origin_sha, source_sha, facts_sha):
    a = current()
    a.require(type(original) is dict and type(original.get("owners")) is list
        and [row["role"] for row in original["owners"]] == ["graph", "frontend", "object", "linker"],
        "complete current-G3 owner inventory required")
    return {"schema": SELECTION_SCHEMA, "profile": PROFILE,
        "current_g3_selection_sha256": original_sha,
        "object_report_sha256": origin_sha, "object_source_sha256": source_sha,
        "object_source_metadata_sha256": facts_sha,
        "owners": [metadata(origin, origin_sha) if row["role"] == "object" else row
                   for row in original["owners"]], "cold_qualified": False}


def selection_bytes(original_raw, origin, origin_sha, source_sha, facts_sha, observer):
    a = current()
    value = selection_document(a.document(original_raw), a.digest(original_raw), origin, origin_sha, source_sha, facts_sha)
    return observer.canonical(value)


def prepare(context, object_folder, object_sha, *, frontend_folder=None, frontend_sha=None, admission=None):
    a = current()
    a.check_context(context, admission=admission)
    selection = a.admission_selection(context, admission)
    folder = Path(object_folder).resolve(strict=True)
    image, _abi, retained = a.admit_current_origin(context, folder, object_sha, admission)
    source, facts = current_source(selection)
    report = selection.capture_file(folder / "report.json", 2 << 20)
    request = selection.capture_file(folder / "request.json", 65536)
    observed = selection.capture_file(folder / "native-result.json", 2 << 20)
    original_input = selection.capture_file(folder / "input.hepta", a.LIMIT)
    value = a.document(report.raw)
    a.require(a.digest(report.raw) == object_sha and original_input.raw == source.raw
        and value["source_sha256"] == a.digest(source.raw) and value["completed_native_calls"] == 10
        and a.document(request.raw)["parts"] == 4,
        "word64 replacement must derive from its complete current source in four original modules")
    selected = selection_bytes(context.selected, value, object_sha, a.digest(source.raw),
                               a.digest(facts.raw), context.observer)
    current_files = a.admission_handoff(context, admission)
    files = {"current-g3/" + name: raw for name, raw in current_files.items()}
    files.update({name: current_files[name] for name in ("graph.selected.bin", "frontend.selected.bin", "linker.selected.bin")})
    files.update({"selected-owners.json": selected, "object.selected.bin": image,
        "object-origin-report.json": report.raw, "object-origin-request.json": request.raw,
        "object-origin-native-result.json": observed.raw,
        "object-source.hepta": source.raw, "object-source.json": facts.raw})
    original_captures = (*retained, source, facts, report, request, observed, original_input)
    a.require((frontend_folder is None) == (frontend_sha is None),
              "frontend folder and digest must be supplied together")
    if frontend_folder is not None:
        selected, extra, extra_captures = sibling("word64_frontend_admission").prepare(
            context, frontend_folder, frontend_sha, selected, admission=admission)
        files.update(extra)
        original_captures += extra_captures
    return selected, files, original_captures


def binding_fields(value=None):
    extra = sibling("word64_frontend_admission")
    return (*current().BINDING_FIELDS, *EXTRA_BINDINGS, *(extra.BINDINGS if extra.enabled(value) else ()))


def request_schema(frontend_sha):
    return sibling("word64_frontend_admission").REQUEST_SCHEMA if frontend_sha is not None else REQUEST_SCHEMA


def child_schema(request):
    extra = sibling("word64_frontend_admission")
    return extra.CHILD_SCHEMA if extra.enabled(request) else CHILD_SCHEMA


def report_schema(request):
    extra = sibling("word64_frontend_admission")
    return extra.REPORT_SCHEMA if extra.enabled(request) else REPORT_SCHEMA


def validate_request(value, root):
    a = current()
    keys = {"schema", "source_root", "driver_root", "current_driver_root", "entry", "namespace", "parts", "budgets",
            *binding_fields(value)}
    extra = sibling("word64_frontend_admission")
    a.require(type(value) is dict and set(value) == keys
        and value["schema"] in (REQUEST_SCHEMA, extra.REQUEST_SCHEMA)
        and value["source_root"] == str(root) and value["driver_root"] == str(HERE)
        and value["current_driver_root"] == str(a.HERE) and value["entry"] == "f0"
        and value["budgets"] == a.BUDGETS and type(value["parts"]) is int and 2 <= value["parts"] <= 64
        and type(value["namespace"]) is str and re.fullmatch("[a-z][a-z0-9_]{0,47}", value["namespace"]) is not None
        and all(a.check_digest(value[key]) for key in binding_fields(value)),
        "closed word64 consumer request/source/predecessor binding required")


def validate_child(observed, request, request_raw):
    a = current()
    a.require(type(observed) is dict and observed["schema"] == child_schema(request)
        and observed["status"] == STATUS and observed["error"] is None
        and observed["request_sha256"] == a.digest(request_raw)
        and all(observed[key] == request[key] for key in binding_fields(request))
        and observed["retained_inputs_unchanged"] is True
        and observed["target_image_loaded"] is False and observed["target_image_executed"] is False
        and type(observed["completed_native_calls"]) is int
        and observed["completed_native_calls"] == len(observed["observations"]) == 2 * request["parts"] + 2,
        "word64 complete child result/count/custody differs")


def read_selection(folder, request, observer, selection, chain):
    a = current()
    captures = []
    def take(name, limit=8 << 20):
        item = selection.capture_file(folder / name, limit)
        captures.append(item)
        return item
    base = folder / "current-g3"
    corpus, corpus_files = chain.read_corpus(base, request["corpus_sha256"], observer, selection)
    a.require(corpus["baseline_selection_sha256"] == request["baseline_selection_sha256"]
        and corpus["baseline_chain_report_sha256"] == request["baseline_chain_report_sha256"],
        "original complete cold-derived baseline differs")
    original_images, original_files = chain.selected_images(base, request["current_g3_selection_sha256"],
        3, corpus, observer, selection)
    original = take("current-g3/selected-owners.json", 65536)
    source, facts = current_source(selection)
    a.require(take("object-source.hepta", a.LIMIT).raw == source.raw
        and take("object-source.json", 65536).raw == facts.raw
        and a.digest(facts.raw) == request["object_source_metadata_sha256"],
        "selected word64 object source differs from current pinned source")
    origin = take("object-origin-report.json", 2 << 20)
    origin_request = take("object-origin-request.json", 65536)
    origin_child = take("object-origin-native-result.json", 2 << 20)
    report, wanted, observed = a.document(origin.raw), a.document(origin_request.raw), a.document(origin_child.raw)
    a.validate_request(wanted, Path(request["source_root"]))
    a.validate_child(observed, wanted, origin_request.raw, observer)
    a.require(a.digest(origin.raw) == request["object_report_sha256"]
        and report["schema"] == a.REPORT_SCHEMA and report["status"] == a.STATUS
        and report["child"] == observed and report["request_sha256"] == a.digest(origin_request.raw)
        and report["native_report_sha256"] == a.digest(origin_child.raw)
        and report["source_sha256"] == wanted["source_sha256"] == a.digest(source.raw)
        and report["selection_sha256"] == wanted["selection_sha256"] == request["current_g3_selection_sha256"]
        and all(report[key] == wanted[key] == request[key] for key in (
            "source_map_sha256", "driver_source_map_sha256", "corpus_sha256", "baseline_selection_sha256",
            "baseline_chain_report_sha256", "generations_report_sha256"))
        and report["budgets_per_owned_process"] == a.BUDGETS and observer.owner_completed(report["owner"])
        and wanted["parts"] == 4 and report["completed_native_calls"] == 10
        and report["target_image_loaded"] is False and report["target_image_executed"] is False,
        "word64 object origin does not bind the admitted original current-G3 source compilation")
    selected = take("selected-owners.json", 65536)
    expected = selection_bytes(original.raw, report, request["object_report_sha256"],
                               a.digest(source.raw), a.digest(facts.raw), observer)
    extra = sibling("word64_frontend_admission")
    if extra.enabled(request):
        expected, extra_captures = extra.read_handoff(folder, request, expected, observer, selection)
        captures.extend(extra_captures)
    a.require(selected.raw == expected and a.digest(expected) == request["selection_sha256"],
              "only independently admitted complete word64 owners may change")
    original_by_role = {row["role"]: raw for row, raw in original_images}
    images = []
    for row in a.document(selected.raw)["owners"]:
        item = take(row["role"] + ".selected.bin")
        a.require(type(row["image_bytes"]) is int and len(item.raw) == row["image_bytes"]
            and a.digest(item.raw) == row["image_sha256"] and row["kind"] == "modular_successor"
            and type(row["entry_offset"]) is int and 256 <= row["entry_offset"] <= len(item.raw) - 13,
            "selected word64 profile actual image or slot ABI differs")
        if row["role"] != "object" and not (extra.enabled(request) and row["role"] == "frontend"):
            a.require(item.raw == original_by_role[row["role"]], "original G3 owner bytes changed")
        images.append((row, item.raw))
    return images, (*captures, source, facts, *corpus_files, *original_files)


def reconcile(folder, observed, selected, workspace, context):
    from experiments.hia_compiler_owners_modular.run_recursive_bool_behavior import check_slots
    a = current()
    calls = context.behavior.call_selection(context.selection,
        {row["role"]: row["image_sha256"] for row in a.document(selected)["owners"]})
    mutable = context.observer.reconcile_mutable_files(folder, observed, calls)
    check_slots(observed, selected, context.observer)
    products = sibling("word64_products").reconcile_compiled_result(folder, observed, calls,
        context.transport, "f0", workspace)
    return mutable, products


def context_bindings(request, context, selected, word64_pins, object_facts):
    a = current()
    actual = {
        "source_map_sha256": a.digest(context.pins), "driver_source_map_sha256": a.digest(context.driver_pins),
        "word64_driver_source_map_sha256": a.digest(word64_pins), "corpus_sha256": a.digest(context.corpus),
        "selection_sha256": a.digest(selected), "current_g3_selection_sha256": a.digest(context.selected),
        "baseline_selection_sha256": a.digest(context.images["baseline-selected-owners.json"]),
        "baseline_chain_report_sha256": context.baseline_sha, "generations_report_sha256": context.generations_sha,
        "object_source_metadata_sha256": a.digest(object_facts),
    }
    a.require(all(request[key] == value for key, value in actual.items()),
              "word64 request differs from the actual admitted original context")


def admit_consumer(context, folder, expected_sha, *, admission=None):
    """Re-admit actual complete v8/v9 compilation without loading the target."""
    a = current()
    a.check_context(context, admission=admission)
    a.require(a.check_digest(expected_sha), "explicit word64 consumer report digest required")
    folder = Path(folder).resolve(strict=True)
    observer, selection = context.observer, context.selection
    captures = [a.EvidenceTree(folder, selection)]
    def take(name, limit=8 << 20):
        value = selection.capture_file(folder / name, limit)
        captures.append(value)
        return value
    report_file = take("report.json", 2 << 20)
    a.require(a.digest(report_file.raw) == expected_sha, "selected word64 consumer report differs")
    report = a.document(report_file.raw)
    request_file, child_file = take("request.json", 65536), take("native-result.json", 2 << 20)
    wanted, observed = a.document(request_file.raw), a.document(child_file.raw)
    validate_request(wanted, context.root)
    validate_child(observed, wanted, request_file.raw)
    a.require(report["schema"] == report_schema(wanted) and report["status"] == STATUS
        and report["source_root"] == str(context.root) and report["driver_root"] == str(HERE)
        and report["child"] == observed and report["request_sha256"] == a.digest(request_file.raw)
        and report["native_report_sha256"] == a.digest(child_file.raw)
        and all(report[key] == wanted[key] for key in binding_fields(wanted))
        and report["baseline_chain_report_sha256"] == context.baseline_sha
        and report["generations_report_sha256"] == context.generations_sha
        and report["budgets_per_owned_process"] == a.BUDGETS
        and report["target_image_loaded"] is False and report["target_image_executed"] is False
        and report["classic_six_argument_entry_provided"] is False
        and report["whole_product_native_complete"] is False and report["ordinary_compiler_profile_changed"] is False
        and report["completed_native_calls"] == observed["completed_native_calls"],
        "word64 consumer actual original report differs")
    tail = [str(HERE / "run_word64_consumer.py"), "--compiler-root", str(context.root),
        "--child", str(folder / "request.json"), "--request-sha256", a.digest(request_file.raw)]
    captures.extend(a.bind_owner(folder, report["owner"], observer, selection, command_tail=tail))
    frontend = sibling("word64_frontend_admission")
    frontend_folder = report.get("frontend_folder") if frontend.enabled(wanted) else None
    if frontend.enabled(wanted):
        a.require(type(frontend_folder) is str and frontend_folder, "original frontend origin folder required")
    else:
        a.require("frontend_folder" not in report, "legacy profile cannot claim an unbound frontend")
    selected, expected_files, origin_captures = prepare(context, report["object_folder"], wanted["object_report_sha256"],
        frontend_folder=frontend_folder, frontend_sha=wanted.get("frontend_report_sha256"), admission=admission)
    if frontend.enabled(wanted):
        a.require(wanted["frontend_source_metadata_sha256"] == a.digest(expected_files["frontend-source.json"]),
                  "frontend request metadata differs from the admitted source")
    captures.extend(origin_captures)
    pins, driver_captures = snapshot(selection, observer)
    captures.extend(driver_captures)
    context_bindings(wanted, context, selected, pins, expected_files["object-source.json"])
    expected_files["word64-source-map.json"] = pins
    for name, raw in expected_files.items():
        a.require(take(name, observer.MAX_PIN_BYTES if name.endswith("source-map.json") else 8 << 20).raw == raw,
                  "word64 original parent handoff differs: " + name)
    source, workspace, facts = take("input.hepta", a.LIMIT), take("workspace.json"), take("partition.json", 2 << 20)
    a.require(a.digest(source.raw) == wanted["source_sha256"]
        and a.digest(workspace.raw) == wanted["workspace_sha256"]
        and a.digest(facts.raw) == wanted["partition_sha256"]
        and a.digest(pins) == wanted["word64_driver_source_map_sha256"], "word64 retained source identity differs")
    binding = sibling("word64_partition_binding")
    a.require((workspace.raw, facts.raw) == binding.partition(source.raw, wanted["namespace"], wanted["parts"]),
              "complete original v8/v9 source no longer derives its retained partition")
    binding.bind_partition(workspace.raw, facts.raw, wanted["namespace"], wanted["parts"])
    mutable, products = reconcile(folder, observed, selected, workspace.raw, context)
    a.require(report["mutable_files_reconciled"] == mutable
        and report["native_products_bound_to_actual_outputs"] == products,
        "word64 original output reconciliation differs")
    image, linked, descriptor = take("compiled.elf", a.LIMIT), take("compiled.linked"), take("compiled.abi", 65536)
    abi = observed["result"]["entry"]
    a.require(abi == report["entry"] and abi["image_sha256"] == a.digest(image.raw)
        and abi["payload_sha256"] == a.digest(linked.raw) and abi["descriptor_sha256"] == a.digest(descriptor.raw)
        and report["linked_image_sha256"] == a.digest(image.raw)
        and report["linked_payload_sha256"] == a.digest(linked.raw)
        and abi["parameters"] == ["readbuf", "mutbuf", "mutbuf"] and abi["returns"] == ["u32"]
        and abi["effects"] == ["read", "write", "trap"] and 256 <= len(image.raw) < a.LIMIT
        and type(abi["callable_offset"]) is int and 256 <= abi["callable_offset"] <= len(image.raw) - 13,
        "word64 actual complete image, payload and slot ABI differ")
    for capture in captures:
        a.recheck_capture(context, capture, admission)
    a.check_context(context, admission=admission)
    return image.raw, abi, (context, *captures)


def fixed_point_products(first, second, selection):
    """Compare full retained products after both actual compilations are admitted."""
    a = current()
    names = ("input.hepta", "workspace.json", "partition.json", "complete-core.json",
        "compiled.linked", "compiled.elf", "compiled.abi",
        *("module-" + str(i).zfill(3) + suffix for i in range(4) for suffix in (".wire.json", ".packet", ".o")))
    captures, rows = [], {}
    for name in names:
        left, right = selection.capture_file(first / name, 8 << 20), selection.capture_file(second / name, 8 << 20)
        a.require(left.raw == right.raw, "word64 self-hosting fixed point differs: " + name)
        rows[name] = {"bytes": len(left.raw), "sha256": a.digest(left.raw)}
        captures.extend((left, right))
    return rows, tuple(captures)
