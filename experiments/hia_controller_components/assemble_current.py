"""Build and privately assemble an explicitly bound current-source controller.

The historical f943 assembly entry, its pins, and default deployments stay
unchanged. Each component command and installer oracle is the original source
implementation. A successful result is a private package qualification only.
"""
from __future__ import annotations
import argparse
import importlib.util
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
_COMMON = HERE / "current_controller.py"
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
COMPONENT_STATUS = "CURRENT_SOURCE_CONTROLLER_COMPONENTS_BUILT_PRIVATE"
STATUS = "CURRENT_SOURCE_PRIVATE_CONTROLLER_INSTALL_PASS"


def components(session, output):
    h.require_exec_directory(output)
    area = c.fresh_directory(output / "components", (session.source.root,))
    controls = c.fresh_directory(output / "controls", (session.source.root, area))
    temporary = c.fresh_directory(output / "temporary", (session.source.root, area, controls))
    records = h.record_source(session, output)
    rows, retained = {}, []
    for kind, (script, flag, _schema, _tests) in h.COMPONENTS.items():
        folder = area / kind
        result, command = h.run_original(session, script, [flag, folder], controls, kind, temporary)
        report, products, captures, tree = h.component_report(session, kind, folder)
        rows[kind] = {
            "folder": str(folder), "report_sha256": captures[0].sha256,
            "command_result": {"path": str(command.path), "sha256": command.sha256},
            "products": {name: item.public() for name, item in products.items()},
            "evidence": h.pin_tree(tree, output, kind + "-evidence.json"),
            "original_complete": report["complete"],
        }
        retained.extend((*captures, tree, command))
    body = {
        "schema": "hepta.audit.current-controller-components.v1", "status": COMPONENT_STATUS,
        "output": str(output), "binding": session.record(), "source_records": records,
        "components": rows, "budgets": h.BUDGETS,
        "component_bootstrap_route": "Original default B0/Python/GNU ld -> B1/B2; not a whole native cold gate.",
        "qualified_scope": "Original 26 stdio and 58 prepare/receipt/supervisor methods plus actual component construction.",
        "pending_behavior_scopes": ["job-entry", "job-submit", "job-observation", "job-cancel", "job-launch"],
        "controller_installation_qualified": False, "whole_Worker_lifecycle_qualified": False,
        "production_activated": False,
    }
    h.recheck_all(retained)
    session.recheck()
    item = c.create_file(output / "components.json", c.canonical(body))
    return body, item


def verify_binding(session, binding, entry):
    expected = session.record()
    captures = h.qualifier_capture(entry)
    expected["qualifier_sources"] = [item.public() for item in captures]
    c.require(type(binding) is dict and c.canonical(binding) == c.canonical(expected),
              "original source/qualifier/interpreter binding differs")
    return captures


def verify_source_records(session, folder, values):
    c.require(type(values) is dict and set(values) == {"commit", "tree", "custody"},
              "all original source records required")
    expected = {
        "commit": ("source-commit.raw", session.source.commit_raw),
        "tree": ("source-tree.raw", session.source.tree_raw),
        "custody": ("source-custody.json", c.canonical(session.source.record())),
    }
    captures = []
    for key, (name, raw) in expected.items():
        item = c.capture_file(folder / name, maximum=32 << 20)
        c.require(item.raw == raw and item.public() == values[key],
                  "original full source record bytes or physical identity differ")
        captures.append(item)
    return tuple(captures)


def admit_components(session, path, expected_sha):
    record = c.pinned_file(path, expected_sha, 8 << 20)
    c.require(record.path.name == "components.json", "original current component record required")
    folder = c.original_path(record.path.parent, directory=True)
    doc = c.document(record.raw)
    c.require(type(doc) is dict and doc.get("schema") == "hepta.audit.current-controller-components.v1"
              and doc.get("status") == COMPONENT_STATUS and doc.get("output") == str(folder)
              and doc.get("budgets") == h.BUDGETS
              and doc.get("production_activated") is False
              and doc.get("controller_installation_qualified") is False
              and doc.get("whole_Worker_lifecycle_qualified") is False
              and type(doc.get("components")) is dict
              and set(doc["components"]) == set(h.COMPONENTS), "complete original component record required")
    captures = [record, *verify_binding(session, doc.get("binding"), Path(__file__))]
    captures.extend(verify_source_records(session, folder, doc.get("source_records")))
    products = {}
    for kind, (script, flag, _schema, _tests) in h.COMPONENTS.items():
        row = doc["components"][kind]
        original = folder / "components" / kind
        c.require(type(row) is dict and row.get("folder") == str(original)
                  and row.get("original_complete") is True, "original component location/completion differs")
        report = c.pinned_file(original / "REPORT.json", row.get("report_sha256"), 8 << 20)
        value, actual, retained, tree = h.component_report(session, kind, original)
        c.require(c.canonical(value) == c.canonical(c.document(report.raw))
                  and row.get("products") == {name: item.public() for name, item in actual.items()},
                  "original component report/product custody differs")
        command = row.get("command_result")
        c.require(type(command) is dict and set(command) == {"path", "sha256"}
                  and command["path"] == str(folder / "controls" / (kind + "-result.json")),
                  "original component command path differs")
        command_file = c.pinned_file(Path(command["path"]), command["sha256"], 65536)
        h.check_original_result(session, c.document(command_file.raw), script, [flag, original],
                                folder / "controls", kind, folder / "temporary")
        c.require(not set(products) & set(actual), "duplicate original component product")
        products.update(actual)
        captures.extend((report, command_file, *retained, tree, h.verify_tree_record(tree, row["evidence"])))
    h.recheck_all(captures)
    session.recheck()
    return doc, products, tuple(captures)


def current_schema_module(session):
    path = HERE.parent / "hia_schema_controller/qualify_current.py"
    retained = session.require_qualifier(path)
    name = "_hia_current_schema_for_controller_assembly"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    module = sys.modules[name]
    c.require(Path(module.__file__).resolve() == path, "current schema qualifier origin differs")
    retained.recheck()
    return module


def admit_schemas(session, path, expected_sha, scratch):
    record = c.pinned_file(path, expected_sha, 16 << 20)
    c.require(record.path.name == "schemas.json", "original current schema record required")
    folder = c.original_path(record.path.parent, directory=True)
    doc = c.document(record.raw)
    c.require(type(doc) is dict, "original schema qualification must be an object")
    q = current_schema_module(session)
    captures = [record, *verify_binding(session, doc.get("binding"), Path(q.__file__))]
    c.require(type(doc) is dict and doc.get("schema") == "hepta.audit.current-schema-controller.v1"
              and doc.get("status") == q.STATUS and doc.get("budgets") == h.BUDGETS
              and type(doc.get("source_tests")) is int and doc["source_tests"] == 25
              and type(doc.get("packing_calls")) is int and doc["packing_calls"] == 15
              and type(doc.get("controller_calls")) is int and doc["controller_calls"] == 282
              and type(doc.get("native_adapter_calls")) is int and doc["native_adapter_calls"] == 270
              and doc.get("controller_installation_qualified") is False
              and doc.get("runtime_mcp_qualified") is False
              and doc.get("production_activated") is False, "complete original schema qualification required")
    captures.extend(verify_source_records(session, folder, doc.get("source_records")))
    inputs = q.inputs_from_record(session, doc.get("inputs"))
    images, details, original = q.admit_schemas(session, inputs, scratch)
    c.require(c.canonical(details) == c.canonical(doc.get("classic_admission")),
              "fresh complete schema admission differs from original qualification")
    captures.extend(original)
    expected_names = {"hia-agent-" + role for _, role in h.SCHEMAS.values()}
    c.require(type(doc.get("product_files")) is dict and set(doc["product_files"]) == expected_names
              and type(doc.get("products")) is dict and set(doc["products"]) == set(h.SCHEMAS)
              and type(doc.get("cases")) is dict and set(doc["cases"]) == set(h.SCHEMAS),
              "all three original schema products/cases required")
    products = {}
    for key, (_name, role) in h.SCHEMAS.items():
        name = "hia-agent-" + role
        product = c.capture_file(folder / "work" / name, maximum=1 << 20)
        classic = c.capture_file(folder / "work" / (key + ".classic.bin"), maximum=1 << 20)
        case = c.capture_file(folder / "work" / (key + ".stdout"), maximum=8 << 20)
        c.require(product.public() == doc["product_files"][name]
                  and product.sha256 == doc["products"][key]["elf_sha256"]
                  and classic.raw == images[key] and c.document(case.raw) == doc["cases"][key],
                  "original schema product/classic/case bytes differ")
        products[name] = product
        captures.extend((product, classic, case))
    tree = h.TreeCapture(folder / "work")
    captures.extend((tree, h.verify_tree_record(tree, doc["evidence"])))
    h.recheck_all(captures)
    session.recheck()
    return doc, products, tuple(captures)


def stage_inputs(products, stage):
    expected = set(h.ROLES) | set(h.TOOLS) | {h.INSTALLER}
    c.require(set(products) == expected and len(products) == 23,
              "exact 19 roles plus installer and three tools required")
    staged = {}
    for name in sorted(products):
        source = products[name]
        source.recheck()
        c.create_file(stage / name, source.raw)
        (stage / name).chmod(0o400 if name == h.CATALOG else 0o500)
        item = c.capture_file(stage / name, maximum=64 << 20)
        c.require(item.raw == source.raw, "private staging copy differs")
        staged[name] = item
    return staged


def refusal_domain():
    controls = {
        "unsealed_request", "unsealed_runner", "wrong_tool_pin", "wrong_role_pin",
        "expired_deadline", "duplicate_capability", "same_directory_inode",
        "nonempty_scratch", "writable_role", "bound_wrong_protocol", "nonzero_reserved",
        "legacy_request", "wrong_count", "truncated_request", "trailing_request",
    }
    wanted = {name: 65 for name in controls | {"oversize_" + name for name in h.ROLES}}
    wanted.update(missing_role=74, symlink_role=74)
    c.require(len(wanted) == 36, "original installer refusal domain changed")
    return wanted


def check_installation(stage, positive, negative):
    """Reconcile original native installer outputs and every refusal case."""
    staged = {name: c.capture_file(stage / name, maximum=64 << 20)
              for name in (*h.ROLES, *h.TOOLS, h.INSTALLER)}
    captures = list(staged.values())
    a_file = c.capture_file(positive / "qualification.json", maximum=4 << 20)
    b_file = c.capture_file(negative / "report.json", maximum=4 << 20)
    a, b = c.document(a_file.raw), c.document(b_file.raw)
    roles = {name: staged[name].sha256 for name in h.ROLES}
    tools = {name: staged[name].sha256 for name in h.TOOLS}
    manifest = c.canonical({"schema": "hepta.hia.mcp.controller.v26", "files": roles})
    c.require(type(a) is dict and type(b) is dict and a.get("status") == b.get("status") == "passed"
              and type(a.get("rc")) is int and a["rc"] == 0
              and type(a.get("stdout_bytes")) is int and a["stdout_bytes"] == 96
              and type(a.get("stderr_bytes")) is int and a["stderr_bytes"] == 0
              and a.get("scratch_empty") is True and a.get("independent_inventory_matches") is True
              and a.get("component_sha256") == b.get("component_sha256") == staged[h.INSTALLER].sha256
              and a.get("roles") == roles and type(a.get("tools")) is list
              and len(a["tools"]) == 3
              and {Path(row["path"]).name: row["sha256"] for row in a["tools"]} == tools
              and all(row["path"] == str(stage / Path(row["path"]).name) for row in a["tools"]),
              "native installer scope, component, roles or tools differ")
    stdout = c.capture_file(positive / "stdout.bin", maximum=96)
    stderr = c.capture_file(positive / "stderr.bin", maximum=0)
    c.require(len(stdout.raw) == 96 and not stderr.raw, "native installation receipt extent differs")
    magic, protocol, count, package, receipt_manifest, reserved = struct.unpack("<8sQQ32s32sQ", stdout.raw)
    c.require((magic, protocol, count, reserved) == (b"HIACTO01", 26, 20, 0)
              and package.hex() == a.get("controller_package_sha256")
              and receipt_manifest.hex() == a.get("controller_manifest_sha256") == c.digest(manifest),
              "actual native package/manifest receipt differs")
    installed = c.original_path(positive / "controller" / package.hex(), directory=True)
    c.require({path.name for path in installed.iterdir()} == set(h.ROLES) | {"hia-controller.json"},
              "complete 20-file installed package required")
    for name in h.ROLES:
        item = c.capture_file(installed / name, maximum=64 << 20)
        c.require(item.raw == staged[name].raw, "installed bytes differ from staged qualified input")
        captures.append(item)
    installed_manifest = c.capture_file(installed / "hia-controller.json", maximum=65536)
    c.require(installed_manifest.raw == manifest, "installed native manifest differs")
    trace = c.capture_file(positive / "trace.log", maximum=64 << 20)
    execs = [row for row in trace.raw.decode().splitlines() if "execve(" in row or "execveat(" in row]
    c.require(execs == a.get("exec_records") and len(execs) == 87
              and not any("python" in row or "/bin/sh" in row or "/usr/bin/cc" in row for row in execs),
              "original 87-exec native installer inventory differs")
    c.require(not list((positive / "scratch").iterdir()), "native installer scratch not empty")
    wanted = refusal_domain()
    cases = b.get("cases")
    c.require(type(b.get("count")) is int and b["count"] == 36
              and type(cases) is list and len(cases) == 36
              and {row.get("case") for row in cases} == set(wanted), "complete original refusal domain required")
    for row in cases:
        c.require(type(row.get("rc")) is int and row["rc"] == wanted[row["case"]]
                  and all(type(row.get(key)) is int and row[key] == 0
                          for key in ("stdout_bytes", "stderr_bytes", "published_entries")),
                  "original refusal code/output/publication differs")
        c.require(not list((negative / row["case"] / "controller").iterdir()),
                  "refused native installer published an entry")
    bound = c.capture_file(negative / "bound_wrong_protocol/trace.log", maximum=8 << 20)
    actual_execs = bound.raw.decode().count("execveat(")
    row = next(row for row in cases if row["case"] == "bound_wrong_protocol")
    c.require(type(row.get("actual_native_child_exec")) is int
              and row["actual_native_child_exec"] == actual_execs and actual_execs >= 2,
              "actual refused native child trace differs")
    captures.extend((a_file, b_file, stdout, stderr, installed_manifest, trace, bound))
    h.recheck_all(captures)
    return {
        "package_id": package.hex(), "manifest_sha256": installed_manifest.sha256,
        "installed_directory": str(installed), "roles": roles, "stage_pins": {
            name: item.sha256 for name, item in staged.items()},
        "positive_report_sha256": a_file.sha256, "refusal_report_sha256": b_file.sha256,
        "positive_exec_records": 87, "refusal_cases": 36, "receipt_bytes": 96,
        "installed_files": 20, "installed_manifest": installed_manifest.public(),
    }, tuple(captures)


def assemble(session, output, components_path, components_sha, schemas_path, schemas_sha):
    h.require_exec_directory(output)
    controls = c.fresh_directory(output / "controls", (session.source.root,))
    temporary = c.fresh_directory(output / "temporary", (session.source.root, controls))
    scratch = c.fresh_directory(output / "schema-readmission", (session.source.root, controls, temporary))
    source_records = h.record_source(session, output)
    components_doc, products, component_captures = admit_components(session, components_path, components_sha)
    schemas_doc, schema_products, schema_captures = admit_schemas(session, schemas_path, schemas_sha, scratch)
    c.require(not set(products) & set(schema_products), "duplicate schema/component input")
    products.update(schema_products)
    catalog = c.capture_file(session.source.root / "docs" / h.CATALOG, maximum=64 << 20)
    c.require(catalog.sha256 == session.source.entries["docs/" + h.CATALOG]["sha256"],
              "catalog differs from exact source")
    products[h.CATALOG] = catalog
    stage = c.fresh_directory(output / "release", (session.source.root, components_path.parent, schemas_path.parent))
    staged = stage_inputs(products, stage)
    command_captures = []
    for suffix in ("", "_refusals"):
        script = "tools/qualify_hia_controller_install" + suffix + ".py"
        target = output / ("action" + suffix)
        arguments = ["--source", session.source.root, "--release", stage,
                     "--runner", stage / "hia-subprocess", "--component", stage / h.INSTALLER,
                     "--output", target]
        _result, record = h.run_original(session, script, arguments, controls,
                                         "install" + suffix, temporary)
        command_captures.append(record)
        h.recheck_all((*component_captures, *schema_captures, *staged.values(), catalog))
    installation, installed_captures = check_installation(stage, output / "action", output / "action_refusals")
    body = {
        "schema": "hepta.audit.current-controller-install.v1", "status": STATUS,
        "binding": session.record(), "source_records": source_records,
        "component_record": {"path": str(components_path), "sha256": components_sha},
        "schema_record": {"path": str(schemas_path), "sha256": schemas_sha},
        "installation": installation,
        "original_commands": [item.public() for item in command_captures],
        "budgets": h.BUDGETS, "private_installation": True,
        "historical_assembly_pins_changed": False, "default_changed": False,
        "production_activated": False, "runtime_mcp_qualified": False,
        "whole_Worker_lifecycle_qualified": False,
        "scope": "Original component, three-schema and private v26 install/refusal gates; discovery is separate.",
    }
    h.recheck_all((*component_captures, *schema_captures, *staged.values(),
                   *command_captures, *installed_captures, catalog))
    session.recheck()
    item = c.create_file(output / "controller.json", c.canonical(body))
    return body, item


def main():
    h.check_cli()
    parser = h.ExplicitArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("components", "assemble"))
    h.add_source_arguments(parser)
    parser.add_argument("--components", type=Path)
    parser.add_argument("--components-sha256")
    parser.add_argument("--schemas", type=Path)
    parser.add_argument("--schemas-sha256")
    parser.add_argument("--allow-private-local-controller-install", action="store_true")
    args = parser.parse_args()
    c.require(args.allow_private_local_controller_install, "explicit private local controller operation required")
    selected = (args.components, args.components_sha256, args.schemas, args.schemas_sha256)
    c.require(all(value is not None for value in selected) if args.action == "assemble"
              else all(value is None for value in selected), "complete action-specific controller inputs required")
    h.os.umask(0o077)
    extra = (HERE.parent / "hia_schema_controller/qualify_current.py",) if args.action == "assemble" else ()
    session = h.Session.open(args.root, args.expected_head, args.expected_tree, Path(__file__),
                             extra_qualifier_files=extra)
    forbidden = [session.source.root, HERE.parent]
    if args.action == "assemble":
        component = c.pinned_file(args.components, args.components_sha256, 8 << 20)
        schema = c.pinned_file(args.schemas, args.schemas_sha256, 16 << 20)
        q = current_schema_module(session)
        schema_doc = c.document(schema.raw)
        c.require(type(schema_doc) is dict, "original schema record must be an object")
        inputs = q.inputs_from_record(session, schema_doc.get("inputs"))
        forbidden.extend((component.path.parent, schema.path.parent, *inputs.folders()))
    output = None
    try:
        output = c.fresh_directory(args.output, forbidden)
        if args.action == "components":
            body, record = components(session, output)
        else:
            body, record = assemble(session, output, args.components, args.components_sha256,
                                    args.schemas, args.schemas_sha256)
        print(c.json.dumps({"status": body["status"], "report": str(record.path),
                           "sha256": record.sha256, "production_activated": False}), flush=True)
    except BaseException as error:
        h.failure(output, args.action, error)
        raise


if __name__ == "__main__":
    h.run_cli(main)
