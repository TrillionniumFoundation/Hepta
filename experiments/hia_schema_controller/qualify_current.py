"""Explicit current-source schema construction and qualification.

Historical qualify.py retains its f943 source and artifact pins. The new entry
accepts complete explicit predecessor identities, then uses original admission,
packing, fixture, controller and source-case implementations without fallback.
"""
from __future__ import annotations
import argparse
from dataclasses import dataclass, field
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
_COMMON = HERE.parent / "hia_controller_components/current_controller.py"
_name = "_hia_current_controller_helpers_v1"
if _name not in sys.modules:
    _spec = importlib.util.spec_from_file_location(_name, _COMMON)
    _module = importlib.util.module_from_spec(_spec)
    sys.modules[_name] = _module
    _spec.loader.exec_module(_module)
h = sys.modules[_name]
if Path(h.__file__).resolve() != _COMMON:
    raise ValueError("current controller helper origin differs")
c = h.c
STATUS = "CURRENT_SOURCE_THREE_SCHEMA_CONTROLLERS_QUALIFIED"
MISSING_STATUS = "CURRENT_SOURCE_TWO_SCHEMA_BRIDGES_COMPILED_UNEXECUTED"
PREDECESSORS = ("baseline", "generations", "object", "slot_packer")


@dataclass(frozen=True)
class Inputs:
    predecessors: dict
    schemas: dict
    captures: tuple
    _binding: bytes = field(init=False, repr=False)

    def __post_init__(self):
        c.require(tuple(self.predecessors) == PREDECESSORS, "all four ordered predecessor identities required")
        object.__setattr__(self, "_binding", c.canonical(self.record()))

    def record(self):
        return {"predecessors": self.predecessors, "schemas": self.schemas}

    def recheck(self):
        c.require(c.canonical(self.record()) == self._binding, "frozen schema input binding changed")
        h.recheck_all(self.captures)

    def folders(self):
        return tuple(Path(row["folder"]) for row in self.predecessors.values()) + tuple(
            Path(row[key + "_folder"]) for row in self.schemas.values()
            for key in ("consumer", "bridge"))


def add_input_arguments(parser, *, schemas):
    for name in PREDECESSORS:
        flag = name.replace("_", "-")
        parser.add_argument("--" + flag, type=Path, required=True)
        parser.add_argument("--" + flag + "-report-sha256", required=True)
    if schemas:
        for name in h.SCHEMAS:
            for kind in ("consumer", "bridge"):
                parser.add_argument("--" + name + "-" + kind, type=Path, required=True)
                parser.add_argument("--" + name + "-" + kind + "-report-sha256", required=True)


def input_bindings(session, args, *, schemas):
    captures, predecessors, subjects = [], {}, {}
    root = session.source.root
    for name in PREDECESSORS:
        folder = c.original_path(getattr(args, name), directory=True)
        c.require(root != folder and root not in folder.parents and folder not in root.parents,
                  "predecessor overlaps product source")
        sha = getattr(args, name + "_report_sha256")
        report = c.pinned_file(folder / ("chain.json" if name in ("baseline", "generations") else "report.json"),
                               sha, 4 << 20)
        captures.append(report)
        predecessors[name] = {"folder": str(folder), "report_sha256": sha}
    c.require(len({row["folder"] for row in predecessors.values()}) == 4,
              "four distinct original predecessor directories required")
    if schemas:
        for name, (source, _role) in h.SCHEMAS.items():
            row = {}
            for kind in ("consumer", "bridge"):
                folder = c.original_path(getattr(args, name + "_" + kind), directory=True)
                c.require(root != folder and root not in folder.parents and folder not in root.parents,
                          "schema evidence overlaps product source")
                sha = getattr(args, name + "_" + kind + "_report_sha256")
                report = c.pinned_file(folder / ("report.json" if kind == "consumer" else "bridge.json"),
                                       sha, 2 << 20)
                captures.append(report)
                row[kind + "_folder"], row[kind + "_report_sha256"] = str(folder), sha
            consumer, bridge = Path(row["consumer_folder"]), Path(row["bridge_folder"])
            c.require(bridge == consumer.with_name(consumer.name + "-bridge"),
                      "original paired consumer/bridge location required")
            original = c.capture_file(root / "examples/hia_bootstrap" / (source + ".hepta"), maximum=1 << 20)
            actual = c.capture_file(consumer / "input.hepta", maximum=1 << 20)
            c.require(original.raw == actual.raw
                      and original.sha256 == session.source.entries["examples/hia_bootstrap/" + source + ".hepta"]["sha256"],
                      "complete source and actual consumer input differ")
            captures.extend((original, actual))
            subjects[name] = row
    result = Inputs(predecessors, subjects, tuple(captures))
    result.recheck()
    return result


def inputs_from_record(session, value):
    c.require(type(value) is dict and set(value) == {"predecessors", "schemas"}
              and type(value["predecessors"]) is dict and set(value["predecessors"]) == set(PREDECESSORS)
              and type(value["schemas"]) is dict and set(value["schemas"]) == set(h.SCHEMAS),
              "complete original schema input binding required")
    args = argparse.Namespace()
    for key in PREDECESSORS:
        row = value["predecessors"][key]
        c.require(type(row) is dict and set(row) == {"folder", "report_sha256"}
                  and type(row["folder"]) is str, "original predecessor identity shape differs")
        setattr(args, key, Path(row["folder"]))
        setattr(args, key + "_report_sha256", row["report_sha256"])
    for key in h.SCHEMAS:
        row = value["schemas"][key]
        c.require(type(row) is dict and set(row) == {
            "consumer_folder", "consumer_report_sha256", "bridge_folder", "bridge_report_sha256"},
            "original schema evidence identity shape differs")
        for kind in ("consumer", "bridge"):
            c.require(type(row[kind + "_folder"]) is str, "original schema path must be a string")
            setattr(args, key + "_" + kind, Path(row[kind + "_folder"]))
            setattr(args, key + "_" + kind + "_report_sha256", row[kind + "_report_sha256"])
    return input_bindings(session, args, schemas=True)


def original_bridge(session):
    driver = h.load_source(session, "experiments/hia_word64_slot_bridge/run_word64_source_slot_bridge.py",
                           "_hia_current_schema_original_bridge_driver")
    gate = driver.admission_module()
    c.require(Path(gate.__file__).resolve() == session.source.root /
              "experiments/hia_word64_slot_bridge/word64_slot_bridge_admission.py",
              "original complete bridge admission origin differs")
    c.require(gate.current().BUDGETS == h.G3_BUDGETS, "original G3 owner budgets differ")
    return gate


def admit_schemas(session, inputs, scratch, *, profiles=("input", "response", "verify")):
    """Actual original admission is mandatory; never accept caller-supplied images."""
    c.require(type(inputs) is Inputs and tuple(inputs.schemas) == tuple(profiles),
              "complete ordered schema identity domain required")
    c.require(tuple(profiles) in (("input", "response", "verify"), ("input", "verify")),
              "explicit complete or missing schema domain required")
    inputs.recheck()
    gate = original_bridge(session)
    current = gate.current()
    c.require(current.BUDGETS == h.G3_BUDGETS, "original G3 owner budgets differ")
    p = inputs.predecessors
    context = current.CurrentG3(session.source.root, Path(p["baseline"]["folder"]),
                                p["baseline"]["report_sha256"], Path(p["generations"]["folder"]),
                                p["generations"]["report_sha256"], scratch)
    retained, images, details = [context, *inputs.captures], {}, {}
    for key in profiles:
        source, role = h.SCHEMAS[key]
        row = inputs.schemas[key]
        consumer, bridge = Path(row["consumer_folder"]), Path(row["bridge_folder"])
        original = context.selection.capture_file(
            session.source.root / "examples/hia_bootstrap" / (source + ".hepta"), 1 << 20)
        actual = context.selection.capture_file(consumer / "input.hepta", 1 << 20)
        c.require(original.raw == actual.raw, "source and actual complete schema consumer differ")
        image, meta, captures = gate.admit_bridge(
            context, bridge, row["bridge_report_sha256"], consumer, row["consumer_report_sha256"],
            Path(p["slot_packer"]["folder"]), p["slot_packer"]["report_sha256"])
        c.require(meta["all_160_predecessor_calls_admitted"] is True
                  and type(meta["classic_entry_offset"]) is int and meta["classic_entry_offset"] == 0
                  and meta["image_sha256"] == c.digest(image) and meta["source_sha256"] == c.digest(original.raw)
                  and meta["object_report_sha256"] == p["object"]["report_sha256"]
                  and meta["packer_report_sha256"] == p["slot_packer"]["report_sha256"]
                  and meta["bridge_report_sha256"] == row["bridge_report_sha256"],
                  "actual schema source/object/packer/bridge lineage differs")
        report = context.selection.capture_file(consumer / "report.json", 2 << 20)
        value = c.document(report.raw)
        c.require(c.digest(report.raw) == row["consumer_report_sha256"]
                  and type(value.get("completed_native_calls")) is int
                  and value["completed_native_calls"] == 10
                  and value.get("object_folder") == p["object"]["folder"],
                  "complete original schema compiler count, digest or object directory differs")
        retained.extend((original, actual, report, *(item for item in captures if item is not context)))
        images[key] = image
        details[key] = {"source": source, "role": role, "classic_bytes": len(image),
                        "image_sha256": c.digest(image), "source_sha256": c.digest(original.raw),
                        "compile_calls_in_original_evidence": 10, "bridge_calls_in_original_evidence": 25,
                        "original_admission": meta}
    h.recheck_all(retained)
    session.recheck()
    return images, details, tuple(retained)


def build_missing(session, inputs, output):
    c.require(not inputs.schemas, "missing-schema construction takes predecessor identities only")
    work = c.fresh_directory(output / "work", (session.source.root, *inputs.folders()))
    scratch = c.fresh_directory(output / "readmission", (session.source.root, *inputs.folders(), work))
    source_records = h.record_source(session, output)
    builder = h.load_source(session, "experiments/hia_mcp_native_rebuild/build.py",
                            "_hia_current_schema_original_builder")
    context = {"schema": "hepta.audit.current-mcp-package-inputs.v1",
               "source_root": str(session.source.root), **inputs.predecessors}
    subjects = {}
    c.create_file(output / "construction-intent.json", c.canonical({
        "status": "STARTED", "source": session.record(), "predecessors": inputs.predecessors,
        "profiles": ["input", "verify"], "parts": 4, "original_budget": h.G3_BUDGETS,
    }))
    for key in ("input", "verify"):
        name = h.SCHEMAS[key][0]
        relative = "examples/hia_bootstrap/" + name + ".hepta"
        source_pin = session.source.entries[relative]["sha256"]
        row = builder.build_role(session.source.root, context, work, relative, source_pin)
        c.require(row["source_sha256"] == source_pin, "new complete schema source changed")
        subjects[key] = {name: value for name, value in row.items() if name != "source_sha256"}
        inputs.recheck()
        session.recheck()
    admitted_inputs = Inputs(inputs.predecessors, subjects, inputs.captures)
    _images, details, retained = admit_schemas(
        session, admitted_inputs, scratch, profiles=("input", "verify"))
    tree = h.TreeCapture(work)
    body = {"schema": "hepta.audit.current-schema-missing-build.v1", "status": MISSING_STATUS,
            "binding": session.record(), "inputs": admitted_inputs.record(), "admission": details,
            "source_records": source_records, "evidence": h.pin_tree(tree, output, "evidence-custody.json"),
            "new_completed_native_calls": 70, "new_consumer_calls": 20, "new_bridge_calls": 50,
            "schema_targets_executed": False, "ordinary_profile_changed": False,
            "budgets": h.BUDGETS, "production_activated": False}
    h.recheck_all((*retained, tree))
    inputs.recheck()
    session.recheck()
    item = c.create_file(output / "missing-schemas.json", c.canonical(body))
    return body, item


def qualify(session, inputs, output):
    c.require(tuple(inputs.schemas) == tuple(h.SCHEMAS), "all three complete schema inputs required")
    work = c.fresh_directory(output / "work", (session.source.root, *inputs.folders()))
    h.require_exec_directory(work)
    source_records = h.record_source(session, output)
    c.create_file(output / "qualification-intent.json", c.canonical({
        "status": "STARTED", "source": session.record(), "inputs": inputs.record(), "budgets": h.BUDGETS,
    }))
    images, admissions, retained = admit_schemas(session, inputs, work)
    legacy = h.load_source(session, "experiments/hia_schema_controller/qualify.py",
                           "_hia_current_schema_original_qualification")
    c.require(legacy.SCHEMAS == h.SCHEMAS, "original complete schema domain differs")
    historical = c.canonical({"SOURCE": legacy.SOURCE, "PIN": legacy.PIN})
    image, compilation = legacy.build(session.source.root, work)
    products = {}
    for key, data in images.items():
        c.create_file(work / (key + ".classic.bin"), data)
        products[key] = legacy.pack(work, image, key, data)
    legacy.fixture(work)
    child = session.source.root / "experiments/hia_schema_controller/run_cases.py"
    cases = {key: legacy.exercise(session.source.root, work, key, child) for key in h.SCHEMAS}
    methods = legacy.source_tests(session.source.root, work)
    c.require(type(methods) is int and methods == 25, "complete original schema source cases required")
    c.require(c.canonical({"SOURCE": legacy.SOURCE, "PIN": legacy.PIN}) == historical,
              "historical schema pins were changed")
    c.require(sum(row["controller_calls"] for row in cases.values()) == 282
              and sum(row["native_adapter_calls"] for row in cases.values()) == 270,
              "complete original schema executable case domain required")
    records = c.capture_file(work / "records.json", maximum=16 << 20)
    actual_records = c.document(records.raw)
    c.require(type(actual_records) is list and
              len({row["tool"] for row in actual_records}) == 12, "actual service tool domain differs")
    by_name = {}
    for key, (_name, role) in h.SCHEMAS.items():
        item = c.pinned_file(work / ("hia-agent-" + role), products[key]["elf_sha256"], 1 << 20)
        c.require(len(item.raw) == products[key]["elf_bytes"], "qualified schema ELF extent differs")
        by_name[item.path.name] = item.public()
    tree = h.TreeCapture(work)
    body = {
        "schema": "hepta.audit.current-schema-controller.v1", "status": STATUS,
        "binding": session.record(), "inputs": inputs.record(), "source_records": source_records,
        "classic_admission": admissions, "compiler": compilation,
        "products": products, "product_files": by_name, "cases": cases,
        "source_tests": methods, "packing_calls": 15, "controller_calls": 282,
        "native_adapter_calls": 270, "service_tool_kinds": 12,
        "service_records_actual": len(actual_records), "original_report_service_literal": 42,
        "budgets": h.BUDGETS, "historical_pin_namespace_sha256": c.digest(historical),
        "evidence": h.pin_tree(tree, output, "evidence-custody.json"),
        "controller_installation_qualified": False, "runtime_mcp_qualified": False,
        "whole_Worker_lifecycle_qualified": False, "production_activated": False,
    }
    h.recheck_all((*retained, records, tree))
    inputs.recheck()
    h.loaded_source_origins(session.source.root)
    session.recheck()
    item = c.create_file(output / "schemas.json", c.canonical(body))
    return body, item


def main():
    h.check_cli()
    parser = h.ExplicitArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build-missing", "qualify"))
    h.add_source_arguments(parser)
    # All identity options are explicit; profiles/images cannot be selected through an environment.
    for name in PREDECESSORS:
        flag = name.replace("_", "-")
        parser.add_argument("--" + flag, type=Path, required=True)
        parser.add_argument("--" + flag + "-report-sha256", required=True)
    for name in h.SCHEMAS:
        for kind in ("consumer", "bridge"):
            parser.add_argument("--" + name + "-" + kind, type=Path)
            parser.add_argument("--" + name + "-" + kind + "-report-sha256")
    parser.add_argument("--allow-private-local-controller-qualification", action="store_true")
    args = parser.parse_args()
    c.require(args.allow_private_local_controller_qualification,
              "explicit private local controller qualification required")
    for name in h.SCHEMAS:
        for kind in ("consumer", "bridge"):
            values = (getattr(args, name + "_" + kind), getattr(args, name + "_" + kind + "_report_sha256"))
            c.require(all(v is not None for v in values) if args.action == "qualify"
                      else all(v is None for v in values), "complete action-specific schema arguments required")
    h.os.umask(0o077)
    session = h.Session.open(args.root, args.expected_head, args.expected_tree, Path(__file__))
    inputs = input_bindings(session, args, schemas=args.action == "qualify")
    output = None
    try:
        output = c.fresh_directory(args.output, (session.source.root, HERE.parent,
                                                 *inputs.folders()))
        h.require_exec_directory(output)
        body, item = (qualify if args.action == "qualify" else build_missing)(session, inputs, output)
        print(c.json.dumps({"status": body["status"], "report": str(item.path),
                           "sha256": item.sha256, "production_activated": False}), flush=True)
    except BaseException as error:
        h.failure(output, args.action, error)
        raise


if __name__ == "__main__":
    h.run_cli(main)
