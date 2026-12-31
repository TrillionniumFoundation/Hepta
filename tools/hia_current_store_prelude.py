"""Admit the original explicit v95-source Store and stage its five products.

The original builder performs G0/G1/G2/G3, bounded word filters, four module
packs and the root pack. This adapter never substitutes a historical binary,
changes the original plan, or claims that reading a report executes a Store.
"""
from __future__ import annotations
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import stat
import struct
from tools import hia_current_worker_producer_prelude as c

ROOT = Path(__file__).resolve().parents[1]
READER = "tools/hia_current_store_prelude.py"
PROFILE = "historical-v95-source"
SCHEMA = "hepta.hia.current-store-producer-admission.v2"
STAGE = "examples/hia_bootstrap/release_stage_current_agent_store.hiastd"
PRODUCTS = ("hia-agent-store", "module-0.bin", "module-1.bin", "module-2.bin", "module-3.bin")
PRIVATE = {"hia-agent-store": "current-store-v95-root.elf",
           **{f"module-{i}.bin": f"current-store-v95-module-{i}.bin" for i in range(4)}}
SCOPE = {"historical_compiler_binary_consumed": False,
         "default_agent_store_replaced": False, "worker_installation_qualified": False,
         "worker_request_qualified": False, "worker_recovery_qualified": False,
         "native_executions_during_admission": 0, "original_receipts_rewritten": False,
         "requires_original_process_owner": True}


def modules():
    from tools import build_hia_agent_store as builder
    from tools import hia_store_v95_compiler as compatibility
    from tools import hia_native_store_contract as contract
    return builder, compatibility, contract


def _part(wanted, raw, images):
    c.require(type(raw) is bytes and type(wanted) is dict
              and type(wanted.get("image_bytes")) is int
              and 0 < wanted["image_bytes"] <= c.CAPACITY
              and len(raw) == wanted["image_bytes"] and c.digest(raw) == wanted["image_sha256"],
              "filtered Store unit differs from the unchanged complete plan")
    return raw


def module_parts(packet, group, units, images):
    """Decode the original complete module frame, including all unused slots."""
    c.require(type(packet) is bytes and 96 < len(packet) <= c.CAPACITY
              and type(group) is dict and type(group.get("role")) is int
              and type(group.get("units")) is list and 1 <= len(group["units"]) <= 8
              and len(set(group["units"])) == len(group["units"]),
              "complete original Store module frame required")
    magic, version, count, reserved, *sizes = struct.unpack_from("<8s11Q", packet)
    c.require((magic, version, count, reserved) == (b"HIAUBPK1", 1, len(group["units"]), 0)
              and all(type(size) is int and size > 0 for size in sizes[:count])
              and sizes[count:] == [0] * (8 - count) and 96 + sum(sizes) == len(packet),
              "original Store module header or exact input extent differs")
    cursor = 96
    for name, size in zip(group["units"], sizes[:count], strict=True):
        c.require(name in units and "id" in units[name], "module names an unfiltered Store unit")
        raw = _part(units[name], packet[cursor:cursor + size], images)
        previous = images.setdefault(name, raw)
        c.require(previous == raw, "two Store frames disagree about the same unit")
        cursor += size
    return tuple(images[name] for name in group["units"])


def root_parts(packet, manifest, units, images):
    c.require(type(packet) is bytes and 40 < len(packet) <= c.CAPACITY,
              "complete original root frame required")
    magic, *sizes = struct.unpack_from("<8s4Q", packet)
    c.require(magic == b"HIA4PK01" and all(size > 0 for size in sizes)
              and 40 + sum(sizes) == len(packet), "original Store root frame extent differs")
    parts, cursor = {}, 40
    for name, size in zip(("loader", "owner", "manifest", "json"), sizes, strict=True):
        raw = packet[cursor:cursor + size]
        if name == "manifest":
            c.require(raw == manifest, "root changed the complete four-module manifest")
        else:
            label = "JSON_hub" if name == "json" else name
            _part(units[label], raw, images)
            previous = images.setdefault(label, raw)
            c.require(previous == raw, "root and module filtered images disagree")
        parts[name] = raw
        cursor += size
    return parts


@dataclass(frozen=True)
class StoreProducts:
    folder: Path
    context: dict
    compiler: dict
    cold_report: dict
    capture: object
    sources: dict
    records: dict
    metadata: dict
    report: dict
    compatibility: object

    def recheck(self):
        self.compatibility.recheck()
        self.capture.close()
        c.require(c.same(c.modules()[0].compiler_api.source_manifest(), self.sources),
                  "complete current Store source closure changed")

    def prelude(self):
        from tools.hia_release_prelude_recipe import PreludeRecipe
        self.recheck()
        c.require(type(self.records) is dict and set(self.records) == set(PRODUCTS),
                  "root and all four modules are required")
        recipe = PreludeRecipe()
        values = {}
        for name in PRODUCTS:
            ref = self.records[name]
            c.modules()[1].checked_pin(ref)
            value = recipe.import_product(PRIVATE[name])
            recipe.node(8, (recipe.length(value), recipe.q(ref["bytes"])))
            recipe.node(9, (value,), bytes.fromhex(ref["sha256"]))
            values[name] = value
        # Module inputs retain their private plain names for the package author.
        # This stage creates only the actual root's public logical name.
        recipe.publish("hia-agent-store", values["hia-agent-store"], self.records["hia-agent-store"]["sha256"])
        self.recheck()
        return recipe


def build(folder, context, compiler, cold_report):
    """Run the unchanged original producer with its explicit source profile."""
    builder, _, _ = modules()
    folder = c.canonical_path(folder, fresh=True)
    c.require(not folder.is_relative_to(ROOT), "Store output overlaps actual Core")
    capture, _, _, sources, _, _ = c.current_context(context, compiler, cold_report)
    try:
        c.require(sources.get(READER) == c.digest(capture.read(ROOT / READER)),
                  "Store adapter requires its actual same-source cold")
        result = builder.build(folder, Path(compiler["path"]), Path(cold_report["path"]),
                               compiler_profile=PROFILE)
        c.require(result == folder / "hia-agent-store", "original Store producer output differs")
    finally:
        capture.close()
        c.require(c.same(builder.current_sources(), sources), "Store source changed during original build")
    return admit(folder, context, compiler, cold_report)


def admit(folder, context, compiler, cold_report):
    """Reread all original generations, complete buffers and five output files."""
    builder, compatibility, contract = modules()
    folder = c.canonical_path(folder)
    c.require(not folder.is_relative_to(ROOT), "Store producer output overlaps Core")
    capture, _, _, sources, seed, cold = c.current_context(context, compiler, cold_report)
    lineage = None
    try:
        c.require(sources.get(READER) == c.digest(capture.read(ROOT / READER)),
                  "Store adapter is outside the current cold source domain")
        contract.validate_original_sources(ROOT)
        contract.require_registered_sources(sources, ROOT)
        plan = contract.original_plan(ROOT)
        plan_raw = capture.read(ROOT / builder.PLAN)
        c.require(c.digest(plan_raw) == contract.PLAN_SHA256
                  and plan["expected_root_sha256"] == contract.EXPECTED_ROOT_SHA256,
                  "the current original v95 plan must remain unchanged")
        lineage = compatibility.admit(folder / "compiler-profile",
                                      Path(compiler["path"]), Path(cold_report["path"]))
        lineage.recheck()
        c.require(c.same(lineage.sources, sources), "Store compiler and caller source domains differ")
        for item in lineage.captures:
            c.require(c.read_bounded(capture, item.path, 64 << 20) == item.raw,
                      "Store compatibility capture changed during independent admission")
        actual_compiler = lineage.image.path
        actual_bytes = lineage.image.raw
        c.require(actual_compiler == folder / "compiler-profile" / "G3.image.bin"
                  and c.digest(actual_bytes) == compatibility.SUCCESSOR_SHA256
                  and len(actual_bytes) == compatibility.SUCCESSOR_BYTES,
                  "original fourth generation is required for Store units")
        unit_files = {label: builder.PROGRAMS + row["source"] for label, row in plan["units"].items()}
        filters = {"word-filter": builder.PROGRAMS + "word_filter.hepta",
                   "bundle-packer": builder.PROGRAMS + "bundle_packer.hepta"}
        source_names = (*unit_files.values(), *filters.values(), builder.ADAPTER, builder.DRIVER,
                        builder.ADAPTER_READER, builder.ADAPTER_BINDING_READER, builder.BUILD_SUPPORT)
        originals = {name: capture.read(ROOT / name) for name in source_names}
        c.require(all(sources.get(name) == c.digest(raw) for name, raw in originals.items()),
                  "original Store builder input differs from complete cold source")
        runner = sources["tools/hia_selfhost_child.py"]
        compiled, receipts, stages = {}, {}, {}
        for label, name in {**filters, **unit_files}.items():
            path, raw, receipt, files = c.native_stage(capture, folder, label,
                actual_compiler, actual_bytes, originals[name], runner)
            fixed = plan["units"].get(label, {})
            c.require("raw_sha256" not in fixed or c.digest(raw) == fixed["raw_sha256"],
                      "original Store raw unit identity changed")
            compiled[label], receipts[label], stages[label] = (path, raw), receipt, files
        c.require(c.digest(compiled["bundle-packer"][1]) == plan["bundle_packer_sha256"],
                  "original module packer identity changed")
        images, module_records, records = {}, [], {}
        for group in plan["modules"]:
            role = group["role"]
            c.require(type(role) is int and role == len(module_records), "original module role order differs")
            packet = c.read_bounded(capture, folder / f"module-{role}.input.bin", c.CAPACITY)
            module_parts(packet, group, plan["units"], images)
            path, bundle, receipt, files = c.native_stage(capture, folder, f"module-{role}",
                compiled["bundle-packer"][0], compiled["bundle-packer"][1], packet, runner,
                extension=".bundle.bin")
            stages[f"module-{role}"] = files
            c.require(c.digest(bundle) == group["sha256"], "complete original module digest differs")
            name = f"module-{role}.bin"
            target = folder / "module-root" / name
            ref = c.pin(target, bundle)
            c.require(capture.pinned(ref) == bundle
                      and stat.S_IMODE(capture.held[str(target)][1]["st_mode"]) == 0o400,
                      "published original module bytes or mode differs")
            records[name] = ref
            module_records.append(name.encode().ljust(64, b"\0") + struct.pack("<Q", len(bundle))
                + bytes.fromhex(c.digest(bundle)) + struct.pack("<3Q", group["workspace"], group["output"], role))
        c.require(len(module_records) == 4, "all four original Store modules are required")
        manifest = struct.pack("<8s3Q", b"HIAMSI01", 1, 4, 0) + b"".join(module_records)
        c.require(c.digest(manifest) == plan["expected_manifest_sha256"],
                  "complete original four-module root manifest differs")
        packet = c.read_bounded(capture, folder / "hia-agent-store.input.bin", c.CAPACITY)
        parts = root_parts(packet, manifest, plan["units"], images)
        filtered = {name: row for name, row in plan["units"].items() if "id" in row}
        c.require(len(filtered) == 25 and set(images) == set(filtered),
                  "all 25 original filtered Store units must occur in complete pack inputs")
        for name, spec in filtered.items():
            raw = compiled[name][1]
            c.require(c.digest(bytes.fromhex(spec["input_prefix_hex"]) + raw) == spec["frame_sha256"],
                      "original word-filter complete input differs")
        elf_path, binary, pack_receipt, files = c.native_stage(capture, folder, "hia-agent-store",
            compiled["packer"][0], compiled["packer"][1], packet, runner, extension=".elf")
        stages["hia-agent-store"] = files
        c.require(c.digest(binary) == plan["expected_root_sha256"], "original Store ELF identity differs")
        binding = builder.read_adapter_binding(originals[unit_files["packer"]], originals[builder.ADAPTER],
                                                calls=len(builder.ROOT_INSTRUCTIONS))
        builder.verify_placement(binary, binding, parts,
            instructions=tuple(builder.ROOT_INSTRUCTIONS[name] for name in parts))
        inspection = builder.inspect_executable(binary)
        executable = folder / "hia-agent-store"
        records["hia-agent-store"] = c.pin(executable, binary)
        c.require(capture.pinned(records["hia-agent-store"]) == binary
                  and stat.S_IMODE(capture.held[str(executable)][1]["st_mode"]) == 0o500,
                  "published Store root changed or lost its original mode")
        raw_report = capture.read(folder / "build.json")
        original_report = c.document(raw_report)
        calls = original_report.get("word_filter_calls")
        c.require(type(calls) is dict and set(calls) == set(filtered)
                  and all(type(value) is int and 1 <= value <= 4096 for value in calls.values()),
                  "complete original bounded word-filter call records required")
        expected = {"schema": "hepta.hia.agent-store-build.v2", "status": "NATIVE_AGENT_STORE_ROOT_BUILT",
            "source_sha256": {builder.PLAN: c.digest(plan_raw), **{n: c.digest(v) for n, v in originals.items()}},
            "compiler_sha256": c.digest(actual_bytes), "cold_report_sha256": c.digest(cold),
            "module_root": "module-root", "module_manifest_sha256": c.digest(manifest),
            "module_sha256": {f"module-{g['role']}.bin": g["sha256"] for g in plan["modules"]},
            "executable_path": "hia-agent-store", "executable_sha256": c.digest(binary),
            "executable": inspection, "adapter_text_sha256": binding[0].hex(),
            "adapter_assembled_during_build": False, "compile_receipts": receipts,
            "word_filter_calls": calls, "pack_receipt": pack_receipt, "default_agent_store_replaced": False,
            "compiler_profile": PROFILE, "current_cold_compiler_sha256": c.digest(seed),
            "compiler_profile_build": "compiler-profile/build.json",
            "compiler_profile_build_sha256": c.digest(lineage.report.raw),
            "compiler_profile_source_sha256": compatibility.SOURCE_SHA256,
            "historical_compiler_binary_used": False}
        c.require(c.same(original_report, expected), "complete original Store report differs from its actual build")
        members = {"compiler-profile", "module-root", "hia-agent-store", "build.json"}
        for stage in stages.values():
            members.update(Path(row["path"]).name for row in stage.values())
        c.require({path.name for path in folder.iterdir()} == members
                  and {path.name for path in (folder / "module-root").iterdir()} == set(PRODUCTS[1:]),
                  "original Store build output membership differs")
        records = {name: records[name] for name in PRODUCTS}
        report = {"schema": SCHEMA, "kind": "store", "context": context,
            "compiler": compiler, "cold_report": cold_report, "compiler_profile": PROFILE,
            "original_report": c.pin(folder / "build.json", raw_report), "original_admission": original_report,
            "compiler_profile_report": c.pin(lineage.report.path, lineage.report.raw),
            "compiler_profile_admission": c.document(lineage.report.raw), "original_stages": stages,
            "products": records, "metadata": {}, "filtered_unit_count": len(images),
            "module_count": 4, "compile_receipt_count": len(receipts),
            "original_word_filter_canary_buffers_retained": False,
            "word_filter_evidence": "original bounded calls and exact filtered bytes from complete packing inputs",
            "private_product_names": PRIVATE, **SCOPE}
        result = StoreProducts(folder, context, compiler, cold_report, capture, sources, records, {}, report, lineage)
        result.recheck()
        return result
    except BaseException:
        try:
            if lineage is not None:
                lineage.recheck()
        finally:
            capture.close()
        raise


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--action", choices=("build", "admit"), required=True)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--output", type=Path)
    args = p.parse_args(argv)
    cfg = c.document(args.input.read_bytes())
    expected = {"context", "compiler", "cold_report"} | ({"build_root"} if args.action == "admit" else set())
    c.require(type(cfg) is dict and set(cfg) == expected, "explicit original Store input configuration required")
    if args.action == "build":
        c.require(args.output is not None, "fresh Store build output required")
        selected = build(args.output, **cfg)
    else:
        c.require(args.output is None, "read admission cannot replace Store output")
        selected = admit(cfg["build_root"], cfg["context"], cfg["compiler"], cfg["cold_report"])
    print(json.dumps(selected.report, sort_keys=True))


if __name__ == "__main__":
    main()
