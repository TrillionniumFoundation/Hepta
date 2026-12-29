"""Build current native MCP controller products from the selected Core.

The three products use the current checked-in HIA policies and native B3.
An independent current adapter template checks every ELF byte. This component
does not qualify a full Worker, installation, public request, or recovery.
"""
from __future__ import annotations

import ctypes
import hashlib
import json
import os
from pathlib import Path
import stat
import struct

from tools import hia_current_worker_manifest as manifest
from tools.hia_current_worker_products import (
    Inputs, Outputs, NativeBuild, compiler_api, admit_cold_build,
    digest, physical, require, write_new, json_new, unique_object, reject_nonfinite,
)

SCHEMA = "hepta.hia.current-native-worker-controller-products.v1"
PLAN_SCHEMA = "hepta.hia.current-native-worker-controller-plan.v1"
PROFILE = "current-Core-native-MCP-controller-v1"
BOOT = "examples/hia_bootstrap/"
MAX_IMAGE = 1 << 20
MAX_EMBEDDED = 16 << 20
PRODUCTS = ("bridge", "audit", "service")
PRODUCT_NAMES = {
    "bridge": "hia-mcp-job-bridge",
    "audit": "hia-mcp-request-audit",
    "service": "hia-mcp-service",
}
AUTHORS = {
    "bridge": "tools.generate_hia_mcp_job_bridge",
    "audit": "tools.generate_hia_mcp_request_audit",
    "service": "tools.generate_hia_mcp_service",
}
ADAPTERS = {
    "bridge": "tools/hia_mcp_job_bridge_syscalls.S",
    "audit": "tools/hia_mcp_request_audit_syscalls.S",
    "service": "tools/hia_mcp_service_syscalls.S",
}
PACKERS = {
    "bridge": BOOT + "mcp_job_bridge_packer.hepta",
    "audit": BOOT + "mcp_request_audit_packer.hepta",
    "service": BOOT + "mcp_service_packer.hepta",
}
MAGICS = {"bridge": b"HIAJBP01", "audit": b"HIARAU05", "service": b"HIAMSP03"}
CAPACITIES = {"bridge": 8 << 20, "audit": 16 << 20, "service": 64 << 20}
EXPECTED_ROLES = {
    "bridge": ("bootstrap", "provider", "registry", "process", "transport",
        "result", "fence", "files", "audit", "status", "pages", "replay",
        "compat", "transactions", "json", "sha", "terminal", "canonical"),
    "audit": ("session", "files", "records", "archive", "layout", "retention",
        "root", "scan", "write", "recovery", "leases", "open", "response",
        "metadata", "intent", "history", "archive_query", "batch", "index",
        "index_tree", "json"),
    "service": ("bootstrap", "setup", "stream", "dispatch", "transport",
        "response", "scheduler", "files", "state", "audit_transport",
        "session", "reply", "canonical", "config", "admission", "catalog",
        "input_schema", "controller_json", "output_schema", "sdk_request",
        "json", "sha", "bridge", "audit"),
}
QUALIFICATION_FLAGS = (
    "worker_release_qualified", "worker_installation_qualified",
    "worker_request_qualified", "worker_recovery_qualified",
    "default_sealed_memfd_qualified",
)


def decode(raw):
    return json.loads(raw, object_pairs_hook=unique_object,
                      parse_constant=reject_nonfinite)


def pin(raw):
    require(type(raw) is bytes, "exact bytes required")
    return {"bytes": len(raw), "sha256": digest(raw)}


def checked_pin(ref):
    require(type(ref) is dict and set(ref) == {"path", "bytes", "sha256"}
            and type(ref["path"]) is str and Path(ref["path"]).is_absolute()
            and type(ref["bytes"]) is int and 0 < ref["bytes"] <= 64 << 20
            and manifest.digest(ref["sha256"]), "exact bounded file pin required")
    return ref


class Capture(Inputs):
    """Record the original bound of every input, including wide controller ELFs."""
    def __init__(self):
        super().__init__()
        self.limits = {}

    def read(self, path, *, expected=None, limit=8 << 20):
        raw = super().read(path, expected=expected, limit=limit)
        name = str(Path(path))
        prior = self.limits.setdefault(name, limit)
        require(prior == limit, "input read bound changed")
        return raw

    def pinned(self, ref):
        checked_pin(ref)
        return self.read(ref["path"], expected=ref, limit=max(8 << 20, ref["bytes"]))

    def close(self):
        failures = []
        for name, (raw, before) in tuple(self.held.items()):
            try:
                require(self.read(name, limit=self.limits[name]) == raw
                        and physical(Path(name).lstat()) == before,
                        "input changed before controller publication")
            except BaseException as error:
                failures.append({"path": name, "error": repr(error)})
        if failures:
            raise ValueError({"input_closure": failures})


def validate_template(prefix, holes, roles, embedded):
    require(type(prefix) is bytes and 176 < len(prefix) < 1 << 20
            and prefix.startswith(b"\x7fELF\x02\x01\x01")
            and struct.unpack_from("<HHI", prefix, 16) == (2, 62, 1)
            and struct.unpack_from("<Q", prefix, 24)[0] == 0x4000b0
            and struct.unpack_from("<2Q", prefix, 96) == (0, 0),
            "current mechanical ELF template differs")
    require(type(roles) is tuple and len(set(roles)) == len(roles)
            and type(holes) is dict, "closed current role and call-site map required")
    extra = {"bridge_size", "bridge_pin", "audit_size", "audit_pin"} if embedded else set()
    require(set(holes) == set(roles) | extra, "missing or extra native template hole")
    used = set(range(96, 112))
    for role in roles:
        at = holes[role]
        if embedded and role in ("bridge", "audit"):
            require(type(at) is int and 179 <= at <= len(prefix) - 4
                    and prefix[at - 3:at] == b"\x48\x8d\x35" and prefix[at:at + 4] == bytes(4),
                    "native embedded image site is not an unresolved LEA rsi RIP-relative disp32")
        else:
            require(type(at) is int and 176 < at <= len(prefix) - 4
                    and prefix[at - 1] == 0xe8 and prefix[at:at + 4] == bytes(4),
                    "native call site is not an unresolved CALL rel32")
        area = set(range(at, at + 4))
        require(not used & area, "overlapping native call-site fields")
        used.update(area)
    for name in sorted(extra):
        at = holes[name]
        width = 32 if name.endswith("_pin") else 4
        require(type(at) is int and 176 <= at <= len(prefix) - width
                and prefix[at:at + width] == bytes(width),
                "native embedded image field differs")
        area = set(range(at, at + width))
        require(not used & area, "overlapping embedded image fields")
        used.update(area)


def current_plan(capture, context):
    """Read current declarations; no historical source, image, or receipt fallback."""
    root, rows, _ = manifest.core_inputs(capture, context)
    pins, specs = {}, {}
    for role in PRODUCTS:
        module = manifest._current_import(capture, root, rows, AUTHORS[role], pins)
        roles = getattr(module, "ROLES", None)
        require(roles == EXPECTED_ROLES[role], "current controller ABI role order differs")
        magic = (getattr(module, "PACKER_MAGIC", None) if role == "bridge"
                 else getattr(module, "PACK_MAGIC", None) if role == "audit"
                 else b"HIAMSP03")
        require(magic == MAGICS[role], "current controller composition magic differs")
        adapter = manifest._current(capture, root, rows, ADAPTERS[role], pins)
        if role == "audit":
            require(module.adapter_source().encode("utf-8") == adapter,
                    "current audit adapter differs from its author")
        prefix, holes = module.template()
        validate_template(prefix, holes, roles, role == "service")
        companions = getattr(module, "COMPANIONS", {})
        require(type(companions) is dict and all(type(k) is str and type(v) is str
                for k, v in companions.items()), "current companion table differs")
        part_sources = {}
        for name in roles:
            if role == "service" and name in ("bridge", "audit"):
                continue
            stem = {"bridge": "mcp_job_bridge_", "audit": "mcp_request_audit_",
                    "service": "mcp_service_"}[role]
            source = companions.get(name, BOOT + stem + name + ".hepta")
            manifest.relative_name(source)
            require(source.startswith(BOOT) and source.endswith(".hepta"),
                    "controller role source is outside the current HIA domain")
            manifest._current(capture, root, rows, source, pins)
            part_sources[name] = source
        manifest._current(capture, root, rows, PACKERS[role], pins)
        specs[role] = {
            "name": PRODUCT_NAMES[role], "roles": list(roles),
            "part_sources": part_sources, "packer": PACKERS[role],
            "adapter": ADAPTERS[role], "prefix_hex": prefix.hex(),
            "prefix": pin(prefix), "holes": holes,
            "magic": magic.decode("ascii"), "output_capacity": CAPACITIES[role],
            "embedded_products": ["bridge", "audit"] if role == "service" else [],
        }
    return {
        "schema": PLAN_SCHEMA, "profile": PROFILE,
        "core": context["core"]["head"], "core_tree": context["core"]["tree"],
        "core_root": str(root), "products": specs,
        "source_pins": dict(sorted(pins.items())),
        "compiler_image_limit": MAX_IMAGE,
        **{name: False for name in QUALIFICATION_FLAGS},
    }


def checked_spec(plan, role):
    require(type(plan) is dict and plan.get("schema") == PLAN_SCHEMA
            and plan.get("profile") == PROFILE and role in PRODUCTS
            and set(plan.get("products", {})) == set(PRODUCTS)
            and all(plan.get(name) is False for name in QUALIFICATION_FLAGS),
            "explicit unqualified current controller plan required")
    spec = plan["products"][role]
    require(type(spec) is dict and set(spec) == {
        "name", "roles", "part_sources", "packer", "adapter", "prefix_hex",
        "prefix", "holes", "magic", "output_capacity", "embedded_products"},
        "closed native controller specification required")
    expected = EXPECTED_ROLES[role]
    require(spec["name"] == PRODUCT_NAMES[role] and spec["roles"] == list(expected)
            and spec["magic"] == MAGICS[role].decode("ascii")
            and spec["output_capacity"] == CAPACITIES[role]
            and spec["packer"] == PACKERS[role] and spec["adapter"] == ADAPTERS[role]
            and spec["embedded_products"] == (["bridge", "audit"] if role == "service" else []),
            "controller profile, limits, or retained role order changed")
    parts = tuple(name for name in expected
                  if role != "service" or name not in ("bridge", "audit"))
    require(type(spec["part_sources"]) is dict and set(spec["part_sources"]) == set(parts),
            "complete native role source map required")
    require(type(spec["prefix_hex"]) is str and spec["prefix_hex"].islower()
            and len(spec["prefix_hex"]) % 2 == 0, "canonical native prefix required")
    try:
        prefix = bytes.fromhex(spec["prefix_hex"])
    except ValueError as error:
        raise ValueError("invalid native prefix encoding") from error
    require(prefix.hex() == spec["prefix_hex"] and spec["prefix"] == pin(prefix),
            "native prefix pin differs")
    validate_template(prefix, spec["holes"], expected, role == "service")
    for source in (*spec["part_sources"].values(), spec["packer"], spec["adapter"]):
        manifest.relative_name(source)
        require(source in plan["source_pins"], "controller input pin missing")
    return spec


def frame(plan, role, objects, embedded):
    spec = checked_spec(plan, role)
    require(type(objects) is dict and set(objects) == set(spec["part_sources"]),
            "complete native object role set required")
    require(type(embedded) is dict and set(embedded) == set(spec["embedded_products"]),
            "complete matching controller dependencies required")
    ordered = []
    for name in spec["roles"]:
        raw = embedded[name] if name in embedded else objects[name]
        maximum = MAX_EMBEDDED if name in embedded else MAX_IMAGE
        require(type(raw) is bytes and 0 < len(raw) <= maximum,
                "native role image exceeds its original individual limit")
        ordered.append(raw)
    pins = b""
    if role == "service":
        pins = b"".join(hashlib.sha256(embedded[name]).digest() for name in ("bridge", "audit"))
    raw = struct.pack("<8s" + "Q" * len(ordered), MAGICS[role],
                      *(len(part) for part in ordered)) + pins + b"".join(ordered)
    require(len(raw) <= spec["output_capacity"],
            "controller wire exceeds its declared composition limit")
    return raw, ordered


def expected_product(plan, role, parts):
    spec = checked_spec(plan, role)
    require(type(parts) is list and len(parts) == len(spec["roles"])
            and all(type(raw) is bytes and raw for raw in parts),
            "source-order native parts required")
    prefix = bytearray.fromhex(spec["prefix_hex"])
    extent = len(prefix) + sum(map(len, parts))
    require(extent <= spec["output_capacity"], "complete controller ELF exceeds its original capacity")
    struct.pack_into("<2Q", prefix, 96, extent, extent)
    offset = len(prefix)
    for name, raw in zip(spec["roles"], parts, strict=True):
        maximum = MAX_EMBEDDED if name in spec["embedded_products"] else MAX_IMAGE
        require(len(raw) <= maximum, "native role exceeds its original capacity")
        site = spec["holes"][name]
        distance = offset - site - 4
        require(0 <= distance <= 0x7fffffff, "native CALL target is outside rel32")
        struct.pack_into("<i", prefix, site, distance)
        offset += len(raw)
    if role == "service":
        for name in ("bridge", "audit"):
            raw = parts[spec["roles"].index(name)]
            struct.pack_into("<I", prefix, spec["holes"][name + "_size"], len(raw))
            at = spec["holes"][name + "_pin"]
            prefix[at:at + 32] = hashlib.sha256(raw).digest()
    return bytes(prefix) + b"".join(parts)


def inspect_product(plan, role, parts, product):
    expected = expected_product(plan, role, parts)
    require(type(product) is bytes and product == expected,
            "native controller differs from independent whole-byte construction")
    spec = plan["products"][role]
    offset = len(bytes.fromhex(spec["prefix_hex"]))
    locations = {}
    for name, raw in zip(spec["roles"], parts, strict=True):
        site = spec["holes"][name]
        require(site + 4 + struct.unpack_from("<i", product, site)[0] == offset,
                "native controller call target differs")
        require(product[offset:offset + len(raw)] == raw,
                "native controller role bytes differ")
        locations[name] = {"offset": offset, **pin(raw)}
        offset += len(raw)
    require(offset == len(product), "native controller extent differs")
    return locations


def validate_compile_receipt(receipt, source, compiler_sha256, image):
    require(type(receipt) is dict and receipt.get("status") == "returned"
            and receipt.get("image_sha256") == compiler_sha256
            and receipt.get("input_sha256") == digest(source)
            and type(receipt.get("input_bytes")) is int
            and receipt["input_bytes"] == len(source)
            and type(receipt.get("produced_bytes")) is int
            and receipt["produced_bytes"] == len(image)
            and receipt.get("produced_sha256") == digest(image)
            and receipt.get("source_unchanged") is True
            and receipt.get("forbidden_compiler_modules_loaded") == []
            and type(receipt.get("wall_elapsed_ns")) is int
            and 0 <= receipt["wall_elapsed_ns"] < 20_000_000_000
            and receipt.get("limits") == {
                "address_bytes": 268435456, "core_dumpable": False,
                "cpu_seconds": 10, "output_capacity": MAX_IMAGE,
                "stack_bytes": 8388608, "workspace_bytes": MAX_IMAGE,
            }, "actual original B3 compile receipt differs")
    require(type(receipt["limits"]["core_dumpable"]) is bool
            and all(type(value) is int for name, value in receipt["limits"].items()
                    if name != "core_dumpable"),
            "original compiler limit types differ")
    require(type(image) is bytes and 0 < len(image) <= MAX_IMAGE,
            "original compiler image capacity exceeded")


def native_pack(image, wire, capacity):
    """Call only an admitted HIA packer; the owning process retains the deadline."""
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    require(type(image) is bytes and 0 < len(image) <= MAX_IMAGE
            and type(wire) is bytes and len(wire) <= capacity
            and capacity in set(CAPACITIES.values()), "bounded native packer input required")
    native = NativeHiaJsonImage(image, digest(image))
    source = ctypes.create_string_buffer(wire, max(1, len(wire)))
    output = ctypes.create_string_buffer(capacity)
    workspace = ctypes.create_string_buffer(4096)
    status = native._entry(source, len(wire), output, capacity, workspace, len(workspace))
    require(type(status) is int and 0 <= status < 1 << 32, "native packer did not return u32")
    return status, output.raw[:status] if status <= capacity else b""


def malformed_frames(role, wire):
    count = len(EXPECTED_ROLES[role])
    result = [("empty", b""), ("truncated", wire[:-1]), ("trailing", wire + b"\0"),
              ("wrong-magic", bytes(8) + wire[8:])]
    for index, name in enumerate(EXPECTED_ROLES[role]):
        altered = bytearray(wire)
        struct.pack_into("<Q", altered, 8 + 8 * index, 0)
        result.append(("empty-" + name, bytes(altered)))
    return result


def retained_embedded_product(capture, record):
    """Bind the dependency file to the exact output that its producer closed."""
    product = record.get("product")
    checked_pin(product)
    require(product["bytes"] <= MAX_EMBEDDED, "embedded controller exceeds original limit")
    before, after = record.get("outputs_before"), record.get("outputs_after")
    require(type(before) is dict and type(after) is dict and before == after
            and set(after) == {product["path"]}, "exact retained dependency output required")
    row = after[product["path"]]
    require(type(row) is dict and set(row) == {
                "path", "bytes", "sha256", "mode", "physical"}
            and {key: row[key] for key in ("path", "bytes", "sha256")} == product
            and type(row["mode"]) is int and row["mode"] == 0o500
            and type(row["physical"]) is dict
            and set(row["physical"]) == {
                "st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
                "st_size", "st_mtime_ns", "st_ctime_ns"}
            and all(type(value) is int for value in row["physical"].values())
            and stat.S_ISREG(row["physical"]["st_mode"])
            and stat.S_IMODE(row["physical"]["st_mode"]) == 0o500
            and row["physical"]["st_nlink"] == 1
            and row["physical"]["st_size"] == product["bytes"],
            "retained dependency pin, mode, or physical identity differs")
    raw = capture.pinned(product)
    require(capture.held[product["path"]][1] == row["physical"],
            "dependency no longer has its producer-closed physical identity")
    require(raw.startswith(b"\x7fELF\x02\x01\x01"),
            "embedded controller is not a native ELF")
    return raw


def _embedded(capture, references, plan, compiler_sha256, cold_sha256, native, root, build_report):
    require(type(references) is dict and set(references) == {"bridge", "audit"},
            "service requires both actual current controller build reports")
    result = {}
    for role in PRODUCTS[:2]:
        ref = references[role]
        record = decode(capture.pinned(ref))
        require(type(record) is dict and record.get("schema") == SCHEMA
                and record.get("status") == "PASS_CURRENT_NATIVE_CONTROLLER_PRODUCT"
                and record.get("complete") is True
                and record.get("role") == role and record.get("profile") == PROFILE
                and record.get("core") == plan["core"] and record.get("core_tree") == plan["core_tree"]
                and record.get("compiler_sha256") == compiler_sha256
                and record.get("cold_report_sha256") == cold_sha256
                and record.get("closure_errors") == [] and record.get("outputs_closed") is True
                and record.get("outputs_before") == record.get("outputs_after")
                and all(record.get(name) is False for name in QUALIFICATION_FLAGS),
                "current embedded controller build is not complete")
        require(record.get("plan", {}).get("source_pins") == plan["source_pins"]
                and record.get("plan", {}).get("products") == plan["products"],
                "embedded controller used a different current source plan")
        raw = retained_embedded_product(capture, record)
        spec = checked_spec(plan, role)
        objects, actual_objects = {}, {}
        for index, name in enumerate(spec["roles"]):
            source_name = spec["part_sources"][name]
            source = capture.read(root / source_name, expected=plan["source_pins"][source_name])
            image_path, image, receipt = native.compile(
                "dependency-%s-%02d" % (role, index), source)
            validate_compile_receipt(receipt, source, compiler_sha256, image)
            require(capture.read(image_path, expected=pin(image)) == image,
                    "independently recompiled dependency object changed")
            objects[name] = image
            actual_objects[name] = {"source": source_name, "source_pin": pin(source),
                "object": {"path": str(image_path), **pin(image)}, "receipt": receipt}
        wire, parts = frame(plan, role, objects, {})
        locations = inspect_product(plan, role, parts, raw)
        build_report.setdefault("dependency_recompilations", {})[role] = {
            "construction_evidence": "fresh-original-B3-compilation-and-whole-byte-comparison",
            "objects": actual_objects, "frame": pin(wire), "role_locations": locations,
            "complete_expected_elf": pin(expected_product(plan, role, parts)),
            "matched_producer_output": record["product"],
            "receipt_alone_admits_source_to_bytes": False,
        }
        result[role] = raw
    return result


def build(output, context, compiler, cold_report, role, *, dependencies=None):
    """Build one current role under the caller's original finite owner."""
    require(role in PRODUCTS, "explicit current controller role required")
    checked_pin(compiler); checked_pin(cold_report)
    output = Path(output)
    require(output.is_absolute() and output.parent.resolve(strict=True) == output.parent
            and not output.exists() and not output.is_symlink(),
            "new private native controller output required")
    output.mkdir(mode=0o700)
    require(stat.S_IMODE(output.stat().st_mode) == 0o700, "private output mode differs")
    capture, outputs = Capture(), Outputs()
    result = {"schema": SCHEMA, "profile": PROFILE, "role": role, "status": "STARTED",
        "native_invocations": [], "native_packer_calls": [], "closure_errors": [],
        "historical_binary_consumed": False, "host_assembler_in_product": False,
        "source_admission_scope": manifest.source_admission_scope(),
        **{name: False for name in QUALIFICATION_FLAGS}}
    primary = None
    try:
        import sys
        builder_modules = (__name__, "tools.hia_current_worker_products",
                           "tools.hia_current_worker_manifest")
        result["builder_sources"] = {}
        for module_name in builder_modules:
            path = Path(sys.modules[module_name].__file__).resolve(strict=True)
            raw = capture.read(path)
            result["builder_sources"][str(path)] = pin(raw)
        seed, cold = capture.pinned(compiler), capture.pinned(cold_report)
        require(len(seed) <= MAX_IMAGE, "original B3 capacity exceeded")
        admitted = admit_cold_build(seed, cold)
        root = Path(context["core"]["root"])
        require(root == compiler_api.ROOT.resolve(strict=True),
                "compiler helper is outside the admitted current Core")
        for name, expected_hash in admitted.items():
            manifest.relative_name(name)
            require(digest(capture.read(root / name)) == expected_hash,
                    "complete original cold source differs")
        plan = current_plan(capture, context)
        spec = checked_spec(plan, role)
        result.update(core=plan["core"], core_tree=plan["core_tree"], plan=plan,
            compiler_sha256=digest(seed), cold_report_sha256=digest(cold),
            cold_source_count=len(admitted))
        sources = {name: capture.read(root / name, expected=plan["source_pins"][name])
                   for name in {*spec["part_sources"].values(), spec["packer"]}}
        native = NativeBuild(output, Path(compiler["path"]), seed, sources, result)
        if role == "service":
            embedded = _embedded(capture, dependencies, plan, digest(seed), digest(cold),
                                 native, root, result)
        else:
            require(dependencies in (None, {}), "unrequested controller dependency")
            embedded = {}
        compiled, records = {}, {}
        for index, name in enumerate(dict.fromkeys((*spec["part_sources"].values(), spec["packer"]))):
            image_path, image, receipt = native.compile("controller-%02d" % index, sources[name])
            validate_compile_receipt(receipt, sources[name], digest(seed), image)
            require(capture.read(image_path, expected=pin(image)) == image,
                    "actual compiler object changed")
            compiled[name] = image
            records[name] = {"source": pin(sources[name]), "object": {
                "path": str(image_path), **pin(image)}, "receipt": receipt}
        result["objects"] = records
        objects = {name: compiled[source] for name, source in spec["part_sources"].items()}
        wire, parts = frame(plan, role, objects, embedded)
        packer = compiled[spec["packer"]]
        product_ref = None
        for label, data in [("accepted", wire), *malformed_frames(role, wire)]:
            status, value = native_pack(packer, data, spec["output_capacity"])
            result["native_packer_calls"].append({
                "case": label, "input": pin(data), "return_u32": status, "output": pin(value)})
            if label == "accepted":
                require(status == len(value) and 176 < status <= spec["output_capacity"],
                        "native packer refused complete current role input")
                result["role_locations"] = inspect_product(plan, role, parts, value)
                published = write_new(output / PRODUCT_NAMES[role], value, 0o500, outputs=outputs)
                product_ref = {key: published[key] for key in ("path", "bytes", "sha256")}
                result["product"] = product_ref
            else:
                require(status == 0xffffffff and value == b"",
                        "native packer accepted malformed controller input: " + label)
        require(product_ref is not None, "native controller output was not published")
        require(compiler_api.source_manifest() == admitted, "original cold source set changed")
        result["original_compiler_seconds"] = 20
        result["original_compiler_image_capacity"] = MAX_IMAGE
        result["separate_native_composition_capacity"] = spec["output_capacity"]
        result["native_object_compilations"] = len(result["native_invocations"])
        result["native_rejections"] = len(result["native_packer_calls"]) - 1
    except BaseException as error:
        primary = error
        result["error"] = {"type": type(error).__name__, "message": str(error)}
    finally:
        try:
            capture.close()
        except BaseException as error:
            result["closure_errors"].append({"scope": "inputs", "error": repr(error)})
        result["outputs_before"] = dict(outputs.before)
        result["outputs_closed"] = False
        try:
            result["outputs_after"] = outputs.close()
            result["outputs_closed"] = True
        except BaseException as error:
            result["outputs_after"] = dict(outputs.after)
            result["closure_errors"].append({"scope": "outputs", "error": repr(error)})
        result["status"] = ("PASS_CURRENT_NATIVE_CONTROLLER_PRODUCT"
                            if primary is None and not result["closure_errors"] else "FAIL")
        result["complete"] = result["status"] == "PASS_CURRENT_NATIVE_CONTROLLER_PRODUCT"
        receipt = json_new(output / "BUILD.json", result)
    if not result["complete"]:
        raise ValueError({"native_controller_failed": receipt, "error": result.get("error"),
                          "closure_errors": result["closure_errors"]}) from primary
    return result, receipt
