"""Re-admit an explicit current-source 62-source MCP build without execution.

Historical readmit.py keeps its fixed f94386a pins. Every native owner and
mutable backing is still checked by the original p.admit_package implementation.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import importlib.util
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
_name = "_hia_mcp_current_contract_v1"
_path = HERE / "current_contract.py"
if _name not in sys.modules:
    _spec = importlib.util.spec_from_file_location(_name, _path)
    _module = importlib.util.module_from_spec(_spec)
    sys.modules[_name] = _module
    _spec.loader.exec_module(_module)
c = sys.modules[_name]
if Path(c.__file__).resolve() != _path:
    raise ValueError("current readmission contract import origin differs")

SCHEMA = "hepta.audit.current-mcp-readmission.v1"
STATUS = "CURRENT_SOURCE_MCP_PACKAGE_READMITTED_UNEXECUTED"
PACKAGE_STATUS = "CURRENT_MCP_THREE_NATIVE_ELFS_ASSEMBLED_UNEXECUTED"


def capture_qualifier_sources():
    """Capture this qualifier before reading or admitting product evidence."""
    return tuple(c.capture_file(path, maximum=1 << 20, keep=False)
                 for path in (Path(__file__).resolve(), Path(c.__file__).resolve()))


@dataclass
class Prepared:
    source: object
    work: Path
    expected: object
    captures: dict
    build: dict
    manifest: dict
    package: dict
    roles: dict
    source_pins: dict
    forbidden: tuple
    qualifier_sources: tuple

    def recheck(self):
        for item in self.captures.values():
            item.recheck()
        self.source.recheck()
        for item in self.qualifier_sources:
            item.recheck()


def preflight(root, work, expected):
    c.require(type(expected) is c.Expected, "explicit current expected identities required")
    qualifier = capture_qualifier_sources()
    source = c.SourceCapture(root, expected.head, expected.tree)
    root = source.root
    work = c.original_path(work, directory=True)
    c.require(root != work and root not in work.parents and work not in root.parents,
              "original build must be outside complete source")
    captures = {
        "build": c.pinned_file(work / "build.json", expected.build, 4 << 20),
        "manifest": c.pinned_file(work / "manifest.json", expected.manifest, 1 << 20),
        "package": c.pinned_file(work / "products/package.json", expected.package, 4 << 20),
    }
    for name, pin in expected.call_reports:
        captures[name + "_call"] = c.pinned_file(
            work / "products" / name / "case-000/native-result.json", pin, 65536)
    for name, pin in expected.products:
        maximum = {"bridge": 8 << 20, "audit": 16 << 20, "service": 64 << 20}[name]
        captures[name + "_elf"] = c.pinned_file(
            work / "products" / c.PRODUCT_FILES[name], pin, maximum)
    build, manifest, package = (c.document(captures[key].raw) for key in ("build", "manifest", "package"))
    c.require(type(build) is dict and build.get("schema") == "hepta.audit.mcp-native-rebuild.v1"
              and build.get("head") == expected.head and build.get("tree") == expected.tree
              and build.get("status") == PACKAGE_STATUS and build.get("failures") == {}
              and type(build.get("services_executed")) is int and build["services_executed"] == 0
              and type(build.get("jobs")) is int and 1 <= build["jobs"] <= 16
              and build.get("manifest_sha256") == expected.manifest
              and build.get("package_sha256") == expected.package,
              "complete original current build receipt required")
    builder = source.entries.get("experiments/hia_mcp_native_rebuild/build.py")
    c.require(builder is not None and build.get("driver_sha256") == builder["sha256"],
              "build driver must be the actual raw-Git-bound source")
    roster_path = root / "docs/HIA_MCP_CURRENT_AUTHOR_SOURCES_V1.json"
    roster = c.capture_file(roster_path, maximum=4 << 20)
    c.require(roster.sha256 == source.entries["docs/HIA_MCP_CURRENT_AUTHOR_SOURCES_V1.json"]["sha256"],
              "author roster differs from source capture")
    captures["roster"] = roster
    author = c.document(roster.raw)
    roles = author["author_closure"]["roles"]
    c.require(type(roles) is dict and len(roles) == 64 and all(type(v) is str for v in roles.values()),
              "all 64 current source roles required")
    paths = set(roles.values())
    c.require(len(paths) == len({Path(v).stem for v in paths}) == 62,
              "all 62 unique complete current sources required")
    source_pins = {}
    for path in sorted(paths):
        c.require(c.re.fullmatch(r"examples/hia_bootstrap/[a-z][a-z0-9_]{0,47}\.hepta", path) is not None,
                  "unexpected role source path")
        row = source.entries.get(path)
        c.require(row is not None and row["sha256"] == author["files"][path]["sha256"],
                  "role source bytes differ from current raw Git source")
        source_pins[path] = row["sha256"]
    c.require(type(manifest) is dict and manifest.get("schema") == "hepta.audit.current-mcp-package-inputs.v1"
              and manifest.get("source_root") == str(root)
              and type(manifest.get("consumers")) is dict
              and set(manifest["consumers"]) == paths
              and type(build.get("receipts")) is dict and set(build["receipts"]) == paths
              and c.canonical(manifest["consumers"]) == c.canonical(build["receipts"]),
              "complete original build/manifest role inventory differs")
    forbidden = [root, work]
    for path in sorted(paths):
        row = manifest["consumers"][path]
        stem = Path(path).stem
        c.require(type(row) is dict and row.get("source_sha256") == source_pins[path]
                  and row.get("consumer_folder") == str(work / stem)
                  and row.get("bridge_folder") == str(work / (stem + "-bridge")),
                  "role source or original build location changed")
        for key in ("consumer", "bridge"):
            c.require(c.hex_digest(row.get(key + "_report_sha256")), "original role report hash required")
            forbidden.append(c.original_path(row[key + "_folder"], directory=True))
    for key in ("baseline", "generations", "object", "slot_packer"):
        row = manifest.get(key)
        c.require(type(row) is dict and set(row) == {"folder", "report_sha256"}
                  and c.hex_digest(row["report_sha256"]), "original predecessor binding required")
        forbidden.append(c.original_path(row["folder"], directory=True))
    c.require(type(package) is dict and package.get("schema") == "hepta.audit.current-mcp-package.v1"
              and package.get("status") == PACKAGE_STATUS and package.get("source_root") == str(root)
              and package.get("manifest_sha256") == expected.manifest
              and package.get("target_services_executed") is False
              and type(package.get("products")) is dict and set(package["products"]) == set(c.FAMILIES),
              "all three original package families required")
    for name in c.FAMILIES:
        product = package["products"][name]
        case = c.document(captures[name + "_call"].raw)
        c.require(type(product) is dict and product.get("file") == c.PRODUCT_FILES[name]
                  and product.get("sha256") == dict(expected.products)[name]
                  and type(product.get("bytes")) is int
                  and product["bytes"] == len(captures[name + "_elf"].raw)
                  and product.get("ELF_executed") is False
                  and type(product.get("complete_native_call_count")) is int
                  and product["complete_native_call_count"] == c.COUNTS[name]
                  and type(product.get("cases")) is list
                  and len(product["cases"]) == c.COUNTS[name],
                  "complete original package product/count differs")
        first = product["cases"][0]
        c.require(type(case) is dict and case.get("schema") == "hepta.audit.current-mcp-package-native-call.v1"
                  and case.get("status") == "NATIVE_MCP_PACKER_CASE_OBSERVED"
                  and case.get("family") == name and case.get("case") == "complete"
                  and case.get("assembled_ELF_executed") is False
                  and type(first) is dict and first.get("case") == "complete"
                  and first.get("native_report_sha256") == dict(expected.call_reports)[name]
                  and c.canonical(first.get("native")) == c.canonical(case),
                  "original complete-case report differs from the package record")
    for item in captures.values():
        item.recheck()
    source.recheck()
    for item in qualifier:
        item.recheck()
    return Prepared(source, work, expected, captures, build, manifest, package, roles,
                    source_pins, tuple(forbidden), qualifier)


@dataclass
class Admitted:
    prepared: Prepared
    metadata: dict
    images: dict
    original_captures: tuple

    def recheck(self):
        for item in self.original_captures:
            item.recheck()
        self.prepared.recheck()


def admit(prepared, scratch):
    """The original complete native readmission is mandatory; there is no fallback."""
    c.require(type(prepared) is Prepared, "actual current preflight required")
    prepared.recheck()
    root = prepared.source.root
    driver = root / "experiments/hia_current_mcp_package/run_current_mcp_package.py"
    p = runpy.run_path(str(driver))["admission_module"]()
    c.require(Path(p.__file__).resolve() == root / "experiments/hia_current_mcp_package/package_admission.py",
              "original complete package admission import origin differs")
    current = p.current()
    current.bootstrap(root, scratch)
    c.require(c.canonical(p.catalog(root).ROLE_PATHS) == c.canonical(prepared.roles),
              "current catalog and author role sets differ")
    p.validate_manifest(prepared.manifest, root, prepared.roles)
    baseline, generations = (prepared.manifest[name] for name in ("baseline", "generations"))
    context = current.CurrentG3(root, Path(baseline["folder"]), baseline["report_sha256"],
                                Path(generations["folder"]), generations["report_sha256"], scratch)
    images, metadata, captures = p.admit_package(
        context, prepared.work / "products", prepared.expected.package,
        prepared.work / "manifest.json", prepared.expected.manifest)
    c.require(set(images) == set(c.FAMILIES) and metadata["all_62_complete_sources_admitted"] is True
              and type(metadata["complete_native_call_count"]) is int
              and metadata["complete_native_call_count"] == 35
              and metadata["target_services_executed"] is False,
              "original complete package admission did not complete")
    for name in c.FAMILIES:
        c.require(images[name] == prepared.captures[name + "_elf"].raw
                  and c.digest(images[name]) == dict(prepared.expected.products)[name],
                  "independently admitted complete ELF differs from explicit pin")
    result = Admitted(prepared, metadata, images, tuple(captures))
    result.recheck()
    return result


def report(admitted, output):
    prepared = admitted.prepared
    source = prepared.source
    own = prepared.qualifier_sources
    body = {
        "schema": SCHEMA, "status": STATUS, "expected": prepared.expected.record(),
        "paths": {"source": str(source.root), "build": str(prepared.work), "readmission": str(output)},
        "readmission_directory_identity": c.directory_identity(output.stat()),
        "source_custody_sha256": c.digest(c.canonical(source.record())),
        "raw_commit_sha256": c.digest(source.commit_raw), "raw_tree_sha256": c.digest(source.tree_raw),
        "build_driver_sha256": prepared.build["driver_sha256"],
        "original_pinned_files": {key: item.public() for key, item in prepared.captures.items()},
        "admission": admitted.metadata,
        "roles": prepared.roles, "source_sha256": prepared.source_pins,
        "families": prepared.package["products"],
        "native_counts_in_original_evidence": {"consumer": 620, "bridge": 1550, "package": 35},
        "new_native_calls": 0, "services_executed": 0, "Worker_tools_called": False,
        "entrypoint_sources": [item.public() for item in own],
        "qualifier_sources": {name: item.public() for name, item in
                              zip(("readmission", "contract"), own, strict=True)},
        "qualifier_scope": "Captured before preflight; expected head/tree identify the admitted product source, not these qualifier files.",
        "scope": "Full current-source and original native-evidence readmission; no service execution or all-input proof.",
    }
    for item in own:
        item.recheck()
    return body


def write_receipt(admitted, output):
    admitted.recheck()
    source = admitted.prepared.source
    records = [
        c.create_file(output / "source-commit.raw", source.commit_raw),
        c.create_file(output / "source-tree.raw", source.tree_raw),
        c.create_file(output / "source-custody.json", c.canonical(source.record())),
    ]
    body = report(admitted, output)
    for item in records:
        item.recheck()
    admitted.recheck()
    final = c.create_file(output / "reconciled.json", c.canonical(body))
    return body, final.sha256


def verify_receipt(admitted, path, expected):
    receipt = c.pinned_file(path, expected, 8 << 20)
    c.require(receipt.path.name == "reconciled.json", "original current readmission record required")
    folder = c.original_path(receipt.path.parent, directory=True)
    doc = c.document(receipt.raw)
    c.require(c.canonical(doc) == c.canonical(report(admitted, folder)),
              "current readmission record/identities differ from fresh complete admission")
    retained = (
        receipt,
        c.pinned_file(folder / "source-commit.raw", doc["raw_commit_sha256"], 1 << 20),
        c.pinned_file(folder / "source-tree.raw", doc["raw_tree_sha256"], 8 << 20),
        c.pinned_file(folder / "source-custody.json", doc["source_custody_sha256"], 16 << 20),
    )
    c.require(retained[1].raw == admitted.prepared.source.commit_raw
              and retained[2].raw == admitted.prepared.source.tree_raw
              and c.canonical(c.document(retained[3].raw)) == c.canonical(admitted.prepared.source.record()),
              "retained raw Git or full source custody differs")
    for item in retained:
        item.recheck()
    admitted.recheck()
    return doc, retained


def main():
    c.require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,
              "python -I -B without optimization required")
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "build", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    c.add_expected_arguments(parser)
    args = parser.parse_args()
    prepared = preflight(args.root, args.build, c.expected_arguments(args))
    output = c.fresh_directory(args.output, prepared.forbidden)
    admitted = admit(prepared, output)
    body, pin = write_receipt(admitted, output)
    print(c.json.dumps({"status": body["status"], "reconciled_sha256": pin,
                        "new_native_calls": 0, "services_executed": 0}), flush=True)


if __name__ == "__main__":
    main()
