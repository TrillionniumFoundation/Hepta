"""Bind fixed classic target behavior to actual complete current compilation."""
from __future__ import annotations
import importlib
import importlib.util
import os
from pathlib import Path
import signal
import sys

HERE = Path(__file__).resolve().parent
SOURCE_FILES = ("README.md", "behavior_admission.py", "behavior_cases.py", "owned_behavior.py",
                "run_word64_behavior.py", "test_word64_behavior.py")
REQUEST_SCHEMA = "hepta.audit.current-word64-classic-behavior-request.v1"
CHILD_SCHEMA = "hepta.audit.current-word64-classic-behavior-child.v1"
ORIGIN_SCHEMA = "hepta.audit.current-word64-classic-behavior-origin.v1"
REPORT_SCHEMA = "hepta.audit.current-word64-classic-behavior.v1"
STATUS = "CURRENT_WORD64_COMPLETE_CLASSIC_FINITE_BEHAVIOR_PASS"
SCOPE = "complete current-word64 compiled HIA through actual classic bridges; fixed finite target behavior only"
REPORT_FIELDS = {"schema", "status", "source_root", "driver_root", "baseline", "generations", "object", "slot_packer",
    "behavior_driver_source_map_sha256", "budgets_per_owned_process", "all_160_predecessor_calls_admitted",
    "target_image_executed", "whole_product_native_complete", "full_cold_qualification_passed",
    "ordinary_compiler_profile_changed", "all_input_termination_proved", "valid_buffer_extents_above_4_GiB_tested",
    "guard_page_qualification_claimed", "checked_add_and_void_callee_support_claimed", "fixtures", "totals",
    "complete_request_wall_ns", "scope"}
HASH_FIELDS = ("source_map_sha256", "current_driver_source_map_sha256", "word64_driver_source_map_sha256",
    "bridge_driver_source_map_sha256", "behavior_driver_source_map_sha256", "source_sha256",
    "consumer_report_sha256", "bridge_report_sha256", "object_report_sha256", "slot_packer_report_sha256",
    "image_sha256", "origin_sha256", "baseline_chain_report_sha256", "generations_report_sha256", "group_sha256")
OWNER_FILES = ("owner.json", "owner.json.request.json", "owner.json.stdout.log", "owner.json.stderr.log",
               "child.stdout.raw", "child.stderr.raw")
HANDOFF_FILES = ("source-map.json", "current-driver-map.json", "word64-driver-map.json", "bridge-driver-map.json",
                 "behavior-driver-map.json", "probe.hepta", "origin.json", "probe.classic.bin")


def bridge_driver():
    name = "_hia_word64_behavior_bridge_driver"
    path = HERE.parent / "hia_word64_slot_bridge/run_word64_source_slot_bridge.py"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    module = sys.modules[name]
    if Path(module.__file__).resolve() != path:
        raise ValueError("word64 behavior bridge import origin differs")
    return module


def bridge():
    return bridge_driver().admission_module()


def current():
    return bridge().current()


def sibling(name):
    module = importlib.import_module("." + name, __package__)
    current().require(Path(module.__file__).resolve() == HERE / (name + ".py"),
                      "word64 behavior helper origin differs")
    return module


def snapshot(selection, observer):
    a = current()
    a.require({path.name for path in HERE.iterdir()} == set(SOURCE_FILES), "closed word64 behavior source members required")
    tree = a.EvidenceTree(HERE, selection)
    a.require(set(tree.files) == set(SOURCE_FILES), "closed word64 behavior source inventory required")
    captures = tuple(selection.capture_file(HERE / name, a.LIMIT) for name in SOURCE_FILES)
    raw = observer.canonical({"schema": "hepta.audit.current-word64-behavior-source-map.v1", "root": str(HERE),
        "files": {item.path.name: {"bytes": len(item.raw), "sha256": a.digest(item.raw)} for item in captures}})
    for item in (*captures, tree):
        item.recheck()
    return raw, (*captures, tree)


def namespace(kind):
    current().require(kind in sibling("behavior_cases").KINDS, "fixed complete source kind required")
    return "behavior_" + kind.replace("-", "_")


def validate_request(value, root):
    b, a, cases = bridge(), current(), sibling("behavior_cases")
    keys = {"schema", "source_root", "driver_root", "current_driver_root", "word64_driver_root", "bridge_driver_root",
            "kind", "group", "expected_signal", "budgets", *HASH_FIELDS}
    a.require(type(value) is dict and set(value) == keys and value["schema"] == REQUEST_SCHEMA
        and value["source_root"] == str(root) and value["driver_root"] == str(HERE)
        and value["current_driver_root"] == str(a.HERE) and value["word64_driver_root"] == str(b.word64().HERE)
        and value["bridge_driver_root"] == str(b.HERE) and value["kind"] in cases.KINDS
        and value["budgets"] == a.BUDGETS and all(type(value["budgets"][key]) is int for key in a.BUDGETS)
        and all(a.check_digest(value[key]) for key in HASH_FIELDS), "closed current word64 behavior request required")
    rows, raw = cases.group_document(value["kind"], value["group"])
    expected_signal = rows[0].expected_signal
    a.require(value["group_sha256"] == a.digest(raw) and type(value["expected_signal"]) is type(expected_signal)
        and value["expected_signal"] == expected_signal
        and (expected_signal is None or len(rows) == 1), "complete original finite group or single expected signal required")
    return rows, raw


def prepare_fixture(context, kind, source_path, consumer_folder, consumer_sha, bridge_folder, bridge_sha,
                    object_folder, object_sha, packer_folder, packer_sha):
    a, b, cases = current(), bridge(), sibling("behavior_cases")
    a.check_context(context)
    selection, observer = context.selection, context.observer
    raw, _core, facts = cases.document(kind)
    source = selection.capture_file(Path(source_path), a.LIMIT)
    a.require(source.raw == raw, "complete fixed HIA behavior source differs")
    folders = tuple(Path(path) for path in (consumer_folder, bridge_folder, object_folder, packer_folder))
    a.require(len(set(folders)) == 4 and all(path.is_absolute() and path.resolve(strict=True) == path for path in folders),
              "four distinct original behavior predecessor folders required")
    trees = tuple(a.EvidenceTree(path, selection) for path in folders)
    image, metadata, transient = b.admit_bridge(context, folders[1], bridge_sha, folders[0], consumer_sha, folders[3], packer_sha)
    report = selection.capture_file(folders[0] / "report.json", 2 << 20)
    original_request = selection.capture_file(folders[0] / "request.json", 65536)
    consumer, request = a.document(report.raw), a.document(original_request.raw)
    if b.word64().sibling("word64_frontend_admission").enabled(request):
        frontend = Path(consumer["frontend_folder"])
        a.require(frontend.is_absolute() and frontend.resolve(strict=True) == frontend
            and frontend not in folders and all(frontend not in path.parents and path not in frontend.parents
                for path in folders), "distinct admitted frontend evidence root required")
        trees += (a.EvidenceTree(frontend, selection),)
    word_pins, word_caps = b.word64().snapshot(selection, observer)
    bridge_pins, bridge_caps = b.snapshot(selection, observer)
    driver_pins, driver_caps = snapshot(selection, observer)
    a.require(a.digest(report.raw) == consumer_sha and metadata["source_sha256"] == a.digest(raw)
        and metadata["object_report_sha256"] == object_sha and consumer["object_folder"] == str(folders[2])
        and consumer["object_report_sha256"] == object_sha and request["namespace"] == namespace(kind)
        and request["parts"] == facts["parts"] and consumer["completed_native_calls"] == 2 * facts["parts"] + 2
        and metadata["word64_driver_source_map_sha256"] == a.digest(word_pins)
        and metadata["bridge_driver_source_map_sha256"] == a.digest(bridge_pins)
        and metadata["classic_entry_offset"] == 0 and metadata["image_sha256"] == a.digest(image),
        "complete fixed probe does not bind its actual current source, object, partition and classic bridge")
    for item in (*transient, *trees, report, original_request):
        item.recheck()
    del transient
    origin = observer.canonical({"schema": ORIGIN_SCHEMA, "kind": kind, "source_sha256": a.digest(raw),
        "source_facts": facts, "consumer_report_sha256": consumer_sha, "bridge_report_sha256": bridge_sha,
        "object_report_sha256": object_sha, "slot_packer_report_sha256": packer_sha,
        "original_classic_bridge": metadata})
    files = {"source-map.json": context.pins, "current-driver-map.json": context.driver_pins,
        "word64-driver-map.json": word_pins, "bridge-driver-map.json": bridge_pins,
        "behavior-driver-map.json": driver_pins, "probe.hepta": raw, "origin.json": origin, "probe.classic.bin": image}
    prepared = {"context": context, "kind": kind, "facts": facts, "image": image, "origin": origin, "files": files,
        "captures": (source, report, original_request, *word_caps, *bridge_caps, *driver_caps, *trees),
        "consumer_folder": folders[0], "consumer_sha": consumer_sha, "bridge_folder": folders[1], "bridge_sha": bridge_sha,
        "object_folder": folders[2], "object_sha": object_sha, "packer_folder": folders[3], "packer_sha": packer_sha}
    recheck(prepared)
    return prepared


def recheck(prepared):
    for item in prepared["captures"]:
        item.recheck()
    prepared["context"].recheck()
    current().require(snapshot(prepared["context"].selection, prepared["context"].observer)[0]
        == prepared["files"]["behavior-driver-map.json"], "word64 behavior driver source changed")


def group_request(prepared, name):
    a, b, context, cases = current(), bridge(), prepared["context"], sibling("behavior_cases")
    rows, raw = cases.group_document(prepared["kind"], name)
    files = prepared["files"]
    return {"schema": REQUEST_SCHEMA, "source_root": str(context.root), "driver_root": str(HERE),
        "current_driver_root": str(a.HERE), "word64_driver_root": str(b.word64().HERE), "bridge_driver_root": str(b.HERE),
        "kind": prepared["kind"], "group": name, "expected_signal": rows[0].expected_signal, "budgets": dict(a.BUDGETS),
        "source_map_sha256": a.digest(context.pins), "current_driver_source_map_sha256": a.digest(context.driver_pins),
        "word64_driver_source_map_sha256": a.digest(files["word64-driver-map.json"]),
        "bridge_driver_source_map_sha256": a.digest(files["bridge-driver-map.json"]),
        "behavior_driver_source_map_sha256": a.digest(files["behavior-driver-map.json"]),
        "source_sha256": a.digest(files["probe.hepta"]), "consumer_report_sha256": prepared["consumer_sha"],
        "bridge_report_sha256": prepared["bridge_sha"], "object_report_sha256": prepared["object_sha"],
        "slot_packer_report_sha256": prepared["packer_sha"], "image_sha256": a.digest(prepared["image"]),
        "origin_sha256": a.digest(prepared["origin"]), "group_sha256": a.digest(raw),
        "baseline_chain_report_sha256": context.baseline_sha, "generations_report_sha256": context.generations_sha}


def child_inputs(folder, request, observer, selection, chain):
    """Bind a frozen parent handoff; full native provenance stays in parent."""
    a, b, cases = current(), bridge(), sibling("behavior_cases")
    retained = []
    def take(name, size):
        item = selection.capture_file(folder / name, size)
        retained.append(item)
        return item.raw
    rows, group = validate_request(request, Path(request["source_root"]))
    pins, root_caps = chain.snapshot(observer, selection)
    current_pins, current_caps = a.driver_snapshot(selection, observer)
    word_pins, word_caps = b.word64().snapshot(selection, observer)
    bridge_pins, bridge_caps = b.snapshot(selection, observer)
    driver_pins, driver_caps = snapshot(selection, observer)
    retained.extend((*root_caps, *current_caps, *word_caps, *bridge_caps, *driver_caps))
    for name, raw, field in (("source-map.json", pins, "source_map_sha256"),
        ("current-driver-map.json", current_pins, "current_driver_source_map_sha256"),
        ("word64-driver-map.json", word_pins, "word64_driver_source_map_sha256"),
        ("bridge-driver-map.json", bridge_pins, "bridge_driver_source_map_sha256"),
        ("behavior-driver-map.json", driver_pins, "behavior_driver_source_map_sha256"),
        ("group.json", group, "group_sha256")):
        a.require(take(name, 8 << 20) == raw and a.digest(raw) == request[field], "actual behavior source/group handoff differs: " + name)
    source, _core, facts = cases.document(request["kind"])
    a.require(take("probe.hepta", a.LIMIT) == source and a.digest(source) == request["source_sha256"],
              "full fixed behavior source differs")
    raw_origin, image = take("origin.json", 65536), take("probe.classic.bin", a.LIMIT)
    origin = a.document(raw_origin)
    a.require(type(origin) is dict and set(origin) == {"schema", "kind", "source_sha256", "source_facts",
        "consumer_report_sha256", "bridge_report_sha256", "object_report_sha256", "slot_packer_report_sha256", "original_classic_bridge"}
        and origin["schema"] == ORIGIN_SCHEMA and a.digest(raw_origin) == request["origin_sha256"]
        and origin["source_facts"] == facts and a.digest(image) == request["image_sha256"]
        and all(origin[key] == request[key] for key in ("kind", "source_sha256", "consumer_report_sha256",
            "bridge_report_sha256", "object_report_sha256", "slot_packer_report_sha256")),
        "actual classic target handoff differs from its complete source lineage")
    metadata = origin["original_classic_bridge"]
    a.require(metadata["image_sha256"] == request["image_sha256"] and metadata["source_sha256"] == request["source_sha256"]
        and metadata["consumer_report_sha256"] == request["consumer_report_sha256"]
        and metadata["bridge_report_sha256"] == request["bridge_report_sha256"]
        and metadata["object_report_sha256"] == request["object_report_sha256"]
        and metadata["packer_report_sha256"] == request["slot_packer_report_sha256"]
        and metadata["baseline_chain_report_sha256"] == request["baseline_chain_report_sha256"]
        and metadata["generations_report_sha256"] == request["generations_report_sha256"]
        and metadata["word64_driver_source_map_sha256"] == request["word64_driver_source_map_sha256"]
        and metadata["bridge_driver_source_map_sha256"] == request["bridge_driver_source_map_sha256"]
        and metadata["all_160_predecessor_calls_admitted"] is True,
        "classic target complete predecessor lineage differs")
    return rows, image, metadata, tuple(retained)


def bind_group_owner(folder, owner, request, context):
    a, observer, selection = current(), context.observer, context.selection
    raw = observer.canonical(request)
    tail = [str(HERE / "run_word64_behavior.py"), "--compiler-root", str(context.root),
            "--child", str(folder / "request.json"), "--request-sha256", a.digest(raw)]
    expected_signal = request["expected_signal"]
    if expected_signal is None:
        captured = a.bind_owner(folder, owner, observer, selection, command_tail=tail)
        expected_env = {"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1",
            "HIA_COMPILER_MODULE_V4_OUTPUT": str(folder), "HIA_COMPILER_MODULE_V5_OUTPUT": str(folder)}
        a.require(a.document(captured[1].raw)["env"] == expected_env, "original target-owner environment differs")
        return captured
    from experiments.hia_compiler_owners_modular.run_behavior import trap_owner_completed
    from experiments.hia_compiler_owners_modular.run_recursive_bool_behavior import deep_failure
    a.require((expected_signal == signal.SIGILL and trap_owner_completed(owner))
        or (expected_signal == signal.SIGSEGV and deep_failure(owner)), "exact original bounded target signal and owned cleanup required")
    receipt = selection.capture_file(folder / "owner.json", a.LIMIT)
    owned = selection.capture_file(folder / "owner.json.request.json", 65536)
    implementation = selection.capture_file(context.root / "tools/hia_selfhost_process_owner.py", a.LIMIT)
    actual, wanted = a.document(receipt.raw), a.document(owned.raw)
    a.require(observer.canonical(owner) == observer.canonical({**actual, "receipt_sha256": a.digest(receipt.raw), "supervisor_returncode": 1})
        and actual["request_sha256"] == a.digest(owned.raw)
        and actual["implementation_sha256"] == wanted["implementation_sha256"] == a.digest(implementation.raw)
        and actual["schema"] == wanted["schema"] and wanted["cwd"] == str(folder)
        and wanted["env"] == {"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1",
            "HIA_COMPILER_MODULE_V4_OUTPUT": str(folder), "HIA_COMPILER_MODULE_V5_OUTPUT": str(folder)}
        and wanted["qualification_seconds"] == 20 and wanted["cleanup_seconds"] == 3
        and wanted["receipt_path"] == str(folder / "owner.json")
        and wanted["stdout_path"] == str(folder / "child.stdout.raw") and wanted["stderr_path"] == str(folder / "child.stderr.raw")
        and type(wanted["started_ns"]) is int and type(wanted["deadline_ns"]) is int
        and wanted["deadline_ns"] - wanted["started_ns"] == 20_000_000_000
        and type(wanted["command"]) is list and len(wanted["command"]) == 10
        and wanted["command"][1:3] == ["-I", "-B"] and wanted["command"][3:] == tail,
        "actual expected-signal owner receipt, command or request differs")
    for item in (receipt, owned, implementation):
        item.recheck()
    return receipt, owned, implementation


def pre_entry(row, index, case, request, request_raw, image, observer):
    a = current()
    expected = {"schema": "hepta.audit.word64-classic-target-call.v1", "sequence": index,
        "role": request["kind"], "case": case.name, "ABI": "classic-six-C-arguments", "entry_offset": 0,
        "request_sha256": a.digest(request_raw), "group_sha256": request["group_sha256"], "image_sha256": a.digest(image),
        "source_sha256": a.digest(case.source), "source_bytes": len(case.source), "output_bytes": len(case.output),
        "workspace_bytes": len(case.workspace), "output_initial_sha256": a.digest(case.output),
        "workspace_initial_sha256": a.digest(case.workspace),
        "output_storage": "owned-workspace-" + str(index).zfill(3) + "-output.bin",
        "workspace_storage": "owned-workspace-" + str(index).zfill(3) + "-workspace.bin",
        "actual_backings_disjoint": True, "expected_signal": case.expected_signal}
    a.require(type(row) is dict and set(row) == {*expected, "output_identity", "workspace_identity"}
        and all(observer.canonical(row[key]) == observer.canonical(value) for key, value in expected.items()),
        "actual pre-entry target request differs from its fixed complete behavior case")


def reconcile_group(prepared, folder, declared):
    """Read target mutable outputs only after actual owned completion/ECHILD."""
    a, context, cases = current(), prepared["context"], sibling("behavior_cases")
    observer, selection = context.observer, context.selection
    a.require(type(declared) is dict and set(declared) == {"group", "owner", "native_report_sha256"},
              "closed actual target-group declaration required")
    request = group_request(prepared, declared["group"])
    rows, group_raw = validate_request(request, context.root)
    request_raw = observer.canonical(request)
    captures = list(bind_group_owner(folder, declared["owner"], request, context))
    owned_request = a.document(captures[1].raw)
    # Capture the complete tree before byte/semantic reconciliation, and keep
    # it until every old observation has been checked. No fresh later tree
    # can adopt intervening changes when raw backing captures are released.
    tree = a.EvidenceTree(folder, selection)
    captures.append(tree)
    def take(name, size):
        item = selection.capture_file(folder / name, size)
        captures.append(item)
        return item
    a.require(take("request.json", 65536).raw == request_raw and take("group.json", 8 << 20).raw == group_raw,
              "fixed target group request bytes differ")
    for name, raw in prepared["files"].items():
        a.require(take(name, 8 << 20).raw == raw, "frozen actual target handoff differs: " + name)
    inventory = {"request.json", "group.json", *HANDOFF_FILES, *OWNER_FILES}
    signal_expected = request["expected_signal"]
    observed = None
    if signal_expected is None:
        captured = take("native-result.json", 4 << 20)
        observed = a.document(captured.raw)
        a.require(a.check_digest(declared["native_report_sha256"]) and a.digest(captured.raw) == declared["native_report_sha256"]
            and observed["schema"] == CHILD_SCHEMA and observed["status"] == "FIXED_CLASSIC_BEHAVIOR_RETURNS_PASS"
            and observed["request_sha256"] == a.digest(request_raw) and observed["kind"] == request["kind"]
            and observed["group"] == request["group"] and observed["error"] is None
            and observed["retained_inputs_unchanged"] is True and observed["target_image_executed"] is True
            and type(observed["completed_native_calls"]) is int and observed["completed_native_calls"] == len(rows)
            and all(observed[key] == request[key] for key in HASH_FIELDS), "all actual fixed classic target returns required")
        from experiments.hia_compiler_owners_modular.run_behavior import call_selection
        observer.reconcile_mutable_files(folder, observed, call_selection(selection, {request["kind"]: a.digest(prepared["image"])}))
        inventory.add("native-result.json")
    else:
        a.require(declared["native_report_sha256"] is None and len(rows) == 1
            and not (folder / "native-result.json").exists(), "expected native signal cannot have a return report")
    for index, case in enumerate(rows):
        stem = "call-" + str(index).zfill(3)
        before = a.document(take(stem + ".request.json", 65536).raw)
        pre_entry(before, index, case, request, request_raw, prepared["image"], observer)
        a.require(take(stem + ".input.bin", 65536).raw == case.source, "actual target input bytes differ")
        inventory.update((stem + ".request.json", stem + ".input.bin", before["output_storage"], before["workspace_storage"]))
        if signal_expected is None:
            row = observed["observations"][index]
            a.require(take(stem + ".observation.json", 65536).raw == observer.canonical(row)
                and all(observer.canonical(row[key]) == observer.canonical(value) for key, value in before.items())
                and type(row["core_u32"]) is int and row["core_u32"] == case.expected[0]
                and type(row["native_started_ns"]) is int and type(row["native_finished_ns"]) is int
                and owned_request["started_ns"] <= row["native_started_ns"] <= row["native_finished_ns"] <= owned_request["deadline_ns"],
                "actual classic target observation does not bind its pre-entry case")
            inventory.add(stem + ".observation.json")
            wanted = case.expected[1:]
        else:
            a.require(not (folder / (stem + ".observation.json")).exists(), "expected signal cannot have a successful return observation")
            wanted = case.output, case.workspace
        for role, initial, expected in zip(("output", "workspace"), (case.output, case.workspace), wanted, strict=True):
            item = take(before[role + "_storage"], (1 << 20) + 32)
            dev, ino, mode, uid, gid, nlink, size, _mtime, _ctime = item.identity
            identity = {"dev": dev, "ino": ino, "mode": mode, "uid": uid, "gid": gid, "nlink": nlink, "size": size}
            a.require(observer.canonical(before[role + "_identity"]) == observer.canonical(identity)
                and before[role + "_bytes"] == len(initial)
                and item.raw == b"\xa7" * 16 + expected + b"\x7a" * 16,
                "actual native target guard, byte oracle or refusal/signal preservation differs")
    a.require(set(tree.files) == inventory and not any(path.is_dir() for path in folder.iterdir()),
              "closed complete target-call evidence inventory required")
    for item in captures:
        item.recheck()
    tree.recheck()
    result = {"group": declared["group"], "native_entries": len(rows),
        "native_returns": len(rows) if signal_expected is None else 0,
        "expected_signal": signal_expected, "physical_outputs_reconciled_after_ECHILD": True,
        "post_return_source_RX_checks_completed": signal_expected is None,
        "exact_fault_address_observed": False, "per_call_memory_safety_proved": False}
    return result, tree, tuple(captures)


def admit_behavior(context, folder, expected_sha, object_folder, object_sha, packer_folder, packer_sha):
    """Re-admit seven actual complete sources and all retained target entries."""
    a, cases = current(), sibling("behavior_cases")
    a.check_context(context)
    folder = Path(folder)
    a.require(folder.is_absolute() and folder.resolve(strict=True) == folder, "original behavior evidence folder required")
    report_file = context.selection.capture_file(folder / "behavior.json", 4 << 20)
    a.require(a.check_digest(expected_sha) and a.digest(report_file.raw) == expected_sha,
              "explicit original behavior report digest required")
    report = a.document(report_file.raw)
    a.require(type(report) is dict and set(report) == REPORT_FIELDS
        and report["schema"] == REPORT_SCHEMA and report["status"] == STATUS and report["scope"] == SCOPE
        and report["source_root"] == str(context.root) and report["driver_root"] == str(HERE)
        and report["baseline"] == {"folder": str(context.baseline), "report_sha256": context.baseline_sha}
        and report["generations"] == {"folder": str(context.generations), "report_sha256": context.generations_sha}
        and report["object"] == {"folder": str(object_folder), "report_sha256": object_sha}
        and report["slot_packer"] == {"folder": str(packer_folder), "report_sha256": packer_sha}
        and report["budgets_per_owned_process"] == a.BUDGETS
        and report["all_160_predecessor_calls_admitted"] is True and report["target_image_executed"] is True
        and report["full_cold_qualification_passed"] is False and report["whole_product_native_complete"] is False
        and report["ordinary_compiler_profile_changed"] is False and report["all_input_termination_proved"] is False
        and report["valid_buffer_extents_above_4_GiB_tested"] is False
        and report["guard_page_qualification_claimed"] is False
        and report["checked_add_and_void_callee_support_claimed"] is False
        and type(report["complete_request_wall_ns"]) is int and report["complete_request_wall_ns"] > 0
        and type(report["fixtures"]) is dict and set(report["fixtures"]) == set(cases.KINDS),
        "complete fixed current-word64 behavior report and original predecessor lineage required")
    driver_raw, driver_captures = snapshot(context.selection, context.observer)
    driver_file = context.selection.capture_file(folder / "behavior-driver-map.json", 65536)
    a.require(driver_file.raw == driver_raw and report["behavior_driver_source_map_sha256"] == a.digest(driver_raw),
              "original behavior driver bytes differ")
    captures, entries, returns, compiler_calls, bridge_calls = [context, report_file, driver_file, *driver_captures], 0, 0, 0, 0
    a.require({path.name for path in folder.iterdir()} == {"sources", "behavior.json", "behavior-driver-map.json", *cases.KINDS}
        and {path.name for path in (folder / "sources").iterdir()} == {kind + ".hepta" for kind in cases.KINDS},
        "closed complete behavior top-level inventory required")
    for kind in cases.KINDS:
        value = report["fixtures"][kind]
        source_path, stage = folder / "sources" / (kind + ".hepta"), folder / kind
        prepared = prepare_fixture(context, kind, source_path, stage / "consumer", value["consumer_report_sha256"],
            stage / "bridge", value["bridge_report_sha256"], object_folder, object_sha, packer_folder, packer_sha)
        groups = cases.groups(kind)
        a.require(value["source_sha256"] == a.digest(prepared["files"]["probe.hepta"])
            and value["source_facts"] == prepared["facts"] and value["image_sha256"] == a.digest(prepared["image"])
            and value["compile_native_calls"] == 2 * prepared["facts"]["parts"] + 2
            and value["bridge_native_calls"] == 25 and len(value["groups"]) == len(groups)
            and [row["declared"]["group"] for row in value["groups"]] == [name for name, _rows in groups],
            "entire original source compilation, ABI bridge and fixed target groups required")
        expected_names = {"consumer", "bridge", "consumer.stdout.raw", "consumer.stderr.raw", "bridge.stdout.raw", "bridge.stderr.raw",
                          *("target-" + name for name, _rows in groups)}
        a.require({path.name for path in stage.iterdir()} == expected_names, "closed behavior fixture stage inventory required")
        # Per-fixture/per-group trees retain the original 8,192-file bound;
        # this gate never widens it to cover an aggregate directory of calls.
        for name in ("consumer.stdout.raw", "consumer.stderr.raw", "bridge.stdout.raw", "bridge.stderr.raw"):
            captures.append(context.selection.capture_file(stage / name, 4 << 20))
        for value_group, (name, _rows) in zip(value["groups"], groups, strict=True):
            result, tree, transient = reconcile_group(prepared, stage / ("target-" + name), value_group["declared"])
            a.require(context.observer.canonical(result) == context.observer.canonical(value_group["result"]),
                      "actual target group outcome differs")
            for item in transient:
                item.recheck()
            tree.recheck()
            captures.append(tree)
            del transient
            entries += result["native_entries"]
            returns += result["native_returns"]
        recheck(prepared)
        captures.extend(prepared["captures"])
        compiler_calls += 2 * prepared["facts"]["parts"] + 2
        bridge_calls += 25
    totals = {"source_compile_native_calls": compiler_calls, "classic_bridge_native_calls": bridge_calls,
        "target_native_entries": entries, "target_native_returns": returns, "expected_target_signals": entries - returns}
    a.require(context.observer.canonical(totals) == context.observer.canonical(report["totals"])
        and totals == {"source_compile_native_calls": 68, "classic_bridge_native_calls": 175,
        "target_native_entries": 1183, "target_native_returns": 1109, "expected_target_signals": 74},
        "all actual current word64 finite source/bridge/target calls required")
    for item in captures:
        item.recheck()
    return {"report_sha256": expected_sha, **totals, "finite_behavior_only": True,
            "whole_product_native_complete": False, "full_cold_qualification_passed": False}, tuple(captures)
