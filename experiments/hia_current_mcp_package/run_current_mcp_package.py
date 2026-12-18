#!/usr/bin/env python3
"""Assemble the complete current bridge, audit and service through HIA packers.

Inputs must be actual complete-source word64 consumers with independently
admitted classic ABI bridges. No final ELF is executed or installed here.
"""
from __future__ import annotations
import argparse
import importlib.util
import json
import os
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent


def admission_module():
    name, path = "_hia_current_mcp_package_admission", HERE / "package_admission.py"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    module = sys.modules[name]
    if Path(module.__file__).resolve() != path:
        raise ValueError("current MCP package admission import origin differs")
    return module


def retain_call_tree(folder, captures, original, selection):
    """Transfer proven file custody with both observations alive and checked."""
    p = admission_module()
    tree = p.current().EvidenceTree(folder, selection)
    p.native().require(set(tree.files) == set(p.CALL_FILES)
        and not any(path.is_dir() for path in folder.iterdir()),
        "closed actual native package call evidence required")
    # Constructing a new tree after releasing/rechecking the old observations
    # could accept changed bytes as its initial state. Keep every old capture
    # and the first native-result observation bound across the new snapshot.
    for item in (*captures, original):
        item.recheck()
    tree.recheck()
    return tree


def run_call(prepared, name, case, image, expected, folder):
    p = admission_module()
    n, context = p.native(), prepared["context"]
    observer, selection = context.observer, context.selection
    folder.mkdir(mode=0o700, exist_ok=False)
    request = p.call_request(prepared, name, case, image)
    request_raw = observer.canonical(request)
    for filename, raw in {"request.json": request_raw, "package-source-map.json": prepared["package_pins"],
                          "packer.classic.bin": image, "input.packet": case[1]}.items():
        observer.save(folder / filename, raw)
    from tools.hia_selfhost_process_owner import run_owned
    owner = run_owned([sys.executable, "-I", "-B", str(HERE / "owned_package_packer.py"),
        "--request", str(folder / "request.json"), "--request-sha256", n.digest(request_raw)],
        cwd=folder, env={"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1"},
        stdout_path=folder / "child.stdout.raw", stderr_path=folder / "child.stderr.raw",
        receipt_path=folder / "owner.json", qualification_seconds=120, cleanup_seconds=3)
    n.require(p.owner_completed(owner), "MCP packer failed its original application pack-call owner: " + case[0])
    original = selection.capture_file(folder / "native-result.json", 65536)
    declared = {"case": case[0], "owner": owner, "native": n.document(original.raw),
                "native_report_sha256": n.digest(original.raw)}
    actual, captures = p.reconcile_call(folder, declared, prepared, name, case, image, expected)
    tree = retain_call_tree(folder, captures, original, selection)
    del captures
    return actual, declared, tree


def run(compiler_root, manifest_path, manifest_sha, output):
    p = admission_module()
    a, n = p.current(), p.native()
    n.require(sys.flags.isolated == 1 and sys.dont_write_bytecode, "isolated package driver without bytecode writes required")
    started = time.monotonic_ns()
    root, output = compiler_root.resolve(strict=True), output.resolve()
    drivers = (HERE, p.bridge().HERE, p.bridge().word64().HERE, a.HERE)
    n.require(all(output != path and path not in output.parents for path in (root, *drivers)),
              "fresh package evidence must be outside all admitted source directories")
    output.mkdir(parents=True, mode=0o700, exist_ok=False)
    # Bootstrap resolves imports and original inventories before reading an
    # explicit manifest; no compiler or application image runs in bootstrap.
    a.bootstrap(root, output)
    from experiments.hia_compiler_modules_v5_workspace import owner_selection as selection
    source_manifest = selection.capture_file(manifest_path, 1 << 20)
    n.require(a.check_digest(manifest_sha) and n.digest(source_manifest.raw) == manifest_sha,
              "explicit package manifest SHA differs")
    value = n.document(source_manifest.raw)
    p.validate_manifest(value, root, p.catalog(root).ROLE_PATHS)
    for row in (value["baseline"], value["generations"], value["object"], value["slot_packer"]):
        folder = Path(row["folder"])
        n.require(output != folder and output not in folder.parents and folder not in output.parents,
                  "package output overlaps original predecessor evidence")
    for row in value["consumers"].values():
        for key in ("consumer_folder", "bridge_folder"):
            folder = Path(row[key])
            n.require(output != folder and output not in folder.parents and folder not in output.parents,
                      "package output overlaps original complete consumer evidence")
    context = a.CurrentG3(root, Path(value["baseline"]["folder"]), value["baseline"]["report_sha256"],
        Path(value["generations"]["folder"]), value["generations"]["report_sha256"], output)
    observer = context.observer
    prepared = p.prepare(context, manifest_path, manifest_sha)
    source_manifest.recheck()
    saved = []
    for filename, raw in (("inputs.json", prepared["manifest_raw"]), ("lineage.json", prepared["lineage"]),
                          ("package-source-map.json", prepared["package_pins"])):
        observer.save(output / filename, raw)
        item = selection.capture_file(output / filename, 4 << 20)
        n.require(item.raw == raw, "saved actual package input differs")
        saved.append(item)
    report = p.report_header(prepared)
    products, trees = {}, []
    try:
        for name in ("bridge", "audit", "service"):
            spec = prepared["families"][name]
            parts = {role: prepared["images"][path] for role, path in spec["paths"].items()}
            if name == "service":
                parts.update(bridge=products["bridge"], audit=products["audit"])
            packet, expected = p.composition(spec, parts)
            image = prepared["images"][spec["packer_source"]]
            folder = output / name
            folder.mkdir(mode=0o700, exist_ok=False)
            suite = p.cases(spec, packet, expected)
            records, actual = [], None
            for index, case in enumerate(suite):
                produced, record, tree = run_call(prepared, name, case, image, expected,
                    folder / ("case-" + str(index).zfill(3)))
                records.append(record)
                trees.append(tree)
                if index == 0:
                    actual = produced
                n.require(produced == (expected if case[3] != 0xffffffff else b""),
                          "an original MCP package case did not reproduce")
                print(json.dumps({"family": name, "case": case[0], "status": "PACKER_CASE_OBSERVED"}), flush=True)
            n.require(actual == expected and len(records) == len(p.case_names(spec)), "complete actual native MCP package required")
            filename = p.PRODUCT_FILES[name]
            observer.save(output / filename, actual)
            item = selection.capture_file(output / filename, spec["maximum"])
            n.require(item.raw == actual, "saved actual native package artifact differs")
            saved.append(item)
            # An assembly artifact is deliberately not installed or launched.
            products[name] = actual
            report["products"][name] = p.product_report(spec, parts, packet, image, actual, records)
            p.recheck(prepared)
        for tree in trees:
            tree.recheck()
        for item in saved:
            item.recheck()
        p.recheck(prepared)
        source_manifest.recheck()
        report["status"] = p.STATUS
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        report["complete_request_wall_ns"] = time.monotonic_ns() - started
        report["scope"] = p.SCOPE
        observer.save(output / "package.json", observer.canonical(report))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler-root", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run(args.compiler_root, args.manifest, args.manifest_sha256, args.output)
    print(json.dumps({"status": result["status"], "products": {
        name: {key: row[key] for key in ("file", "bytes", "sha256", "complete_native_call_count")}
        for name, row in result["products"].items()}}, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
