"""Rebuild current source-bound entry products from explicit public native roots.

This additive development observer does not change the original constructor's
ORIGINAL_ROOT_PINS. It selects the current published seven-root domain, rebuilds
the old entry from the complete predecessor tables, and requires exact old entry
and frontend bytes before publishing two independent current constructions.
All executable products come from the unchanged native Builder and native
frontend binder. Historical construction records grant no cold/release status.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys
import time
import traceback

PROFILE = "current-public-seven-root-source-entry-1879-v1"
FRONTEND_OBSERVER = "tools/construct_hia_native_distribution_frontend.py"
FRONTEND_OBSERVER_PIN = {"bytes": 27837, "sha256": "c67560677cd7e64b0838d3b27d6cdac80bf3438b96e78f700e57d09f9281ebaa"}
BOOTSTRAP_MANIFEST = "native/bootstrap/linux-x86_64/manifest.json"
BOOTSTRAP_MANIFEST_PIN = {"bytes": 12872, "sha256": "6f35c622b2e9eceb649ceeb1da4575d2e58971aefdaf2f2049b3513dabcb43ee"}
FRONTEND_MANIFEST = "native/frontend/linux-x86_64/manifest.json"
FRONTEND_MANIFEST_PIN = {"bytes": 8223, "sha256": "1018bb1432295f41dd9aa425875efc5c963f9a36ad85c5072b06db98d2ed010b"}
CURRENT_DERIVED_ROOTS = {
    "hia-cold-qualification-driver": {"bytes": 334723, "sha256": "fdc5fc15f0f46e91553973fa5c55fc72e2f35630639a7674d894b404996b3b97"},
    "hia-cold-process-owner": {"bytes": 171178, "sha256": "73760d10a5084b3cf4b87385ef3f9432c9f15fa96caab699134b484ca710bcb3"},
}
AUTHORITY_TABLE = "examples/hia_bootstrap/cold_build_sources.hiadat"
BUILD_RECIPE = "examples/hia_bootstrap/cold_build_recipe.hiadat"
CONTRACT = "docs/HIA_SELFHOST_CORE_SUPPORT.json"


def need(value, message):
    if not value:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def content(row):
    return {key: row[key] for key in ("bytes", "sha256")}


def current_root_pins(original, document, names):
    """Select the explicit current domain without mutating original admission."""
    need(set(original) == set(names), "original seven-root domain differs")
    need(document.get("historical_initial_root_inputs") == original,
         "complete historical root declaration differs")
    expected = deepcopy(original)
    expected.update(CURRENT_DERIVED_ROOTS)
    actual = {name: content(document["executables"][name]) for name in names}
    need(actual == expected, "current public seven-root domain differs")
    need(content(document["current_root_derivation"]["product"])
         == expected["hia-cold-qualification-driver"]
         and document["current_root_derivation"]["whole_cold_qualification_claimed"] is False,
         "published current driver derivation differs")
    need(content(document["current_owner_root_derivation"]["product"])
         == expected["hia-cold-process-owner"]
         and document["current_owner_root_derivation"]["whole_cold_qualification_claimed"] is False,
         "published current owner derivation differs")
    return expected


def reviewed_frontend_layout(document, sources, source_manifest_raw, make_manifest):
    """Admit every old source before selecting its historical binding offset."""
    need(len(sources) == 14 and sources == document["native_sources"],
         "complete fourteen-source frontend domain differs")
    need(source_manifest_raw == make_manifest(sources)
         and pin(source_manifest_raw) == content(document["source_manifest"]),
         "complete old frontend source manifest differs")
    offset = document["entry_binding"]["table_offset"]
    need(type(offset) is int and 176 <= offset <= 1048576,
         "historical frontend binding offset differs")
    return {"offsets": {"entry_pins": offset}}


def load_frontend(source):
    path = source / FRONTEND_OBSERVER
    before = path.lstat()
    need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1,
         "complete frontend observer is not a regular source")
    raw = path.read_bytes()
    after = path.lstat()
    fields = ("st_dev", "st_ino", "st_mode", "st_size", "st_mtime_ns", "st_ctime_ns")
    need(all(getattr(before, key) == getattr(after, key) for key in fields)
         and pin(raw) == FRONTEND_OBSERVER_PIN, "complete original frontend observer differs")
    spec = importlib.util.spec_from_file_location("_current_entry_original_frontend", path)
    module = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(path), "exec", dont_inherit=True), module.__dict__)
    capture = module.Capture()
    need(capture.read(path, FRONTEND_OBSERVER_PIN) == raw,
         "frontend observer changed while loaded")
    return module, capture


def entry_iteration(module, frontend, source, directory, receipt, capture,
                    old_tables, current_tables, root_raw, old_entry, used):
    class CurrentEntryBuilder(module.Builder):
        def source_bytes(self, role):
            name = frontend.SOURCE_PREFIX + role + ".hepta"
            raw = capture.read(source / name)
            value = pin(raw)
            need(name not in used or used[name] == value,
                 "entry source changed across independent constructions")
            used[name] = value
            need(name not in self.record["sources"] or self.record["sources"][name] == value,
                 "entry source changed within one construction")
            self.record["sources"][name] = value
            return raw

        def invoke(self, label, executable, raw, arguments=(), timeout=30):
            need(timeout == 30, "original thirty-second native call budget differs")
            capture.read(Path(executable))
            result = super().invoke(label, executable, raw, arguments, timeout)
            capture.read(Path(executable))
            return result

    builder = CurrentEntryBuilder(source, directory, receipt)
    builder.record.update(schema="hepta.hia.current-source-entry-iteration.v1",
                          profile=PROFILE, current_public_root_domain=True,
                          original_root_admission_modified=False)
    builder.save()
    fallback = builder.flat("cold_sha256_stream", "word")
    fast = builder.flat("cold_sha256_nonalias_rolling", "cold-endian-shift")
    native_sha = builder.framed(builder.tool("cold_sha256_alias_packer", "word"),
        "current-entry-cold-sha", b"HIASHA01", [fallback, fast])
    # The cold capsule is the stateful 0/1/2 stream ABI used by the entry.
    # Binding records need a complete one-shot digest, so execute the existing
    # HIA sha256 tool in its original stateless filter protocol instead.
    sha_tool = builder.tool("sha256")
    policy = builder.flat("cold_build_entry")
    packer = builder.tool("cold_build_entry_packer")

    def native_digest(label, raw):
        value = builder.invoke(label, sha_tool, raw)
        need(len(value) == 32 and value == sha256(raw).digest(),
             "native entry input digest differs")
        return value

    roots = [native_digest("root-digest-" + str(index), root_raw[name])
             for index, name in enumerate(frontend.ROOT_NAMES)]
    results, domains = {}, {}
    for label, tables in (("historical", old_tables), ("current", current_tables)):
        digests = [native_digest(label + "-authority-digest", tables[AUTHORITY_TABLE]),
                   native_digest(label + "-recipe-digest", tables[BUILD_RECIPE]), *roots]
        packet = (b"HIAQBE01" + struct.pack("<2Q", len(policy), len(native_sha))
                  + b"".join(digests) + policy + native_sha)
        result = builder.invoke(label + "-source-entry", packer, packet)
        need(result.startswith(b"\x7fELF\x02\x01\x01") and result.endswith(policy + native_sha),
             "native entry lost its complete policy or native SHA")
        if label == "historical":
            need(result == old_entry, "complete predecessor entry was not reproduced")
        else:
            need(result != old_entry, "current source tables did not rebind the entry")
        path = builder.publish(label + "-hia-cold-build", result)
        capture.read(path, pin(result))
        results[label] = result
        domains[label] = {"tables": {name: pin(raw) for name, raw in tables.items()},
            "bound_sha256": [value.hex() for value in digests], "product": pin(result)}
    capture.verify()
    builder.record.update(passed=True, complete_historical_entry_bytes_equal=True,
        current_entry_from_native_packer_stdout=True, native_sha=pin(native_sha),
        native_policy=pin(policy), domains=domains, native_sources=used,
        original_per_call_seconds=30, whole_cold_qualified=False,
        whole_native_delivery_qualified=False)
    builder.save()
    raw = capture.read(directory / "report.json")
    return results, builder.record, pin(raw)


def construct(args):
    need(sys.flags.optimize == 0, "construction assertions must remain enabled")
    sys.dont_write_bytecode = True
    source = args.source.resolve(strict=True)
    output = args.output.absolute()
    need(source == args.source and args.output == output and not output.exists()
         and output.parent.is_dir() and not output.is_relative_to(source)
         and not source.is_relative_to(output), "physical isolated source/output paths required")
    for parent in (source, *source.parents, output.parent, *output.parent.parents):
        need(stat.S_ISDIR(parent.lstat().st_mode), "source/output has a non-directory ancestor")
    sys.path.insert(0, str(source))
    frontend, capture = load_frontend(source)
    identity = frontend.git_identity(source)
    need(identity == {"head": args.expected_head, "tree": args.expected_tree, "tracked_status": ""},
         "actual committed source HEAD/tree/clean state differs")
    capture.read(Path(__file__).resolve())
    original_roots = deepcopy(frontend.ORIGINAL_ROOT_PINS)
    bootstrap_raw = capture.read(source / BOOTSTRAP_MANIFEST, BOOTSTRAP_MANIFEST_PIN)
    old_bootstrap = frontend.unique(bootstrap_raw)
    need(old_bootstrap["schema"] == "hepta.hia.native-bootstrap-distribution.v1"
         and old_bootstrap["target"] == "linux-x86_64"
         and set(old_bootstrap["executables"]) == set(frontend.BOOTSTRAP_NAMES),
         "complete public bootstrap declaration differs")
    selected = current_root_pins(original_roots, old_bootstrap, frontend.ROOT_NAMES)
    root_raw, bootstrap, roots = {}, {}, []
    boot_bin = source / "native/bootstrap/linux-x86_64/bin"
    need({p.name for p in boot_bin.iterdir()} == set(frontend.BOOTSTRAP_NAMES),
         "complete public bootstrap file domain differs")
    for name in frontend.BOOTSTRAP_NAMES:
        row = old_bootstrap["executables"][name]
        need(row["path"] == "bin/" + name, "bootstrap relative path differs")
        path = boot_bin / name
        raw = capture.read(path, content(row))
        mode = stat.S_IMODE(path.lstat().st_mode)
        need(raw.startswith(b"\x7fELF\x02\x01\x01") and mode & 0o100 and not mode & 0o022,
             "public bootstrap executable mode differs")
        bootstrap[name] = pin(raw)
        if name in selected:
            need(pin(raw) == selected[name], "selected current root physical bytes differ")
            root_raw[name] = raw
            roots.append({"name": name, "path": str(path), **pin(raw)})
        else:
            old_entry = raw

    old_front_raw = capture.read(source / FRONTEND_MANIFEST, FRONTEND_MANIFEST_PIN)
    old_front = frontend.unique(old_front_raw)
    need(old_front["schema"] == "hepta.hia.native-distribution-frontend.v1"
         and old_front["bootstrap"] == {"manifest": pin(bootstrap_raw), "executables": bootstrap},
         "historical frontend bootstrap binding differs")
    old_products = {}
    front_dir = source / "native/frontend/linux-x86_64"
    need({p.name for p in front_dir.iterdir()} == {"bin", "manifest.json", "sources.hiasxm"}
         and {p.name for p in (front_dir / "bin").iterdir()} == set(frontend.PRODUCT_NAMES),
         "historical frontend has another complete product domain")
    for name in frontend.PRODUCT_NAMES:
        row = old_front["executables"][name]
        need(row["path"] == "bin/" + name, "historical frontend path differs")
        old_products[name] = capture.read(front_dir / row["path"], content(row))
    original_sources = {name: pin(capture.read(source / name, row))
                        for name, row in old_front["native_sources"].items()}
    old_source_manifest = capture.read(front_dir / "sources.hiasxm", content(old_front["source_manifest"]))
    layout = reviewed_frontend_layout(old_front, original_sources, old_source_manifest, frontend.source_manifest)
    binding_names = [*frontend.BOOTSTRAP_NAMES, "hia-subprocess-wheel"]
    bound = [bootstrap[name]["sha256"] for name in frontend.BOOTSTRAP_NAMES]
    bound.append(pin(old_products["hia-subprocess-wheel"])["sha256"])
    need(old_front["entry_binding"]["order"] == binding_names
         and old_front["entry_binding"]["sha256"] == bound,
         "complete historical frontend pin order differs")
    offset = layout["offsets"]["entry_pins"]
    need(old_products["hia-native-distribution"][offset:offset + 288]
         == b"".join(bytes.fromhex(value) for value in bound),
         "complete historical frontend physical binding differs")

    from tools import hia_current_constructor_source_authority as authority
    from tools.hia_release_contract import validate_release_contract
    need(Path(authority.__file__).resolve() == source / authority.SELF,
         "authority reader was imported from another source")
    read = lambda name: capture.read(source / name)
    old, relation = authority.predecessors(read)
    need(relation["source_count"] == 1879 and relation["cold_source_count"] == 1878,
         "current source-entry catalog domain differs")
    validate_release_contract(source)
    capture.read(source / CONTRACT)
    old_tables = {name: old[name] for name in (AUTHORITY_TABLE, BUILD_RECIPE)}
    current_tables = {name: read(name) for name in old_tables}
    need(all(old_tables[name] != current_tables[name] for name in old_tables),
         "both actual source table and recipe must change")
    module = frontend.load_actual_preseed(source, capture)
    need(module.ROOT_NAMES == frontend.ROOT_NAMES, "unaltered Builder seven-root ordering differs")
    output.mkdir(mode=0o700)
    report = {"schema": "hepta.hia.current-source-entry-observation.v1", "profile": PROFILE,
        "passed": False, "source": str(source), "source_before": identity,
        "original_root_admission_modified": False, "current_public_root_pins": selected,
        "historical_original_root_pins": original_roots,
        "first_four_seed_roots_unchanged": True,
        "current_driver_and_owner_are_explicit_published_derived_inputs": True,
        "target_or_successor_compiler_used": False, "host_compiler_used": False,
        "original_per_call_seconds": 30, "historical_qualification_transferred": False,
        "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
        "authority_relation": relation, "entry_iterations": [], "frontend_iterations": [],
        "capture": capture.rows}
    def save():
        (output / "observation.json").write_bytes(frontend.json_bytes(report))
    try:
        receipt = output / "current-public-roots.json"
        frontend.create(receipt, frontend.json_bytes({"schema": "hepta.hia.native-cold-bootstrap-inputs.v1",
            "profile": PROFILE, "bootstrap": roots, "historical_qualification_reused": False,
            "original_root_admission_modified": False}))
        capture.read(receipt)
        for name, raw in old.items():
            frontend.create(output / "historical-source-domain" / name, raw)
        frontend.create(output / "historical-bootstrap-manifest.json", bootstrap_raw)
        frontend.create(output / "historical-frontend-manifest.json", old_front_raw)
        entry_used, entry_results = {}, []
        for index in range(2):
            directory = output / ("entry-construction-" + str(index + 1))
            actual, record, record_pin = entry_iteration(module, frontend, source, directory,
                receipt, capture, old_tables, current_tables, root_raw, old_entry, entry_used)
            entry_results.append(actual)
            report["entry_iterations"].append({"path": str(directory / "report.json"), **record_pin,
                "invocations": len(record["invocations"]), "products": {k: pin(v) for k, v in actual.items()}})
            save()
        need(entry_results[0] == entry_results[1], "independent complete source-entry products differ")
        current_entry = entry_results[0]["current"]
        used = {}
        old_actual, old_record, old_record_pin = frontend.native_iteration(module, source, None,
            output / "historical-frontend-replay", receipt, capture, used, bootstrap, layout)
        need(old_actual == old_products and used == original_sources,
             "complete native historical frontend was not reproduced")
        report["historical_frontend_replay"] = {"path": str(output / "historical-frontend-replay/report.json"),
            **old_record_pin, "complete_product_bytes_equal": True,
            "native_binder_executed": True, "qualification_transferred": False}
        current_bootstrap = dict(bootstrap, **{"hia-cold-build": pin(current_entry)})
        results = []
        for index in range(2):
            directory = output / ("frontend-construction-" + str(index + 1))
            actual, record, record_pin = frontend.native_iteration(module, source, None,
                directory, receipt, capture, used, current_bootstrap, layout)
            need(used == original_sources, "current frontend changed an original source member")
            results.append(actual)
            report["frontend_iterations"].append({"path": str(directory / "report.json"), **record_pin,
                "invocations": len(record["invocations"]), "products": {k: pin(v) for k, v in actual.items()}})
            save()
        need(results[0] == results[1] and results[0]["hia-subprocess-wheel"] == old_products["hia-subprocess-wheel"],
             "independent current frontend bytes or unchanged companion differ")
        need(frontend.ORIGINAL_ROOT_PINS == original_roots,
             "original constructor admission was modified")
        capture.verify()
        need(frontend.git_identity(source) == identity, "source changed during native construction")
        report.update(native_entry_sources=entry_used, native_frontend_sources=used,
                      original_fourteen_frontend_sources_unchanged=True,
                      complete_historical_entry_bytes_equal=True,
                      complete_historical_frontend_bytes_equal=True,
                      independent_entry_rebuilds=2, independent_frontend_rebuilds=2,
                      complete_current_product_bytes_equal=True)
        publish(frontend, output, source, identity, old_bootstrap, old_front, bootstrap_raw,
                old_front_raw, root_raw, current_entry, current_bootstrap, results[0],
                record, entry_used, used, current_tables, report)
        capture.verify()
        report["source_after"] = frontend.git_identity(source)
        need(report["source_after"] == identity, "source changed before final publication")
        report["passed"] = True
        save()
        return report
    except BaseException:
        report["error"] = traceback.format_exc()
        save()
        raise


def publish(frontend, output, source, identity, old_bootstrap, old_front,
            bootstrap_raw, old_front_raw, roots, current_entry, bootstrap,
            products, record, entry_sources, front_sources, tables, report):
    boot = output / "bootstrap"
    boot.mkdir(mode=0o700)
    (boot / "bin").mkdir(mode=0o700)
    declarations = {}
    for name in frontend.BOOTSTRAP_NAMES:
        raw = current_entry if name == "hia-cold-build" else roots[name]
        frontend.create(boot / "bin" / name, raw, 0o500)
        declarations[name] = {"path": "bin/" + name, **pin(raw)}
    boot_document = {
        "schema": "hepta.hia.native-bootstrap-distribution.v1", "target": "linux-x86_64",
        "source": {"repository": old_bootstrap["source"]["repository"],
                   "commit": identity["head"], "tree": identity["tree"]},
        "executables": declarations,
        "construction": {"scope": PROFILE, "original_root_count": 7,
            "bootstrap_executable_count": 8, "additional_trust_roots": 0,
            "current_public_seven_roots_unchanged": True,
            "all_seven_current_roots_rebuilt_here": False,
            "eighth_entry_independent_rebuilds": 2,
            "eighth_entry_complete_product_bytes_equal": True,
            "native_packer_stdout_selected": True,
            "target_or_successor_compiler_used": False, "host_compiler_used": False,
            "historical_qualification_transferred": False,
            "whole_cold_qualified": False, "whole_native_delivery_qualified": False},
        "entry_source_tables": {name: pin(raw) for name, raw in tables.items()},
        "entry_native_sources": entry_sources,
        "historical_construction_provenance": {
            "manifest": pin(bootstrap_raw), "source": old_bootstrap["source"],
            "records": {key: value for key, value in old_bootstrap.items() if key not in ("schema", "target", "source", "executables")},
            "historical_only": True, "qualification_transferred": False},
        "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
    }
    boot_manifest = frontend.json_bytes(boot_document)
    frontend.create(boot / "manifest.json", boot_manifest)
    destination = output / "frontend"
    destination.mkdir(mode=0o700)
    (destination / "bin").mkdir(mode=0o700)
    declared_products = {}
    for name in frontend.PRODUCT_NAMES:
        frontend.create(destination / "bin" / name, products[name], 0o500)
        declared_products[name] = {"path": "bin/" + name, **pin(products[name]), "mode": 0o500}
    sources_raw = frontend.source_manifest(front_sources)
    frontend.create(destination / "sources.hiasxm", sources_raw)
    document = {
        "schema": "hepta.hia.native-distribution-frontend.v1", "target": "linux-x86_64",
        "entry_protocol": "hepta.hia.native-distribution-build.v1",
        "cold_only_protocol": "hepta.hia.native-distribution-cold.v1",
        "executables": declared_products,
        "bootstrap": {"manifest": pin(boot_manifest), "executables": bootstrap},
        "entry_binding": record["entry_binding"], "native_sources": front_sources,
        "source_manifest": {"path": "sources.hiasxm", **pin(sources_raw)},
        "native_policy": record["native_policy"], "native_sha": record["native_sha"],
        "subprocess_policy": record["subprocess_policy"],
        "construction": {
            "method": "seven-seed-native-assembly-projector-backend-packer",
            "root_names": list(frontend.ROOT_NAMES), "root_count": 7,
            "bootstrap_publication_count_unchanged": 8, "additional_trust_roots": 0,
            "current_public_root_domain": PROFILE,
            "independent_rebuilds": 2, "complete_product_bytes_equal": True,
            "native_packer_and_binder_executed": True,
            "target_or_successor_compiler_used_for_compilation": False,
            "source_and_inputs_unchanged": True,
            "receipts": [content(row) for row in report["frontend_iterations"]]},
        "historical_construction_provenance": {"manifest": pin(old_front_raw),
            "construction": old_front["construction"],
            "publication_projection": old_front.get("publication_projection"),
            "historical_only": True, "qualification_transferred": False},
        "whole_cold_qualified": False, "whole_native_distribution_qualified": False,
    }
    front_manifest = frontend.json_bytes(document)
    frontend.create(destination / "manifest.json", front_manifest)
    expected = {"manifest.json", "sources.hiasxm", *("bin/" + name for name in frontend.PRODUCT_NAMES)}
    need({str(path.relative_to(destination)) for path in destination.rglob("*") if path.is_file()} == expected,
         "frontend delivery contains an unexpected product")
    for folder, declarations in ((boot, boot_document["executables"]), (destination, declared_products)):
        for name, row in declarations.items():
            need(pin((folder / row["path"]).read_bytes()) == content(row), "final publication readback differs")
    report["bootstrap_manifest"] = {"path": str(boot / "manifest.json"), **pin(boot_manifest)}
    report["frontend_manifest"] = {"path": str(destination / "manifest.json"), **pin(front_manifest)}
    report["products"] = {**{name: pin(raw) for name, raw in products.items()}, "hia-cold-build": pin(current_entry)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--expected-tree", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    for value in (args.expected_head, args.expected_tree):
        need(re.fullmatch("[0-9a-f]{40}", value) is not None, "complete Git identity required")
    started = time.monotonic_ns()
    result = construct(args)
    print(json.dumps({"passed": result["passed"], "profile": PROFILE,
        "elapsed_ns": time.monotonic_ns() - started, "bootstrap_manifest": result["bootstrap_manifest"],
        "frontend_manifest": result["frontend_manifest"], "products": result["products"],
        "whole_cold_qualified": False, "whole_native_delivery_qualified": False}, indent=2), flush=True)


if __name__ == "__main__":
    main()
