"""Observe current constructor, public proof and NDU consumers independently.

This development observer never changes an old declaration or releases a
product. Every executable is produced by the captured native source builder.
It records two complete constructions and original NDU consumer checks, under
the existing 120-second call and 180-second component deadlines. Full cold,
ordinary release, installation and semantic qualification remain separate.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import time
import traceback


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError("complete immutable bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def build(root, compiler_path, source_builder_path, output, expected_head):
    root, output = Path(root).resolve(strict=True), Path(output).absolute()
    require(not output.is_relative_to(root), "observer output must be outside source")
    output.mkdir(mode=0o700, exist_ok=False)
    sys.path.insert(0, str(root))
    sys.dont_write_bytecode = True
    from tools.build_hia_ndu_evaluator import _read
    from tools.build_hia_source_build import _run_captured, _compiled_sources, _named_source_request
    from tools.build_hia_native_store_release import NativeReleaseSources
    from tools.build_hia_core_static import source_constructor
    from tools.build_hia_nominal_constructor import TRANSPORT_ROLES
    from tools.build_hia_ndu_constructor_successor import discover_rank
    from tools.hia_ndu_rank_release import stage_ndu_rank, PUBLIC_PRODUCTS, PUBLIC_CONTRACT_PRODUCT
    from tools.hia_ndu_evaluator_release import stage_ndu_evaluator
    from tools import generate_hia_proof_native_release as proof
    from tools import generate_hia_native_filter as filters

    start = time.monotonic()
    phase, deadline = "admission", time.monotonic() + 180
    captured, calls = {}, []
    cas = output / "native-calls"
    cas.mkdir(mode=0o700)
    report = {"schema": "hepta.hia.current-constructor-consumers-observation.v1",
        "scope": "DEVELOPMENT_COMPONENT_CONSTRUCTION_ONLY", "passed": False,
        "historical_qualification_reused": False, "semantic_groups_rerun": False,
        "whole_cold_qualified": False, "whole_native_release_qualified": False,
        "installed_release_qualified": False, "worker_qualified": False,
        "original_call_limit_seconds": 120, "original_component_limit_seconds": 180,
        "phases": []}
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")

    def git(*args):
        return subprocess.check_output(["/usr/bin/git", "--no-replace-objects", "-C", str(root), *args],
                                       env=env, timeout=60)

    def save():
        report.update(seconds=time.monotonic() - start, native_call_count=len(calls))
        (output / "report.json").write_bytes(canonical(report))
        (output / "native-calls.json").write_bytes(canonical(calls))

    def take(path):
        path = Path(path).resolve(strict=True)
        raw = _read(path)
        require(path not in captured or captured[path] == raw, "captured input changed: " + str(path))
        captured[path] = raw
        return raw

    def source(name):
        if not name.startswith(("examples/", "tools/", "hepta/", "docs/")):
            name = proof.BOOT + name
        return take(root / name)

    def snapshot_loaded():
        for module in tuple(sys.modules.values()):
            filename = getattr(module, "__file__", None)
            if filename:
                path = Path(filename).resolve()
                if path.is_relative_to(root) and path.suffix == ".py":
                    take(path)

    def retain(raw):
        record = pin(raw)
        path = cas / (record["sha256"] + ".gz")
        if path.exists():
            require(gzip.decompress(path.read_bytes()) == raw, "native content collision")
        else:
            path.write_bytes(gzip.compress(raw, compresslevel=1, mtime=0))
        return record

    def call(program, operation, wire):
        snapshot_loaded()
        remaining = deadline - time.monotonic()
        require(remaining > 0, "original component deadline exhausted")
        began = time.monotonic()
        row = {"ordinal": len(calls), "phase": phase, "operation": operation,
               "program": retain(program), "input": retain(wire), "status": "intent"}
        calls.append(row)
        save()
        try:
            remaining = deadline - time.monotonic()
            require(remaining > 0, "original component deadline exhausted")
            result = _run_captured(program, operation, wire, output, timeout=min(120, remaining))
            row.update(stdout=retain(result.stdout), stderr=retain(result.stderr),
                       returncode=result.returncode, status="returned")
        except BaseException as error:
            row.update(status="exception", error=type(error).__name__ + ": " + str(error))
            for name in ("stdout", "stderr"):
                raw = getattr(error, name, None)
                if type(raw) is bytes:
                    row[name] = retain(raw)
            raise
        finally:
            row["seconds"] = time.monotonic() - began
            save()
        require(result.returncode == 0 and result.stderr == b"" and result.stdout,
                "native component call refused at ordinal " + str(row["ordinal"]))
        require(time.monotonic() <= deadline, "original component deadline exhausted")
        return result.stdout

    def begin_phase(name):
        nonlocal phase, deadline
        phase, deadline = name, time.monotonic() + 180
        print("BEGIN_COMPONENT", name, flush=True)

    def finish_phase():
        require(time.monotonic() <= deadline, "original component deadline exhausted")
        report["phases"].append({"name": phase, "passed": True,
                                 "seconds": 180 - (deadline - time.monotonic())})
        save()

    def new_builds(contract_path=None):
        def capture_sources(named):
            return {alias: take(contract_path) if name == "docs/HIA_NATIVE_NDU_RANK_BUILD.json"
                    and contract_path is not None else source(name) for alias, name in named.items()}

        def compile_sources(named):
            inputs = capture_sources(named)
            frame = call(seed, "sources", _named_source_request(inputs))
            return frame, _compiled_sources(frame, inputs), inputs
        return NativeReleaseSources(seed, compile_sources, capture_sources, call)

    def build_proof(builds, normalizer, destination):
        historical = json.loads(source(proof.RECEIPT))
        previous = json.loads(source("docs/HIA_PROOF_CONSTRUCTOR_SUCCESSOR.json"))["native_construction"]["report"]
        named = {Path(proof.proof_source_path(row["path"])).name: proof.proof_source_path(row["path"])
                 for row in historical["modules"]}
        require(len(named) == len(historical["modules"]), "proof source aliases are not unique")
        first, images, inputs = builds(named)
        second, repeated, repeated_inputs = builds(named)
        require(first == second and images == repeated and inputs == repeated_inputs,
                "two complete proof compilations differ")
        for row in historical["modules"]:
            path = proof.proof_source_path(row["path"])
            alias = Path(path).name
            require(pin(inputs[alias]) == previous["source_files"][path]
                    and pin(images[alias]) == previous["images"][path],
                    "unchanged proof component differs: " + alias)
        small, si, _ = builds.kit_objects(proof.FILTER_POLICY, "native_filter_packer.hepta")
        wide, wi, _ = builds.kit_objects(proof.FILTER_POLICY, proof.WIDE_FILTER)
        require(si["selfhost.hepta"] == wi["selfhost.hepta"] == compiler, "proof kit compiler differs")
        wrappers = {}
        for name, is_wide in (("cold_sha256_alias_packer", False), ("native_scalar_proof_packer", False),
                              ("native_call_proof_packer", False), ("public_proof_facade_packer", True)):
            image = images[name + ".hepta"]
            wire = b"HIANPF01" + struct.pack("<QQ", 2 if is_wide else 1, len(image)) + image
            executable = call(wide if is_wide else small, "build", wire)
            ceiling = 67108864 if is_wide else 8388608
            prefix, sites = filters.template(wire_bytes=ceiling, output_bytes=ceiling,
                                              workspace_bytes=16777216)
            require(len(sites) == 1 and prefix[96:112] == bytes(16), "closed proof filter template differs")
            expected = bytearray(prefix)
            struct.pack_into("<I", expected, sites[0], len(prefix) - sites[0] - 4)
            struct.pack_into("<QQ", expected, 96, len(executable), len(executable))
            require(bytes(expected) + image == executable, "complete native filter differs")
            require(pin(executable) == historical["wrappers"][name], "unchanged proof wrapper differs")
            wrappers[name] = executable

        def flat(name):
            return images[Path(proof.proof_source_path(proof.BOOT + name + ".hepta")).name]

        def packed(name, magic, parts):
            wire = magic + struct.pack("<" + "Q" * len(parts), *map(len, parts)) + b"".join(parts)
            first, second = call(wrappers[name], None, wire), call(wrappers[name], None, wire)
            require(first == second, "two native proof pack calls differ")
            return first
        combined = packed("cold_sha256_alias_packer", b"HIASHA01", (flat("cold_sha256_stream"), flat("cold_sha256_nonalias")))
        require(pin(combined) == historical["combined_sha"], "unchanged proof SHA differs")
        scalar = packed("native_scalar_proof_packer", b"HIAMVK02", tuple(flat(name) for name in proof.SCALAR))
        calls_image = packed("native_call_proof_packer", b"HIAMCK01", tuple(flat(name) for name in proof.CALL))
        require(pin(scalar) == previous["products"][proof.PUBLISHED[0]]
                and pin(calls_image) == previous["products"][proof.PUBLISHED[1]], "unchanged current proof products differ")
        parts = tuple(combined if name == "cold_sha256_combined" else flat(name) for name in proof.FACADE_PREFIX)
        parts += (normalizer, scalar, calls_image, flat("bounded_unroll_receipt"))
        require(len(parts) == 16, "original public proof role inventory differs")
        facade = packed("public_proof_facade_packer", b"HIAUFP01", parts)
        require(len(facade) <= 16777216, "original public proof image bound exceeded")
        products = dict(zip(proof.PUBLISHED[:3], (scalar, calls_image, facade), strict=True))
        products[proof.NORMALIZER] = normalizer
        destination.mkdir(mode=0o700)
        for name, raw in products.items():
            path = destination / name
            path.write_bytes(raw)
            path.chmod(0o500)
            require(take(path) == raw, "complete proof product readback differs")
        return products

    try:
        require(git("rev-parse", "HEAD").decode().strip() == expected_head
                and git("status", "--porcelain=v1") == b"", "exact clean source is required")
        report.update(source_head=expected_head, source_tree=git("rev-parse", "HEAD^{tree}").decode().strip(),
                      observer=pin(take(Path(__file__))))
        compiler, seed = take(compiler_path), take(source_builder_path)
        contract_raw = source("docs/HIA_NATIVE_NDU_RANK_BUILD.json")
        contract = json.loads(contract_raw)
        require(pin(compiler) == contract["current_construction"]["compiler"]
                and pin(seed) == contract["current_construction"]["source_builder"], "native prerequisites differ")
        report.update(compiler=pin(compiler), source_builder=pin(seed), previous_rank_contract=pin(contract_raw))
        admitted = {name: sha256(source(name)).hexdigest() for name in TRANSPORT_ROLES}
        previous_proof, normalizer = None, None
        for ordinal in (1, 2):
            begin_phase("constructor-and-public-proof-" + str(ordinal))
            builds = new_builds()
            require(call(seed, "compile", source("selfhost.hepta")) == compiler, "native self compiler differs")
            current = take(source_constructor(output / ("normalizer-" + str(ordinal)), (seed, builds, call), admitted))
            require(normalizer is None or normalizer == current, "two independently built constructors differ")
            normalizer = current
            products = build_proof(builds, normalizer, output / ("public-proof-" + str(ordinal)))
            require(previous_proof is None or previous_proof == products, "two complete public-proof builds differ")
            previous_proof = products
            report["public_proof_products"] = {name: pin(raw) for name, raw in products.items()}
            finish_phase()
        begin_phase("ndu-discovery")
        products, records, roles = discover_rank(new_builds(), call, compiler, normalizer, contract_raw)
        changed = {role for role, raw in products.items()
                   if pin(raw) != {k: contract["products"][role][k] for k in ("bytes", "sha256")}}
        require(changed == {"normalizer", "proof", "context"} and len(records) == 192,
                "only three constructor-bound NDU products may change")
        declaration = deepcopy(contract)
        declaration["predecessor_contract_sha256"] = pin(contract_raw)["sha256"]
        declaration["qualification_scope"] = "Current strict constructor component observation only; no historical semantic, cold, ordinary release, installation or Worker qualification is transferred."
        declaration["current_construction"]["normalizer"] = pin(normalizer)
        declaration["context_construction"]["context"] = pin(products["context"])
        declaration["context_construction"]["immutable_records"] = pin(records)
        for role in changed:
            declaration["products"][role].update(pin(products[role]))
        declared_raw = canonical(declaration)
        declared_path = output / "successor-rank-contract.json"
        declared_path.write_bytes(declared_raw)
        declared_path.chmod(0o400)
        take(declared_path)
        (output / "context-records.bin").write_bytes(records)
        report.update(successor_rank_contract=pin(declared_raw), unchanged_rank_roles=roles,
                      ndu_products={name: pin(raw) for name, raw in products.items()})
        finish_phase()
        previous_publications = None
        for ordinal in (1, 2):
            begin_phase("original-ndu-construction-" + str(ordinal))
            work = output / ("ndu-" + str(ordinal)); work.mkdir(mode=0o700)
            builds, published = new_builds(declared_path), {}

            def publish(path, *, expected):
                path = Path(path); raw = take(path)
                require(path.parent == work and path.name not in published
                        and sha256(raw).hexdigest() == expected, "complete NDU publication differs")
                published[path.name] = raw

            stage_ndu_evaluator(work, seed, builds, call, compiler, publish)
            built = stage_ndu_rank(work, seed, builds, call, compiler, normalizer, publish)
            require(built == products and len(published) == 8
                    and published[PUBLIC_CONTRACT_PRODUCT] == declared_raw
                    and set(published) == {path.name for path in work.iterdir()}, "original NDU consumer differs")
            for role, name in PUBLIC_PRODUCTS.items():
                require(published[name] == products[role], "whole NDU product differs")
            require(previous_publications is None or published == previous_publications,
                    "two complete original NDU publications differ")
            previous_publications = published
            report["ndu_publications"] = {name: pin(raw) for name, raw in published.items()}
            finish_phase()
        snapshot_loaded()
        for path, raw in captured.items():
            require(_read(path) == raw, "physical input changed at terminal readback: " + str(path))
        require(git("rev-parse", "HEAD").decode().strip() == expected_head
                and git("status", "--porcelain=v1") == b"", "source identity changed")
        report.update(passed=True, source_and_seed_unchanged=True, independent_constructor_builds=2,
                      independent_public_proof_builds=2, independent_ndu_builds=2,
                      original_ndu_consumer_assertions_retained=True, all_native_calls_returned=True)
    except BaseException as error:
        report.update(error=type(error).__name__ + ": " + str(error), traceback=traceback.format_exc())
        raise
    finally:
        report["captured_inputs"] = {str(path): pin(raw) for path, raw in sorted(captured.items())}
        save()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source-root", "compiler", "source-builder", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--expected-head", required=True)
    args = parser.parse_args()
    result = build(args.source_root, args.compiler, args.source_builder, args.output, args.expected_head)
    print(json.dumps({key: result[key] for key in ("passed", "seconds", "native_call_count", "source_head")}))


if __name__ == "__main__":
    main()
