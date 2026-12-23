"""Complete current MCP source/product admission and exact native-pack checks.

Compilation and ABI conversion are independently admitted before packaging.
Only digest/inode custody of each large bridge evidence directory is retained
after its full admission, avoiding one retained copy of every case backing per
consumer. Actual classic images and small origin records remain explicit.
"""
from __future__ import annotations
import importlib
import importlib.util
import os
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
MANIFEST_SCHEMA = "hepta.audit.current-mcp-package-inputs.v1"
LINEAGE_SCHEMA = "hepta.audit.current-mcp-package-lineage.v1"
REPORT_SCHEMA = "hepta.audit.current-mcp-package.v1"
STATUS = "CURRENT_MCP_THREE_NATIVE_ELFS_ASSEMBLED_UNEXECUTED"
SOURCE_FILES = ("README.md", "package_admission.py", "run_current_mcp_package.py",
                "owned_package_packer.py", "test_current_mcp_package.py")
PRODUCT_FILES = {"bridge": "hia-mcp-job-bridge", "audit": "hia-mcp-request-audit", "service": "hia-mcp-service"}
CALL_FILES = ("request.json", "package-source-map.json", "packer.classic.bin", "input.packet",
    "child.stdout.raw", "child.stderr.raw", "owner.json", "owner.json.request.json",
    "owner.json.stdout.log", "owner.json.stderr.log", "native-result.json",
    "output.backing.bin", "workspace.backing.bin", "produced.bin")
SCOPE = "actual admitted HIA packers assembled complete original bridge/audit/service ELF bytes; services unexecuted"


def module_at(name, path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    module = sys.modules[name]
    if Path(module.__file__).resolve() != path:
        raise ValueError("explicit package driver import origin differs")
    return module


def native():
    return module_at("_hia_current_mcp_owned_packer", HERE / "owned_package_packer.py")


def bridge():
    path = HERE.parent / "hia_word64_slot_bridge/run_word64_source_slot_bridge.py"
    return module_at("_hia_current_mcp_source_bridge", path).admission_module()


def current():
    return bridge().current()


def catalog(root):
    module = importlib.import_module("tools.hia_mcp_author_closure")
    native().require(Path(module.__file__).resolve() == root / "tools/hia_mcp_author_closure.py"
        and len(module.ROLE_PATHS) == 64 and len(set(module.ROLE_PATHS.values())) == 62,
        "complete current MCP role/source domain required")
    return module


def absolute(value):
    return type(value) is str and Path(value).is_absolute() and str(Path(value)) == value and ".." not in Path(value).parts


def validate_manifest(value, root, role_paths):
    a, n = current(), native()
    n.require(type(value) is dict and set(value) == {"schema", "source_root", "baseline", "generations",
        "object", "slot_packer", "consumers"} and value["schema"] == MANIFEST_SCHEMA
        and value["source_root"] == str(root), "closed current MCP package manifest required")
    for key in ("baseline", "generations", "object", "slot_packer"):
        item = value[key]
        n.require(type(item) is dict and set(item) == {"folder", "report_sha256"}
            and absolute(item["folder"]) and a.check_digest(item["report_sha256"]),
            "explicit complete package predecessor folder/digest required: " + key)
    rows = value["consumers"]
    n.require(len(role_paths) == 64 and len(set(role_paths.values())) == 62
        and type(rows) is dict and set(rows) == set(role_paths.values()), "all 62 complete current MCP sources required")
    keys = {"source_sha256", "consumer_folder", "consumer_report_sha256", "bridge_folder", "bridge_report_sha256"}
    for path, row in rows.items():
        n.require(type(row) is dict and set(row) == keys
            and absolute(row["consumer_folder"]) and absolute(row["bridge_folder"])
            and all(a.check_digest(row[key]) for key in ("source_sha256", "consumer_report_sha256", "bridge_report_sha256")),
            "explicit full consumer and classic-bridge origin required: " + path)
    n.require(len({row["consumer_folder"] for row in rows.values()}) == 62
        and len({row["bridge_folder"] for row in rows.values()}) == 62,
        "each distinct complete source requires its original consumer and bridge evidence")


def snapshot(selection, observer):
    a = current()
    a.require({path.name for path in HERE.iterdir()} == set(SOURCE_FILES),
              "closed current MCP package driver members required")
    tree = a.EvidenceTree(HERE, selection)
    a.require(set(tree.files) == set(SOURCE_FILES), "closed current MCP package driver inventory required")
    captures = tuple(selection.capture_file(HERE / name, a.LIMIT) for name in SOURCE_FILES)
    raw = observer.canonical({"schema": "hepta.audit.current-mcp-package-source-map.v1", "root": str(HERE),
        "files": {item.path.name: {"bytes": len(item.raw), "sha256": a.digest(item.raw)} for item in captures}})
    return raw, (*captures, tree)


def families(root):
    closure = catalog(root)
    result = {}
    for name, author, magic, roles in (
            ("bridge", "job_bridge", b"HIAJBP01", closure.BRIDGE_ROLES),
            ("audit", "request_audit", b"HIARAU05", closure.AUDIT_ROLES),
            ("service", "service", b"HIAMSP03", closure.SERVICE_ROLES)):
        module = importlib.import_module("tools.generate_hia_mcp_" + author)
        native().require(Path(module.__file__).resolve() == root / ("tools/generate_hia_mcp_" + author + ".py")
            and tuple(module.ROLES) == roles, "original complete MCP role order required")
        prefix, holes = module.template()
        maximum, workspace = native().FAMILIES[name]
        result[name] = {"name": name, "roles": roles, "magic": magic, "prefix": prefix, "holes": holes,
            "maximum": maximum, "workspace": workspace,
            "packer_source": closure.ROLE_PATHS[name + ":packer"],
            "paths": {role: closure.ROLE_PATHS[name + ":" + role]
                      for role in roles if not (name == "service" and role in ("bridge", "audit"))}}
    return result


def composition(spec, parts):
    n = native()
    roles, prefix, holes = spec["roles"], spec["prefix"], spec["holes"]
    n.require(type(parts) is dict and set(parts) == set(roles), "complete ordered MCP component bodies required")
    for role in roles:
        maximum = 16 << 20 if spec["name"] == "service" and role in ("bridge", "audit") else 1 << 20
        n.require(type(parts[role]) is bytes and 0 < len(parts[role]) <= maximum,
                  "MCP component exceeds its original packer bound: " + role)
    size = len(prefix) + sum(len(parts[name]) for name in roles)
    n.require(176 < size <= spec["maximum"], "complete MCP ELF exceeds its original family capacity")
    expected = bytearray(prefix)
    struct.pack_into("<QQ", expected, 96, size, size)
    offset = len(prefix)
    for role in roles:
        at = holes[role]
        struct.pack_into("<i", expected, at, offset - at - 4)
        offset += len(parts[role])
    extra = b""
    if spec["name"] == "service":
        for role in ("bridge", "audit"):
            struct.pack_into("<I", expected, holes[role + "_size"], len(parts[role]))
            pin = bytes.fromhex(n.digest(parts[role]))
            at = holes[role + "_pin"]
            expected[at:at + 32] = pin
            extra += pin
    body = b"".join(parts[name] for name in roles)
    packet = spec["magic"] + b"".join(struct.pack("<Q", len(parts[name])) for name in roles) + extra + body
    n.require(len(packet) <= 64 << 20, "original native package input capacity exceeded")
    return packet, bytes(expected) + body


def case_names(spec):
    names = ["complete", "truncated", "trailing", "wrong-magic"]
    if spec["name"] == "audit":
        names += ["empty", "old-composition-version", *("empty-" + role for role in spec["roles"])]
    return tuple(names)


def cases(spec, packet, expected):
    """Original compose refusals plus all original audit empty-role cases."""
    capacity = len(expected) if spec["name"] == "service" else spec["maximum"]
    # Produce at most one mutated full packet at a time, including the 21
    # audit empty-role controls. The original packet and case order remain.
    yield "complete", packet, capacity, len(expected)
    yield "truncated", packet[:-1], capacity, 0xffffffff
    yield "trailing", packet + b"\0", capacity, 0xffffffff
    yield "wrong-magic", b"\0" * 8 + packet[8:], capacity, 0xffffffff
    if spec["name"] == "audit":
        yield "empty", b"", capacity, 0xffffffff
        yield "old-composition-version", b"HIARAU01" + packet[8:], capacity, 0xffffffff
        for index, role in enumerate(spec["roles"]):
            changed = bytearray(packet)
            struct.pack_into("<Q", changed, 8 + index * 8, 0)
            yield "empty-" + role, bytes(changed), capacity, 0xffffffff



def retain_frontend_tree(consumer_report, trees, selection):
    """Retain custody after full bridge/consumer admission; authorize no image."""
    a, n, w = current(), native(), bridge().word64()
    frontend = w.sibling("word64_frontend_admission")
    n.require(type(consumer_report) is dict and consumer_report.get("schema") in
        (w.REPORT_SCHEMA, frontend.REPORT_SCHEMA), "closed admitted consumer profile required")
    if consumer_report["schema"] == w.REPORT_SCHEMA:
        n.require("frontend_folder" not in consumer_report,
                  "legacy consumer cannot introduce a frontend origin")
        return None
    value = consumer_report.get("frontend_folder")
    expected = consumer_report.get("frontend_report_sha256")
    n.require(absolute(value) and a.check_digest(expected), "explicit admitted frontend origin required")
    folder = Path(value)
    n.require(folder.resolve(strict=True) == folder, "canonical frontend origin required")
    pinned = selection.capture_file(folder / "report.json", 2 << 20)
    n.require(n.digest(pinned.raw) == expected, "actual frontend origin report changed")
    for key in trees:
        other = Path(key)
        n.require(folder == other or (folder not in other.parents and other not in folder.parents),
                  "frontend origin overlaps another retained evidence root")
    if value not in trees:
        trees[value] = a.EvidenceTree(folder, selection)
    tree = trees[value]
    pinned.recheck()
    tree.recheck()
    return tree


def prepare(context, manifest_path, expected_sha):
    # No prepared value leaves this function until the original full context
    # and all retained captures pass the scope's closing boundary.
    with current().prepare_admission(context) as admission:
        prepared = _prepare(context, manifest_path, expected_sha, admission)
    return prepared


def _prepare(context, manifest_path, expected_sha, admission):
    b, a, n = bridge(), current(), native()
    a.check_context(context, admission=admission)
    observer, selection = context.observer, context.selection
    retained = selection.capture_file(Path(manifest_path), 1 << 20)
    n.require(a.check_digest(expected_sha) and n.digest(retained.raw) == expected_sha, "explicit MCP manifest digest differs")
    value, closure = n.document(retained.raw), catalog(context.root)
    validate_manifest(value, context.root, closure.ROLE_PATHS)
    n.require(value["baseline"] == {"folder": str(context.baseline), "report_sha256": context.baseline_sha}
        and value["generations"] == {"folder": str(context.generations), "report_sha256": context.generations_sha},
        "manifest must use the actual admitted complete current context")
    package_pins, package_captures = snapshot(selection, observer)
    word64_pins, word64_captures = b.word64().snapshot(selection, observer)
    bridge_pins, bridge_captures = b.snapshot(selection, observer)
    object_folder = Path(value["object"]["folder"]).resolve(strict=True)
    packer_folder = Path(value["slot_packer"]["folder"]).resolve(strict=True)
    n.require(str(object_folder) == value["object"]["folder"] and str(packer_folder) == value["slot_packer"]["folder"],
              "original package predecessor folders required")
    trees = {str(path): a.EvidenceTree(path, selection) for path in (object_folder, packer_folder)}
    images, sources, captures = {}, {}, [retained, *package_captures, *word64_captures, *bridge_captures]
    # Python authors are already in CurrentG3's exact source map. Capture the
    # assembly companions explicitly: they are outside that *.py inventory.
    adapter_captures = tuple(selection.capture_file(context.root / ("tools/hia_mcp_" + name + "_syscalls.S"), a.LIMIT)
                             for name in ("job_bridge", "request_audit", "service"))
    captures.extend(adapter_captures)
    for path, row in sorted(value["consumers"].items()):
        source = selection.capture_file(context.root / path, a.LIMIT)
        n.require(n.digest(source.raw) == row["source_sha256"], "current complete MCP source differs: " + path)
        consumer_folder, bridge_folder = Path(row["consumer_folder"]), Path(row["bridge_folder"])
        for folder in (consumer_folder, bridge_folder):
            n.require(folder.resolve(strict=True) == folder, "original consumer/bridge evidence path required")
            n.require(str(folder) not in trees, "overlapping package evidence directories")
            trees[str(folder)] = a.EvidenceTree(folder, selection)
        image, metadata, large_captures = b.admit_bridge(context, bridge_folder, row["bridge_report_sha256"],
            consumer_folder, row["consumer_report_sha256"], packer_folder, value["slot_packer"]["report_sha256"], admission=admission)
        consumer_origin = selection.capture_file(consumer_folder / "report.json", 2 << 20)
        consumer_report = n.document(consumer_origin.raw)
        n.require(metadata["source_sha256"] == row["source_sha256"]
            and metadata["word64_driver_source_map_sha256"] == n.digest(word64_pins)
            and metadata["bridge_driver_source_map_sha256"] == n.digest(bridge_pins)
            and metadata["object_report_sha256"] == value["object"]["report_sha256"]
            and consumer_report["object_folder"] == str(object_folder)
            and consumer_report["object_report_sha256"] == value["object"]["report_sha256"]
            and n.digest(consumer_origin.raw) == row["consumer_report_sha256"]
            and metadata["classic_entry_offset"] == 0 and n.digest(image) == metadata["image_sha256"]
            and 0 < len(image) <= a.LIMIT, "complete MCP role does not bind its actual current source/object: " + path)
        frontend_tree = retain_frontend_tree(consumer_report, trees, selection)
        for item in large_captures:
            a.recheck_capture(context, item, admission)
        if frontend_tree is not None:
            frontend_tree.recheck()
        # Retain digest-and-inode trees after full independent admission. Do
        # not retain 62 copies of all 25 guarded ABI-conversion output pairs.
        trees[str(consumer_folder)].recheck()
        trees[str(bridge_folder)].recheck()
        consumer_origin.recheck()
        del large_captures
        images[path] = image
        sources[path] = {"source_bytes": len(source.raw), "source_sha256": row["source_sha256"],
                         "image_bytes": len(image), "image_sha256": n.digest(image), "origin": metadata}
        captures.append(source)
    lineage = observer.canonical({"schema": LINEAGE_SCHEMA, "manifest_sha256": expected_sha,
        "source_root": str(context.root), "source_map_sha256": n.digest(context.pins),
        "driver_source_map_sha256": n.digest(context.driver_pins),
        "word64_driver_source_map_sha256": n.digest(word64_pins),
        "bridge_driver_source_map_sha256": n.digest(bridge_pins),
        "package_driver_source_map_sha256": n.digest(package_pins),
        "baseline_chain_report_sha256": context.baseline_sha, "generations_report_sha256": context.generations_sha,
        "object_report_sha256": value["object"]["report_sha256"],
        "slot_packer_report_sha256": value["slot_packer"]["report_sha256"],
        "adapter_sources": {str(item.path.relative_to(context.root)): {
            "bytes": len(item.raw), "sha256": n.digest(item.raw)} for item in adapter_captures},
        "roles": closure.ROLE_PATHS, "sources": sources, "all_62_complete_sources_admitted": True,
        "all_160_predecessor_calls_admitted": True, "complete_original_ABI_bridge_controls_admitted": True,
        "target_services_executed": False})
    prepared = {"context": context, "manifest": value, "manifest_raw": retained.raw,
        "manifest_sha256": expected_sha, "lineage": lineage, "images": images,
        "package_pins": package_pins, "trees": tuple(trees.values()), "captures": tuple(captures),
        "families": families(context.root)}
    recheck(prepared)
    return prepared


def recheck(prepared):
    for item in (*prepared["captures"], *prepared["trees"]):
        item.recheck()
    context = prepared["context"]
    context.recheck()
    native().require(snapshot(context.selection, context.observer)[0] == prepared["package_pins"],
                     "MCP package driver source inventory changed")


def owner_completed(owner):
    cleanup = owner.get("cleanup")
    return (owner.get("status") == "OWNED_PROCESS_COMPLETED" and type(owner.get("returncode")) is int
        and owner["returncode"] == 0 and type(owner.get("supervisor_returncode")) is int
        and owner["supervisor_returncode"] == 0 and owner.get("timed_out") is False
        and owner.get("exit_observed_before_deadline") is True and owner.get("qualification_seconds") == 120
        and owner.get("cleanup_seconds") == 3 and type(cleanup) is dict and cleanup.get("complete") is True
        and cleanup.get("observed_echild") is True and cleanup.get("leader_reaped") is True
        and cleanup.get("remaining_direct_children") == [] and cleanup.get("errors") == []
        and owner.get("event_overflow") is False)


def bind_owner(folder, declared, context, request_sha):
    a, n = current(), native()
    selection = context.selection
    receipt = selection.capture_file(folder / "owner.json", 1 << 20)
    request = selection.capture_file(folder / "owner.json.request.json", 65536)
    implementation = selection.capture_file(context.root / "tools/hia_selfhost_process_owner.py", a.LIMIT)
    actual, wanted = n.document(receipt.raw), n.document(request.raw)
    command_tail = [str(HERE / "owned_package_packer.py"), "--request", str(folder / "request.json"),
                    "--request-sha256", request_sha]
    n.require(n.canonical(declared) == n.canonical({**actual, "receipt_sha256": n.digest(receipt.raw), "supervisor_returncode": 0})
        and owner_completed(declared) and actual["request_sha256"] == n.digest(request.raw)
        and actual["implementation_sha256"] == wanted["implementation_sha256"] == n.digest(implementation.raw)
        and actual["schema"] == wanted["schema"] and wanted["cwd"] == str(folder)
        and wanted["env"] == {"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1"}
        and wanted["qualification_seconds"] == 120 and wanted["cleanup_seconds"] == 3
        and wanted["receipt_path"] == str(folder / "owner.json")
        and wanted["stdout_path"] == str(folder / "child.stdout.raw")
        and wanted["stderr_path"] == str(folder / "child.stderr.raw")
        and type(wanted["started_ns"]) is int and type(wanted["deadline_ns"]) is int
        and wanted["deadline_ns"] - wanted["started_ns"] == 120_000_000_000
        and type(wanted["command"]) is list and len(wanted["command"]) == 8
        and wanted["command"][1:3] == ["-I", "-B"] and wanted["command"][3:] == command_tail,
        "actual original 120/10/3 package owner/request differs")
    for item in (receipt, request, implementation):
        item.recheck()
    return receipt, request, implementation


def call_request(prepared, name, case, image):
    label, packet, capacity, wanted = case
    return {"schema": native().REQUEST_SCHEMA, "family": name, "case": label,
        "source_root": str(prepared["context"].root), "driver_root": str(HERE),
        "manifest_sha256": prepared["manifest_sha256"], "lineage_sha256": native().digest(prepared["lineage"]),
        "driver_source_map_sha256": native().digest(prepared["package_pins"]),
        "image_sha256": native().digest(image), "input_sha256": native().digest(packet),
        "capacity": capacity, "workspace": native().FAMILIES[name][1],
        "expected_status": wanted, "profile": dict(native().PROFILE)}


def reconcile_call(folder, declared, prepared, name, case, image, expected):
    """Read actual physical outputs only after this exact call's owned cleanup."""
    a, n, context = current(), native(), prepared["context"]
    selection, observer = context.selection, context.observer
    n.require(type(declared) is dict and set(declared) == {"case", "owner", "native", "native_report_sha256"}
        and declared["case"] == case[0], "closed original packer case declaration required")
    request = call_request(prepared, name, case, image)
    request_raw = observer.canonical(request)
    captures = list(bind_owner(folder, declared["owner"], context, n.digest(request_raw)))
    owned_request = n.document(captures[1].raw)
    def take(filename, limit):
        item = selection.capture_file(folder / filename, limit)
        captures.append(item)
        return item
    n.require(take("request.json", 65536).raw == request_raw
        and take("package-source-map.json", 65536).raw == prepared["package_pins"]
        and take("packer.classic.bin", a.LIMIT).raw == image
        and take("input.packet", 64 << 20).raw == case[1], "original package call frozen handoff differs")
    record = take("native-result.json", 65536)
    value = n.document(record.raw)
    n.require(value == declared["native"] and declared["native_report_sha256"] == n.digest(record.raw)
        and value["schema"] == n.RECORD_SCHEMA and value["status"] == "NATIVE_MCP_PACKER_CASE_OBSERVED"
        and value["request_sha256"] == n.digest(request_raw)
        and all(value[key] == request[key] for key in ("family", "case", "manifest_sha256", "lineage_sha256",
            "driver_source_map_sha256", "image_sha256", "input_sha256", "capacity", "workspace", "profile"))
        and type(value["core_u32"]) is int and value["core_u32"] == case[3]
        and type(value["native_started_ns"]) is int and type(value["native_finished_ns"]) is int
        and owned_request["started_ns"] <= value["native_started_ns"] <= value["native_finished_ns"] <= owned_request["deadline_ns"]
        and all(value[key] is True for key in ("actual_backings_disjoint", "guarded_backings_unchanged",
            "source_unchanged", "RX_unchanged", "workspace_unchanged", "output_tail_or_refusal_unchanged",
            "full_RAX_zero_extended_u32"))
        and value["compiler_modules_loaded"] == [] and value["assembled_ELF_executed"] is False,
        "actual native packer result, original resources or unchanged bytes differ")
    produced = take("produced.bin", request["capacity"])
    wanted = expected if case[3] != 0xffffffff else b""
    n.require(produced.raw == wanted and len(produced.raw) == value["produced_bytes"]
        and n.digest(produced.raw) == value["produced_sha256"], "native MCP ELF differs from every expected prefix/body byte")
    for role in ("output", "workspace"):
        size = request["capacity"] if role == "output" else request["workspace"]
        item = take(role + ".backing.bin", size + 32)
        reconcile_backing(item, role, size, wanted, value)
    for item in captures:
        item.recheck()
    return produced.raw, tuple(captures)


def reconcile_backing(item, role, size, wanted, value):
    """Check bytes and original inode after the caller has admitted cleanup."""
    n = native()
    n.require(role in ("output", "workspace") and type(size) is int and size > 0,
              "bounded original packer mutable role required")
    dev, ino, mode, uid, gid, nlink, count, _mtime, _ctime = item.identity
    physical = {"dev": dev, "ino": ino, "mode": mode, "uid": uid, "gid": gid, "nlink": nlink, "size": count}
    body = item.raw[16:-16]
    n.require(n.canonical(value[role + "_identity"]) == n.canonical(physical) and len(item.raw) == size + 32
        and item.raw[:16] == b"\xa7" * 16 and item.raw[-16:] == b"\x7a" * 16
        and n.digest(body) == value[role + "_sha256"], "native MCP original backing custody/guards differ")
    if role == "output":
        n.require(len(wanted) <= size and body[:len(wanted)] == wanted
            and body[len(wanted):] == b"\xa5" * (size - len(wanted)), "native MCP refused/remaining output bytes changed")
    else:
        n.require(body == bytes(size), "native MCP packer changed its original zeroed scratch")


def report_header(prepared):
    a, n, context = current(), native(), prepared["context"]
    return {"schema": REPORT_SCHEMA, "status": "HOLD", "source_root": str(context.root), "driver_root": str(HERE),
        "manifest_sha256": prepared["manifest_sha256"], "lineage_sha256": n.digest(prepared["lineage"]),
        "package_source_map_sha256": n.digest(prepared["package_pins"]),
        "roles": 64, "unique_sources": 62, "all_62_complete_sources_admitted": True,
        "all_160_predecessor_calls_admitted": True, "complete_word64_object_origin_admitted": True,
        "compiler_owner_budgets_unchanged": dict(a.BUDGETS), "package_call_profile": dict(n.PROFILE),
        "packers_execute_actual_admitted_HIA": True, "target_services_executed": False,
        "full_cold_qualification_passed": False, "whole_product_native_complete": False,
        "ordinary_selection_changed": False, "products": {}}


def product_report(spec, parts, packet, image, actual, records):
    n, name = native(), spec["name"]
    n.require([row["case"] for row in records] == list(case_names(spec)), "complete original package controls required")
    return {"file": PRODUCT_FILES[name], "bytes": len(actual), "sha256": n.digest(actual),
        "roles": list(spec["roles"]), "composition_magic": spec["magic"].decode(),
        "packer_source": spec["packer_source"], "packer_image_sha256": n.digest(image),
        "input_sha256": n.digest(packet), "original_output_maximum": spec["maximum"],
        "original_workspace_bytes": spec["workspace"],
        "parts": {role: {"bytes": len(parts[role]), "sha256": n.digest(parts[role])} for role in spec["roles"]},
        "cases": records, "complete_native_call_count": len(records),
        "complete_prefix_and_all_bodies_equal": True, "ELF_executed": False}


def admit_package(context, folder, expected_sha, manifest_path, manifest_sha):
    """Re-admit complete provenance and every physical call; execute no image.

    Returned custody retains digest/inode trees for large original evidence,
    not every raw guarded allocation from all 62 consumers and all 35 calls.
    """
    a, n = current(), native()
    a.check_context(context)
    folder = Path(folder)
    n.require(folder.is_absolute() and folder.resolve(strict=True) == folder,
              "original absolute native MCP package folder required")
    tree = a.EvidenceTree(folder, context.selection)
    report_file = context.selection.capture_file(folder / "package.json", 4 << 20)
    n.require(a.check_digest(expected_sha) and n.digest(report_file.raw) == expected_sha,
              "explicit actual MCP package report digest differs")
    report = n.document(report_file.raw)
    prepared = prepare(context, manifest_path, manifest_sha)
    captures = [context, *prepared["captures"], *prepared["trees"], tree, report_file]
    header = report_header(prepared)
    n.require(type(report) is dict and set(report) == {*header, "complete_request_wall_ns", "scope"}
        and report["status"] == STATUS and report["scope"] == SCOPE
        and type(report["complete_request_wall_ns"]) is int and report["complete_request_wall_ns"] > 0
        and type(report["products"]) is dict and set(report["products"]) == set(PRODUCT_FILES)
        and all(n.canonical(report[key]) == n.canonical(value)
                for key, value in header.items() if key not in ("status", "products")),
        "complete actual MCP package report or source lineage differs")
    inventory = {"inputs.json", "lineage.json", "package-source-map.json", "package.json", *PRODUCT_FILES.values()}
    directories = set(PRODUCT_FILES)
    for filename, raw in (("inputs.json", prepared["manifest_raw"]), ("lineage.json", prepared["lineage"]),
                          ("package-source-map.json", prepared["package_pins"])):
        captured = context.selection.capture_file(folder / filename, 4 << 20)
        n.require(captured.raw == raw, "actual package frozen source lineage differs: " + filename)
        captures.append(captured)
    products = {}
    for name in ("bridge", "audit", "service"):
        spec, declared = prepared["families"][name], report["products"][name]
        parts = {role: prepared["images"][path] for role, path in spec["paths"].items()}
        if name == "service":
            parts.update(bridge=products["bridge"], audit=products["audit"])
        packet, expected = composition(spec, parts)
        image = prepared["images"][spec["packer_source"]]
        records = declared.get("cases") if type(declared) is dict else None
        n.require(type(records) is list and len(records) == len(case_names(spec)),
                  "every original native MCP package case required")
        actual = None
        for index, case in enumerate(cases(spec, packet, expected)):
            relative = name + "/case-" + str(index).zfill(3)
            directories.add(relative)
            inventory.update(relative + "/" + filename for filename in CALL_FILES)
            produced, transient = reconcile_call(folder / relative, records[index], prepared, name, case, image, expected)
            for item in transient:
                item.recheck()
            # The package tree was captured before all call observations and
            # remains retained through the final recheck; no later snapshot
            # can replace these earlier physical identities when bytes drop.
            del transient
            if index == 0:
                actual = produced
        n.require(actual == expected and n.canonical(declared) == n.canonical(product_report(spec, parts, packet, image, actual, records)),
                  "actual complete family package declaration differs")
        product = context.selection.capture_file(folder / PRODUCT_FILES[name], spec["maximum"])
        n.require(product.raw == actual, "final MCP ELF differs from its actual native packer output")
        products[name] = product.raw
        captures.append(product)
    n.require(set(tree.files) == inventory
        and {path.relative_to(folder).as_posix() for path in folder.rglob("*") if path.is_dir()} == directories,
        "closed complete MCP package evidence inventory required")
    recheck(prepared)
    for item in captures:
        item.recheck()
    metadata = {"package_report_sha256": expected_sha, "manifest_sha256": manifest_sha,
        "lineage_sha256": report["lineage_sha256"], "complete_native_call_count": 35,
        "products": {name: {"bytes": len(raw), "sha256": n.digest(raw)} for name, raw in products.items()},
        "all_62_complete_sources_admitted": True, "target_services_executed": False,
        "whole_product_native_complete": False, "full_cold_qualification_passed": False}
    return products, metadata, tuple(captures)
