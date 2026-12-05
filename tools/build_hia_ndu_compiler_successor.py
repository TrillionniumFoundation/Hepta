"""Construct an exact NDU compiler successor without inheriting qualification.

Only the selfhost source identity may differ from the predecessor's complete
89-source rank contract.  The five products, 21 rank roles, threshold chunks,
and source-kit limits retain their complete predecessor identities.  The new
identity contract is frozen before either independent native construction.
The original evaluator contract and historical qualification readers are inputs,
not documents this development constructor rewrites.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools.build_hia_ndu_evaluator import _read
from tools.build_hia_source_build import (
    SOURCES, _check_compile_receipt, _check_pack_output, _compiled_sources,
    _named_source_request, _rebuild_source_seed, _run_captured, _source_bundle,
)
from tools.generate_hia_source_build import PACK_MAGIC, ROLE_NAMES
from tools.qualify_hia_selfhost import CHILD, compile_stage, invoke
from tools.hia_ndu_evaluator_release import (
    CONTRACT as LEAF_CONTRACT, CONTRACT_SHA256 as LEAF_SHA256, stage_ndu_evaluator,
)
from tools.hia_ndu_rank_release import (
    CONTRACT, PRODUCTS, ROLES, THRESHOLD_SOURCES, checked_contract, stage_ndu_rank,
)

SELFHOST = "examples/hia_bootstrap/selfhost.hepta"
PREDECESSOR_SHA256 = "d0a4b5d83dd0f6802728adf19cd4b2e2349af72416c894420e612cb1fdd232fd"


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def identity(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def successor_contract(predecessor_raw, sources, compiler, source_builder):
    """Declare a compiler-only successor, retaining every noncompiler boundary."""
    old = checked_contract(predecessor_raw)
    if len(old["source_files"]) != 89 or set(sources) != set(old["source_files"]):
        raise ValueError("the complete 89-source rank domain differs")
    if len(old["rank_roles"]) != 21 or tuple(r["role"] for r in old["rank_roles"]) != ROLES:
        raise ValueError("the complete 21-role rank domain differs")
    if set(old["products"]) != set(PRODUCTS):
        raise ValueError("the complete five-product rank domain differs")
    changed = {name for name, raw in sources.items()
               if sha256(raw).hexdigest() != old["source_files"][name]}
    if changed != {SELFHOST}:
        raise ValueError("a compiler successor must change only selfhost source")
    if not set(THRESHOLD_SOURCES) <= set(sources):
        raise ValueError("the complete eleven threshold chunks are required")
    value = deepcopy(old)
    value["source_files"][SELFHOST] = sha256(sources[SELFHOST]).hexdigest()
    value["predecessor_contract_sha256"] = sha256(predecessor_raw).hexdigest()
    value["current_construction"] = {
        "domain": "declared exact inputs; execution is established by separate construction receipts",
        "compiler": identity(compiler),
        "source_builder": identity(source_builder),
        "normalizer": {key: old["products"]["normalizer"][key] for key in ("bytes", "sha256")},
        "private_sha": deepcopy(old["current_construction"]["private_sha"]),
        "required_native_pack_calls": 2,
        "required_independent_constructions": 2,
    }
    value["context_construction"].pop("two_exact_constructions", None)
    value["context_construction"]["required_exact_constructions"] = 2
    value["qualification_scope"] = (
        "This compiler-successor identity contract is frozen before construction. "
        "It grants no historical, ordinary-release, installed-rebuild or matching-cold qualification; "
        "independent current construction and qualification receipts are required."
    )
    for key in ("products", "rank_roles", "native_protocols", "source_kit_transport"):
        if value[key] != old[key]:
            raise ValueError("compiler successor changed a retained complete boundary: " + key)
    return value


def build(output, compiler, predecessor=None):
    from tools.build_hia_native_store_release import NativeReleaseSources
    from tools.build_hia_core_static import source_constructor
    from tools.build_hia_nominal_constructor import TRANSPORT_ROLES

    output, compiler = Path(output), Path(compiler).resolve(strict=True)
    predecessor = None if predecessor is None else Path(predecessor).resolve(strict=True)
    output.mkdir(mode=0o700)
    captured = {}
    calls = []
    cas = output / "native-calls"
    cas.mkdir(mode=0o700)
    started = time.monotonic()
    report = {"schema": "hepta.hia.ndu-compiler-successor-construction.v1", "passed": False,
              "scope": "DEVELOPMENT_CONSTRUCTION_ONLY", "matching_cold": False,
              "whole_installed_release": False, "historical_qualification_reused": False}

    def take(path):
        path = Path(path).resolve(strict=True)
        raw = _read(path)
        if path in captured and captured[path] != raw:
            raise ValueError("construction input changed: " + str(path))
        captured[path] = raw
        return raw

    def retain(raw):
        pin = identity(raw)
        target = cas / pin["sha256"]
        if target.exists():
            if _read(target) != raw:
                raise ValueError("native construction content collision")
        else:
            target.write_bytes(raw)
        return pin

    def call(program, operation, wire):
        # Helpers imported lazily by a constructor must be captured before their
        # first native call, as well as checked again at terminal publication.
        snapshot_loaded()
        begin = time.monotonic()
        result = _run_captured(program, operation, wire, output)
        row = {"ordinal": len(calls), "operation": operation, "program": retain(program),
               "input": retain(wire), "stdout": retain(result.stdout), "stderr": retain(result.stderr),
               "returncode": result.returncode, "seconds": time.monotonic() - begin}
        calls.append(row)
        (output / "native-calls.json").write_bytes(encoded(calls))
        if result.returncode or result.stderr or not result.stdout:
            raise ValueError("native successor construction refused: " + str(row))
        return result.stdout

    def source(relative):
        if not relative.startswith(("examples/", "tools/", "docs/", "hepta/")):
            relative = "examples/hia_bootstrap/" + relative
        return take(ROOT / relative)

    def snapshot_loaded():
        for module in tuple(sys.modules.values()):
            name = getattr(module, "__file__", None)
            if name is None:
                continue
            path = Path(name).resolve()
            if path.is_relative_to(ROOT) and path.suffix == ".py":
                take(path)

    try:
        take(Path(__file__))
        take(CHILD)
        compiler_raw = take(compiler)
        if predecessor is None:
            from tests.hia_installed_resource_history import ndu_rank_predecessor_bytes
            old_raw = ndu_rank_predecessor_bytes()
        else:
            old_raw = take(predecessor)
        if sha256(old_raw).hexdigest() != PREDECESSOR_SHA256:
            raise ValueError("predecessor is not the fixed complete rank construction contract")
        old = checked_contract(old_raw)
        old_sources = {name: source(name) for name in old["source_files"]}
        leaf_raw = source(LEAF_CONTRACT)
        if sha256(leaf_raw).hexdigest() != LEAF_SHA256:
            raise ValueError("historical evaluator contract differs")
        (output / "predecessor-contract.json").write_bytes(old_raw)
        (output / "historical-evaluator-contract.json").write_bytes(leaf_raw)
        # Capture every implementation that is loaded before native execution.
        snapshot_loaded()
        bootstrap = output / "source-builder"
        bootstrap.mkdir(mode=0o700)
        private_compiler = bootstrap / "compiler.image.bin"
        private_compiler.write_bytes(compiler_raw)
        private_compiler.chmod(0o400)
        take(private_compiler)
        image, receipt = compile_stage(bootstrap, "self-rebuild", private_compiler,
                                       old_sources[SELFHOST], workspace_fill=0x5a)
        if image.read_bytes() != compiler_raw:
            raise ValueError("supplied compiler does not reproduce the exact current selfhost")
        _check_compile_receipt(receipt, compiler=compiler_raw, source=old_sources[SELFHOST], produced=compiler_raw)
        source_raw = {name: source(name) for name in SOURCES[:3]}
        images = {}
        for label, name in (("policy", SOURCES[0]), ("packer", SOURCES[2])):
            path, receipt = compile_stage(bootstrap, label, private_compiler, source_raw[name])
            raw = take(path)
            _check_compile_receipt(receipt, compiler=compiler_raw, source=source_raw[name], produced=raw)
            images[label] = (path, raw)
        policy, packer = images["policy"][1], images["packer"][1]
        frame = struct.pack("<4Q", PACK_MAGIC, len(policy), len(compiler_raw), len(packer)) + policy + compiler_raw + packer
        receipt, packed = invoke(bootstrap, "bootstrap-pack", images["packer"][0], frame)
        seed = _check_pack_output(receipt, packed, artifact=packer, source=frame)
        if call(seed, "compile", old_sources[SELFHOST]) != compiler_raw:
            raise ValueError("native source builder does not reproduce the supplied compiler")
        wire = _source_bundle([source_raw[name] for name in SOURCES[:3]])
        selected = dict(zip(ROLE_NAMES, (source_raw[name] for name in SOURCES[:3]), strict=True))
        selected_images = dict(zip(ROLE_NAMES, (policy, compiler_raw, packer), strict=True))
        seed, kit, generations = _rebuild_source_seed(seed, wire, selected, selected_images, bootstrap)
        (bootstrap / "hia-source-build").write_bytes(seed)
        (bootstrap / "hia-source-build").chmod(0o500)
        (bootstrap / "sourcekit.bin").write_bytes(kit)
        (bootstrap / "generations.json").write_bytes(encoded(generations))
        # This is the final proposed contract.  Both complete builds consume these
        # exact bytes; no observation or inherited historical PASS is added later.
        contract = successor_contract(old_raw, old_sources, compiler_raw, seed)
        contract_raw = encoded(contract)
        declared_path = output / "successor-contract.json"
        declared_path.write_bytes(contract_raw)
        declared_path.chmod(0o400)
        take(declared_path)
        constructions = []
        previous_products = None
        for number in (1, 2):
            work = output / ("construction-" + str(number))
            work.mkdir(mode=0o700)

            def capture_sources(named):
                return {alias: take(declared_path) if name == CONTRACT else source(name)
                        for alias, name in named.items()}

            def compile_sources(named):
                pinned = capture_sources(named)
                frame = call(seed, "sources", _named_source_request(pinned))
                return frame, _compiled_sources(frame, pinned), pinned

            builds = NativeReleaseSources(seed, compile_sources, capture_sources, call)
            admitted = {name: sha256(source(name)).hexdigest() for name in TRANSPORT_ROLES}
            normalizer_path = source_constructor(work / "normalizer", (seed, builds, call), admitted)
            normalizer = take(normalizer_path)
            expected = contract["products"]["normalizer"]
            if identity(normalizer) != {key: expected[key] for key in ("bytes", "sha256")}:
                raise ValueError("independently source-built complete normalizer differs")
            products = {}
            stage = work / "products"
            stage.mkdir(mode=0o700)

            def publish(path, *, expected):
                path = Path(path)
                raw = take(path)
                if path.parent != stage or path.name in products or sha256(raw).hexdigest() != expected:
                    raise ValueError("native successor publication differs")
                products[path.name] = raw

            stage_ndu_evaluator(stage, seed, builds, call, compiler_raw, publish)
            stage_ndu_rank(stage, seed, builds, call, compiler_raw, normalizer, publish)
            if len(products) != 8 or (previous_products is not None and products != previous_products):
                raise ValueError("two complete eight-product native constructions differ")
            previous_products = products
            constructions.append({name: identity(raw) for name, raw in sorted(products.items())})
            print("COMPLETE_NDU_CONSTRUCTION", number, len(products), flush=True)
        snapshot_loaded()
        for path, raw in captured.items():
            if _read(path) != raw:
                raise ValueError("construction input changed before completion: " + str(path))
        report.update(passed=True, source_unchanged=True, independent_constructions=2,
                      all_eight_complete_products_equal=True, predecessor_contract=identity(old_raw),
                      successor_contract=identity(contract_raw), compiler=identity(compiler_raw),
                      source_builder=identity(seed), source_builder_generations=generations,
                      source_domain=89, rank_roles=21, products=constructions)
    except BaseException as error:
        report.update(error=type(error).__name__ + ": " + str(error), traceback=traceback.format_exc())
        raise
    finally:
        report.update(seconds=time.monotonic() - started, native_calls=len(calls),
                      captured_inputs={str(path): identity(raw) for path, raw in sorted(captured.items())})
        (output / "report.json").write_bytes(encoded(report))
    return output / "successor-contract.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--predecessor", type=Path,
                        help="optional exact predecessor file; defaults to the repository's frozen complete bytes")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(build(args.output, args.compiler, args.predecessor))


if __name__ == "__main__":
    main()
