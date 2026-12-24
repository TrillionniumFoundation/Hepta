"""Finite Direct-only observations of the complete MCP diagnostic's original body.

An additional test-only scalar HIA caller allocates the original required
buffers internally. The original standalone foreign-byte ABI is not widened.
No G3, cold, installed service, or machine refinement claim is made.
"""
from __future__ import annotations

import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve()
SOURCE_BYTES = 1 << 20
OUTPUT_BYTES = 8389120
WORKSPACE_BYTES = 33554432
TAIL = 0x5ad3c0de8f146729
INVALID = 4294967293
MAX_GROUP_CALLS = 128
BUDGETS = {"wall_seconds": 20, "CPU_seconds": 10, "cleanup_seconds": 3,
           "address_bytes": 256 << 20, "stack_bytes": 8 << 20}
ROLES = ("hia_describe", "hia_artifact", "hia_read", "hia_context", "hia_inspect",
         "hia_candidate", "hia_verify", "hia_emit", "hia_evaluate", "hia_adopt",
         "hia_rollback", "hia_slot_status")
REFERENCE = {"repository": "TrillionniumFoundation/hepta-runtime",
             "commit": "fb39bb5e90c0b2254cd3ef316c6485ab05ceae89",
             "path": "src/mcp/hia_contract.rs",
             "sha256": "ae9a00396524875cf94409f373785925906060f0186b7faf492b9b30d00b8aa6",
             "scope": "fixed expected errors reviewed against original Rust check_with_catalog; Rust not executed"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def wire(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def save(path, raw):
    with path.open("xb") as stream:
        stream.write(raw)


def error(message):
    # Original service emits compact JSON in this field order. This fixed
    # independent byte oracle does not call a HIA author or native checker.
    return json.dumps({"code": -32602,
        "message": "HIA input does not match its advertised contract: " + message},
        ensure_ascii=False, separators=(",", ":")).encode()


def cases(catalog):
    tools = json.loads(catalog)["tools"]
    require(tuple(tool["name"] for tool in tools) == ROLES,
            "original complete twelve-tool role order changed")
    first = ("section",) + ("catalog_sha256",) * 11
    require(tuple(t["inputSchema"]["required"][0] for t in tools) == first,
            "original first-required priority changed")
    pin = digest(catalog)
    rows = []
    def add(name, role, raw, message=None, *, mode=0, status=None, catalog_pin=pin):
        payload = b"" if message is None else error(message)
        rows.append({"name": name, "role": role, "mode": mode, "input_hex": raw.hex(),
            "catalog_pin": catalog_pin, "expected_status": len(payload) if status is None else status,
            "expected_hex": payload.hex()})
    for role, (tool, key) in enumerate(zip(ROLES, first, strict=True), 1):
        add("missing-" + tool, role, b"{}", f"arguments.{key}: required field is absent")
    add("describe-valid", 1, wire({"section": "manifest"}))
    add("type-before-members", 1, b"[]", "arguments: unexpected JSON type")
    add("required-before-unknown", 1, b'{"junk":0}', "arguments.section: required field is absent")
    add("unsupported-enum", 1, b'{"section":"missing"}', "arguments.section: unsupported value")
    add("raw-key-order", 1, b'{"section":"invalid","language_schema":""}',
        "arguments.language_schema: string length is outside its bound", mode=1)
    add("raw-quoted-path", 1, b'{"section":"manifest","a\\\"b":0}',
        'arguments.a"b: value is forbidden', mode=1)
    add("raw-last-valid", 1, b'{"section":"bad","section":"manifest"}', mode=1)
    add("raw-last-invalid", 1, b'{"section":"manifest","section":"bad"}',
        "arguments.section: unsupported value", mode=1)
    add("page-minimum", 1, wire({"section": "manifest", "max_bytes": 511}),
        "arguments.max_bytes: number is outside its bound")
    add("page-maximum", 1, wire({"section": "manifest", "max_bytes": 65537}),
        "arguments.max_bytes: number is outside its bound")
    add("raw-integral-float", 1, b'{"section":"manifest","max_bytes":512.0}', mode=1)
    add("raw-fractional-float", 1, b'{"section":"manifest","max_bytes":512.5}',
        "arguments.max_bytes: unexpected JSON type", mode=1)
    add("observation-pattern", 1, wire({"section": "manifest", "observation_key": "bad key"}),
        "arguments.observation_key: string does not match its declared pattern")
    slot = {"catalog_sha256": pin, "request_key": "key", "target_slot": "slot"}
    add("slot-status-valid", 12, wire(slot))
    add("slot-status-unknown", 12, wire({**slot, "zzz": 1}),
        "arguments.zzz: value is forbidden")
    add("read-nested-required-before-pattern", 3, wire({"catalog_sha256": pin,
        "artifact": {"sha256": "bad", "uri": "bad"}}), "arguments.artifact.id: required field is absent")
    add("read-nested-pattern-priority", 3, wire({"catalog_sha256": pin,
        "artifact": {"id": "bad key", "sha256": "bad", "uri": "bad"}}),
        "arguments.artifact.id: string does not match its declared pattern")
    rollback = {**slot, "context": {"id": "ctx", "sha256": "a" * 64},
                "expected_current": {"generation": "0", "epoch": "0"},
                "retained_generation": "0", "reason": "finite fixture"}
    add("rollback-u64-overflow", 11, wire({**rollback, "retained_generation": "18446744073709551616"}),
        "arguments.retained_generation: unsigned decimal exceeds u64")
    add("rollback-leading-zero", 11, wire({**rollback, "retained_generation": "01"}),
        "arguments.retained_generation: string does not match its declared pattern")
    add("invalid-role", 0, b"{}", status=INVALID)
    add("invalid-mode", 1, b"{}", mode=2, status=INVALID)
    add("foreign-catalog-pin", 1, b"{}", catalog_pin="0" * 64, status=INVALID)
    for index, row in enumerate(rows):
        row["export"] = "diagnostic_test_" + str(index).zfill(3)
    require(len({r["name"] for r in rows}) == len(rows), "duplicate finite case")
    return rows


def caller(row):
    """One test-only scalar export that calls the unchanged original f0."""
    ops = []
    def p(name, typ):
        return {"name": name, "type": typ}
    def add(op, args, out=(), **attrs):
        ops.append({"op": op, "args": list(args), "out": [p(*x) for x in out], "attrs": attrs})
    def const(name, typ, value):
        add("const", [], [(name, typ)], value=value)
        return name
    source = bytes.fromhex(row["input_hex"])
    work = (row["role"] | (row["mode"] << 32)).to_bytes(8, "little") + row["catalog_pin"].encode("ascii")
    for role, size in (("input", len(source)), ("output", OUTPUT_BYTES), ("work", WORKSPACE_BYTES)):
        extent = const(role + "_size", "usize", size)
        add("buffer.new", [extent], [(role + "_owner", "buffer")])
        add("borrow.mut", [role + "_owner"], [(role + "_view", "mutbuf")])
    for role, payload in (("input", source), ("work", work)):
        for at in range(0, len(payload), 8):
            chunk = payload[at:at + 8]
            for offset, value in ([(at, chunk)] if len(chunk) == 8 else [(at + n, bytes([v])) for n, v in enumerate(chunk)]):
                slot = const(role + "_at" + str(offset), "usize", offset)
                word = const(role + "_value" + str(offset), "u64" if len(value) == 8 else "u8",
                             int.from_bytes(value, "little"))
                add("buffer.store.u64.le" if len(value) == 8 else "buffer.store",
                    [role + "_view", slot, word])
    tail_at = const("tail_at", "usize", OUTPUT_BYTES - 8)
    tail_value = const("tail_value", "u64", TAIL)
    add("buffer.store.u64.le", ["output_view", tail_at, tail_value])
    add("loan.end", ["input_view"])
    add("borrow.read", ["input_owner"], [("source", "readbuf")])
    add("call", ["source", "output_view", "work_view"], [("status", "u32")], function="f0")
    zero, one, eight = const("zero", "u64", 0), const("one", "u64", 1), const("eight", "u64", 8)
    add("compare.eq", ["which", zero], [("is_status", "bool")])
    add("int.sub.wrap", ["which", one], [("index", "u64")])
    add("int.mul.wrap", ["index", eight], [("offset_raw", "u64")])
    add("select", ["is_status", zero, "offset_raw"], [("offset", "u64")])
    add("int.cast", ["offset"], [("at", "usize")], mode="checked")
    add("buffer.load.u64.le", ["output_view", "at"], [("word", "u64")])
    add("int.cast", ["status"], [("status64", "u64")], mode="checked")
    add("select", ["is_status", "status64", "word"], [("result", "u64")])
    for view in ("source", "output_view", "work_view"):
        add("loan.end", [view])
    for owner in ("input_owner", "output_owner", "work_owner"):
        add("owner.drop", [owner])
    args = [p("which", "u64")]
    return {"name": row["export"], "params": args, "returns": ["u64"],
            "effects": ["alloc", "read", "write", "trap"], "entry": "entry",
            "blocks": [{"id": "entry", "params": args, "ops": ops,
                        "term": {"op": "ret", "values": ["result"]}}]}


def groups(rows):
    current, count = [], 0
    for row in rows:
        planned = 2 + (len(bytes.fromhex(row["expected_hex"])) + 7) // 8
        require(planned <= MAX_GROUP_CALLS, "one fixed case exceeds the original group budget")
        if current and count + planned > MAX_GROUP_CALLS:
            yield current
            current, count = [], 0
        current.append(row)
        count += planned
    if current:
        yield current


def child(request_path, request_sha):
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    sys.path.insert(0, str(ROOT))
    import _ctypes
    from hepta.hia_program_selfhost import _sealed_executable, _read
    from hepta.native_mapping_identity import verify_loaded_symbols
    raw = _read(request_path, 1 << 20).raw
    require(digest(raw) == request_sha, "private request changed")
    request = json.loads(raw)
    folder, output = request_path.parent, request_path.parent.parent
    require(request_path == request_path.resolve(strict=True) and request_path.name == "request.json"
            and folder.name == "group-" + str(request["group"]).zfill(3)
            and set(request) == {"schema", "driver_sha256", "image", "image_sha256",
                                 "catalog_sha256", "group", "budgets", "cases"}
            and request["schema"] == "hepta.audit.direct-owned-diagnostic-group.v1"
            and request["driver_sha256"] == digest(HERE.read_bytes())
            and request["image"] == str(output / "program.so")
            and request["budgets"] == BUDGETS, "closed original group request differs")
    # No caller-selected case matrix or executable path is an input to this
    # private development child. Reconcile the exact original fixed group.
    catalog_bytes = _read(output / "catalog.json", SOURCE_BYTES).raw
    require(digest(catalog_bytes) == request["catalog_sha256"], "fixed catalog changed")
    group_list = list(groups(cases(catalog_bytes)))
    require(type(request["group"]) is int and 0 <= request["group"] < len(group_list)
            and request["cases"] == group_list[request["group"]], "fixed group changed")
    rows = request["cases"]
    require(0 < sum(2 + (len(bytes.fromhex(r["expected_hex"])) + 7) // 8 for r in rows)
            <= MAX_GROUP_CALLS, "original group call budget exceeded")
    image = _read(Path(request["image"]), 16 << 20).raw
    require(digest(image) == request["image_sha256"], "Direct image differs")
    fd, seals = _sealed_executable(image)
    library = None
    functions = {}
    observed = []
    try:
        library = ctypes.CDLL("/proc/self/fd/" + str(fd), mode=os.RTLD_LOCAL | os.RTLD_NOW)
        for row in rows:
            entry = getattr(library, row["export"])
            entry.argtypes, entry.restype = [ctypes.c_uint64], ctypes.c_uint64
            functions[row["export"]] = entry
        verify_loaded_symbols(fd, functions)
        for row in rows:
            entry = functions[row["export"]]
            status = entry(0)
            actual = b""
            outputs = []
            if status == row["expected_status"]:
                size = len(bytes.fromhex(row["expected_hex"]))
                outputs = [entry(i) for i in range(1, (size + 7) // 8 + 1)]
                actual = b"".join(v.to_bytes(8, "little") for v in outputs)[:size]
            tail = entry(OUTPUT_BYTES // 8)
            observed.append({"name": row["name"], "status": status, "actual_hex": actual.hex(),
                "returned_chunks": outputs, "tail_word": tail, "entry_calls": len(outputs) + 2})
        verify_loaded_symbols(fd, functions)
        require(os.pread(fd, len(image) + 1, 0) == image, "sealed Direct image bytes changed")
        save(request_path.parent / "observed.json", wire({"request_sha256": request_sha,
            "image_sha256": digest(image), "seals": seals, "loaded_symbols_verified_before_after": True,
            "cases": observed, "native_calls": sum(r["entry_calls"] for r in observed)}))
    finally:
        functions.clear()
        if library is not None:
            _ctypes.dlclose(library._handle)
        os.close(fd)


def run(source_path, source_sha, catalog_path, catalog_sha, output):
    sys.path.insert(0, str(ROOT))
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    from hepta.hia_program import verify_program
    from hepta.hia_program_native import (emit_program_machine, compile_program_machine,
                                          HIAProgramNativeRejected)
    from hepta.hia_program_selfhost import _read
    from hepta.hia_native_byte_abi import MAX_EXTENT
    from tools import generate_hia_mcp_input_diagnostic as author
    from tools.hia_selfhost_process_owner import run_owned

    driver_sha = digest(HERE.read_bytes())
    source = _read(source_path.resolve(strict=True), SOURCE_BYTES)
    catalog = _read(catalog_path.resolve(strict=True), SOURCE_BYTES)
    require(digest(source.raw) == source_sha and digest(catalog.raw) == catalog_sha,
            "explicit complete source/catalog digest differs")
    require(render_assembly(author.document(author.source_program(catalog.raw),
            "mcp_input_diagnostic")).encode() == source.raw, "actual complete diagnostic author replay differs")
    output = output.resolve()
    require(output != ROOT and ROOT not in output.parents, "output must be fresh and outside source")
    output.mkdir(mode=0o700)
    report = {"schema": "hepta.audit.direct-owned-diagnostic.v1", "status": "HOLD",
              "source_sha256": source_sha, "catalog_sha256": catalog_sha, "driver_sha256": driver_sha,
              "reference": REFERENCE, "budgets_per_native_child": BUDGETS,
              "original_foreign_abi_extent": MAX_EXTENT, "original_output_bytes": OUTPUT_BYTES,
              "original_workspace_bytes": WORKSPACE_BYTES,
              "scope": "Direct test-only internally owned HIA caller; each observed chunk is a fresh invocation",
              "g3_native_owner_qualified": False, "standalone_target_qualified": False,
              "matching_source_cold_qualified": False, "installed_service_qualified": False,
              "production_activated": False, "whole_language_refinement_proved": False, "groups": []}
    try:
        original = assemble_program(source.raw)
        require(MAX_EXTENT == 1 << 20, "do not widen the original foreign ABI")
        try:
            emit_program_machine(original, foreign_buffer_exports=(("f0", WORKSPACE_BYTES),))
        except HIAProgramNativeRejected as exc:
            require(str(exc).startswith("E_HIA_BYTE_ABI:"), "unexpected original Direct refusal")
            report["standalone_foreign_refusal"] = str(exc)
        else:
            raise ValueError("original stand-alone borrowed extent unexpectedly admitted")
        rows = cases(catalog.raw)
        document = original.as_dict()
        before = {fn["name"]: wire(fn) for fn in document["functions"]}
        require(len(before) == len(document["functions"]), "original function names differ")
        document["functions"] += [caller(row) for row in rows]
        document["exports"] = [row["export"] for row in rows]
        checked = verify_program(document)
        after = {fn["name"]: wire(fn) for fn in checked.as_dict()["functions"] if fn["name"] in before}
        require(before == after and len(checked.as_dict()["functions"]) == len(before) + len(rows),
                "test-only callers changed original complete function bodies")
        report.update(original_core_sha256=original.sha256, original_functions=len(before),
                      original_body_sha256={name: digest(body) for name, body in before.items()},
                      test_program_core_sha256=checked.sha256, test_callers=len(rows),
                      original_bodies_unchanged=True)
        save(output / "original.hepta", source.raw)
        save(output / "catalog.json", catalog.raw)
        save(output / "test-program.core.json", checked.canonical_bytes)
        save(output / "fixed-cases.json", wire(rows))
        image = emit_program_machine(checked)
        save(output / "program.o", image.object_bytes)
        product = output / "program.so"
        receipt = compile_program_machine(image, program=checked, output=product, linker="ld")
        image_raw = _read(product, 16 << 20).raw
        report.update(build=receipt, object_sha256=digest(image.object_bytes), image_sha256=digest(image_raw))
        save(output / "build.json", wire(receipt))
        for number, group in enumerate(groups(rows)):
            folder = output / ("group-" + str(number).zfill(3))
            folder.mkdir(mode=0o700)
            request = {"schema": "hepta.audit.direct-owned-diagnostic-group.v1",
                "driver_sha256": driver_sha, "image": str(product), "group": number,
                "catalog_sha256": catalog_sha,
                "image_sha256": digest(image_raw), "budgets": BUDGETS, "cases": group}
            request_raw = wire(request)
            path = folder / "request.json"
            save(path, request_raw)
            owner = run_owned([sys.executable, "-I", "-B", str(HERE), "--child", str(path),
                "--request-sha256", digest(request_raw)], cwd=folder,
                env={"PATH": os.defpath}, stdout_path=folder / "stdout.raw", stderr_path=folder / "stderr.raw",
                receipt_path=folder / "owner.json", qualification_seconds=20, cleanup_seconds=3)
            report["groups"].append({"directory": folder.name, "owner": owner})
            require(owner["returncode"] == 0 and owner["timed_out"] is False
                and owner["exit_observed_before_deadline"] is True and owner["cleanup"]["complete"] is True
                and owner["cleanup"]["observed_echild"] is True and owner["cleanup"]["leader_reaped"] is True
                and owner["cleanup"]["remaining_direct_children"] == [] and owner["cleanup"]["errors"] == [],
                "bounded native Direct owner did not complete")
            observed_raw = _read(folder / "observed.json", 1 << 20).raw
            observed = json.loads(observed_raw)
            require(observed["request_sha256"] == digest(request_raw)
                and observed["image_sha256"] == digest(image_raw) and observed["seals"] & 15 == 15
                and observed["loaded_symbols_verified_before_after"] is True
                and len(group) == len(observed["cases"]), "actual Direct group custody differs")
            for expected, actual in zip(group, observed["cases"], strict=True):
                require(actual["name"] == expected["name"] and actual["status"] == expected["expected_status"]
                        and actual["actual_hex"] == expected["expected_hex"] and actual["tail_word"] == TAIL
                        and actual["entry_calls"] == 2 + (len(bytes.fromhex(expected["expected_hex"])) + 7) // 8
                        and actual["actual_hex"] == b"".join(v.to_bytes(8, "little") for v in actual["returned_chunks"])[:len(bytes.fromhex(expected["expected_hex"]))].hex(),
                        "actual diagnostic result/priority/payload/tail differs: " + expected["name"])
            require(observed["native_calls"] == sum(r["entry_calls"] for r in observed["cases"]),
                    "actual native call count differs")
            report["groups"][-1].update(observed_sha256=digest(observed_raw), cases=len(group),
                                         native_calls=observed["native_calls"])
        require(_read(source.path, SOURCE_BYTES) == source and _read(catalog.path, SOURCE_BYTES) == catalog
                and digest(HERE.read_bytes()) == driver_sha
                and _read(product, 16 << 20).raw == image_raw, "original source, driver or exact Direct image changed")
        require(sum(g["cases"] for g in report["groups"]) == len(rows), "incomplete fixed finite inventory")
        report.update(status="DIRECT_OWNED_COMPLETE_DIAGNOSTIC_FINITE_PASS",
                      case_count=len(rows), native_calls=sum(g["native_calls"] for g in report["groups"]))
    finally:
        save(output / "report.json", wire(report))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--source-sha256")
    parser.add_argument("--catalog", type=Path)
    parser.add_argument("--catalog-sha256")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--child", type=Path)
    parser.add_argument("--request-sha256")
    args = parser.parse_args()
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode, "use isolated Python without bytecode writes")
    if args.child is not None:
        require(not any((args.source, args.source_sha256, args.catalog, args.catalog_sha256, args.output))
                and args.request_sha256, "private child args differ")
        child(args.child, args.request_sha256)
    else:
        require(all((args.source, args.source_sha256, args.catalog, args.catalog_sha256, args.output))
                and args.request_sha256 is None, "explicit source, catalog, digests and output required")
        result = run(args.source, args.source_sha256, args.catalog, args.catalog_sha256, args.output)
        print(json.dumps({k: result[k] for k in ("status", "source_sha256", "catalog_sha256", "case_count",
                                                "native_calls", "g3_native_owner_qualified")}, sort_keys=True))


if __name__ == "__main__":
    main()
