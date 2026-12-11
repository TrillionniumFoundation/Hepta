"""Independently construct the NDU successor of the current native constructor.

The complete 89-source domain, 21 rank roles, threshold, engine, native protocols
and size limits remain fixed. A separate discovery constructs the new embedded
normalizer identities. Both original eight-product producers then consume the
frozen declaration. This development observation grants no native DAG, cold,
wheel, installed-release or Worker qualification.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import gzip
import json
from pathlib import Path
import os
import struct
import subprocess
import sys
import time
import traceback

BASE = "6727d9d655e8465c165568669fd1ea4976cdf773"
BASE_TREE = "28a27036ad34cc40577b51fa37a986d781c162cf"
CONTRACT = "docs/HIA_NATIVE_NDU_RANK_BUILD.json"
PREVIOUS = {"bytes": 18186, "sha256": "d0fd5efae2bc3f7b8ea621984d445fd1da34c71b3c9b0b0a431ebe60205f43b1"}
NORMALIZER = {"bytes": 6308553, "sha256": "6d9d48b0e72edd87829c490a852abd8702a551d3c69dd5d78ce67e533dcc0f6b"}
QUALIFICATION_SCOPE = (
    "Constructor identity successor: the complete source domain, rank roles, engine, "
    "threshold, protocols and bounds are retained. Normalizer, proof and context "
    "are independently reconstructed with current constructor identities. This "
    "declaration grants no historical, native DAG, matching-cold, installed-release, "
    "wheel or Worker qualification; their original gates remain required."
)


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError("complete immutable construction bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def successor_contract(previous_raw, products, records):
    """Declare only the three products carrying current constructor identities."""
    from tools.hia_ndu_rank_release import checked_contract, PRODUCTS
    require(pin(previous_raw) == PREVIOUS, "complete previous rank contract differs")
    previous = checked_contract(previous_raw)
    require(set(products) == set(PRODUCTS) and len(previous["source_files"]) == 89
            and len(previous["rank_roles"]) == 21, "complete NDU construction domain differs")
    require(pin(products["normalizer"]) == NORMALIZER, "current complete constructor differs")
    changed = {role for role, raw in products.items()
               if pin(raw) != {k: previous["products"][role][k] for k in ("bytes", "sha256")}}
    require(changed == {"normalizer", "proof", "context"}, "undeclared complete NDU product change")
    require(len(records) == 192, "complete three-record context identity frame differs")
    current = deepcopy(previous)
    current["predecessor_contract_sha256"] = PREVIOUS["sha256"]
    current["qualification_scope"] = QUALIFICATION_SCOPE
    current["current_construction"]["normalizer"] = pin(products["normalizer"])
    current["context_construction"]["context"] = pin(products["context"])
    current["context_construction"]["immutable_records"] = pin(records)
    for role in sorted(changed):
        current["products"][role].update(pin(products[role]))
    require(current["source_files"] == previous["source_files"]
            and current["rank_roles"] == previous["rank_roles"]
            and current["native_protocols"] == previous["native_protocols"]
            and current["source_kit_transport"] == previous["source_kit_transport"],
            "constructor successor changed an independent retained boundary")
    return current


def discover_rank(builds, call, compiler, normalizer, previous_raw):
    """Run every original native packer before declaring new product identities."""
    from tools import hia_ndu_rank_release as rank
    from tools.build_hia_native_store_release import _kit_with_objects
    from tools.build_hia_source_build import _named_source_request
    previous = rank.checked_contract(previous_raw)
    initial = builds.capture_sources({name: name for name in previous["source_files"]})
    require(len(initial) == 89 and all(sha256(raw).hexdigest() == previous["source_files"][name]
            for name, raw in initial.items()), "complete current 89-source domain differs")
    named = {name + ".hepta": rank.PROGRAMS + name + ".hepta" for name in rank.NATIVE_NAMES}
    _, images, raw_sources = builds(named)
    flats = {name: images[name + ".hepta"] for name in rank.NATIVE_NAMES}
    composer, composer_images, _ = builds.kit_objects(rank.KIT_POLICY, rank.KIT_PACKER)
    require(composer_images["selfhost.hepta"] == compiler, "NDU composer compiler differs")
    kits = {}

    def pack(name, magic, parts, **options):
        if name not in kits:
            sources = builds.capture_sources({"source_build_policy.hepta": rank.PROGRAMS + rank.POLICY,
                "selfhost.hepta": rank.PROGRAMS + "selfhost.hepta",
                "source_build_packer.hepta": rank.PROGRAMS + name + ".hepta"})
            kit, compiled = _kit_with_objects(call(composer, "build", _named_source_request(sources, tag=b"HIAKOBJ1")))
            require(compiled["selfhost.hepta"] == compiler, "NDU packer compiler differs")
            kits[name] = kit
        wire = rank.frame(magic, parts, **options)
        first, second = call(kits[name], "build", wire), call(kits[name], "build", wire)
        require(first == second, "two complete native discovery pack calls differ")
        return first

    roles = {role: flats[name] for role, name in rank.ROLE_SOURCES.items()}
    roles["r17"] = pack("ndu_rank_native_owner_packer", b"HIANOP02", [flats[n] for n in rank.OWNER], owner=True)
    roles["r19"] = pack("ndu_rank_native_owner_error_packer", b"HIAERR01", [flats["ndu_rank_native_owner_error"]])
    for role, row in zip(rank.ROLES, previous["rank_roles"], strict=True):
        require(pin(roles[role]) == {k: row[k] for k in ("bytes", "sha256")}, "complete retained rank role differs: " + role)
    engine = pack("ndu_rank_engine_packer", b"HIANEP02", [roles[n] for n in rank.ROLES], engine=True)
    scalar = pack("native_scalar_proof_packer", b"HIAMVK02", [flats[n] for n in rank.SCALAR])
    calls = pack("native_call_proof_packer", b"HIAMCK01", [flats[n] for n in rank.CALL])
    normal_record = struct.pack("<8sQQ32sQ", b"HIANRM01", len(normalizer), 0o500, sha256(normalizer).digest(), 0)
    extra = {"normalizer_record": normal_record, "scalar_image": scalar, "call_image": calls}
    proof = pack("ndu_rank_proof_facade_packer", b"HIANFP01", [extra[n] if n in extra else flats[n] for n in rank.FACADE])
    chunks = builds.capture_sources({str(i): name for i, name in enumerate(rank.THRESHOLD_SOURCES)})
    threshold = b"".join(chunks[str(i)] for i in range(11))
    require(pin(threshold) == {"bytes": rank.THRESHOLD_BYTES, "sha256": rank.THRESHOLD_SHA256}, "complete original threshold differs")
    payload = pack("ndu_rank_context_payload_packer", b"HIANKPL1", [flats["multiversion_background_payload"]], payload=True)
    records = b"".join(rank.identity_record(kind, raw) for kind, raw in ((0, normalizer), (1, proof), (3, threshold)))
    context = pack("ndu_rank_context_records_packer", b"HIANKP02",
                   [flats["ndu_rank_context_records"], flats["ndu_rank_sha_stream_private"], payload], records=records)
    for name, actual in (("packer", flats["ndu_rank_context_records_packer"]),
                         ("policy", flats["ndu_rank_context_records"]), ("payload", payload)):
        require(pin(actual) == previous["context_construction"][name], "retained context component differs: " + name)
    require(pin(flats["ndu_rank_sha_stream_private"]) == previous["current_construction"]["private_sha"], "retained private SHA component differs")
    require(builds.capture_sources(named) == raw_sources
            and builds.capture_sources({name: name for name in initial}) == initial, "physical discovery source bytes changed")
    return {"engine": engine, "context": context, "normalizer": normalizer,
            "proof": proof, "threshold": threshold}, records, [{"role": n, **pin(roles[n])} for n in rank.ROLES]


def build(root, compiler_path, builder_path, output):
    root = Path(root).resolve(strict=True)
    output = Path(output).absolute()
    require(not output.is_relative_to(root), "construction output must be outside source")
    output.mkdir(mode=0o700, exist_ok=False)
    sys.path.insert(0, str(root)); sys.dont_write_bytecode = True
    from tools.build_hia_ndu_evaluator import _read
    from tools.build_hia_source_build import _run_captured, _compiled_sources, _named_source_request
    from tools.build_hia_native_store_release import NativeReleaseSources
    from tools.build_hia_core_static import source_constructor
    from tools.build_hia_nominal_constructor import TRANSPORT_ROLES
    from tools.hia_ndu_evaluator_release import stage_ndu_evaluator
    from tools.hia_ndu_rank_release import stage_ndu_rank, PUBLIC_PRODUCTS, PUBLIC_CONTRACT_PRODUCT

    started = time.monotonic()
    captured, calls = {}, []
    cas = output / "native-calls"; cas.mkdir(mode=0o700)
    report = {"schema": "hepta.hia.ndu-constructor-successor-construction.v1", "passed": False,
        "scope": "DEVELOPMENT_CONSTRUCTION_ONLY", "source_head": BASE, "source_tree": BASE_TREE,
        "whole_cold_qualified": False, "whole_release_qualified": False,
        "native_dag_qualified": False, "wheel_qualified": False, "worker_qualified": False,
        "historical_qualification_reused": False, "original_per_call_limit_seconds": 120,
        "component_construction_limit_seconds": 180, "phase_results": [], "products": []}
    phase, deadline = "initial", time.monotonic()
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")

    def git(*args):
        return subprocess.check_output(["/usr/bin/git", "--no-replace-objects", "-C", str(root), *args], env=env, timeout=60)

    def save():
        report.update(seconds=time.monotonic() - started, native_calls=len(calls))
        (output / "report.json").write_bytes(canonical(report))
        (output / "native-calls.json").write_bytes(canonical(calls))

    def take(path):
        path = Path(path).resolve(strict=True)
        raw = _read(path)
        if path in captured:
            require(captured[path] == raw, "physical construction input changed: " + str(path))
        captured[path] = raw
        return raw

    def source(name):
        if not name.startswith(("examples/", "tools/", "hepta/", "docs/")):
            name = "examples/hia_bootstrap/" + name
        return take(root / name)

    def snapshot_loaded():
        for module in tuple(sys.modules.values()):
            name = getattr(module, "__file__", None)
            if name:
                path = Path(name).resolve()
                if path.is_relative_to(root) and path.suffix == ".py":
                    take(path)

    def retain(raw):
        record = pin(raw); path = cas / (record["sha256"] + ".gz")
        if path.exists():
            require(gzip.decompress(path.read_bytes()) == raw, "native call content collision")
        else:
            path.write_bytes(gzip.compress(raw, compresslevel=1, mtime=0))
        return record

    def call(program, operation, wire):
        snapshot_loaded()
        remaining = deadline - time.monotonic()
        require(remaining > 0, "original component construction deadline reached")
        begin = time.monotonic()
        row = {"ordinal": len(calls), "phase": phase, "operation": operation,
               "program": retain(program), "input": retain(wire), "status": "intent"}
        calls.append(row)
        save()
        try:
            remaining = deadline - time.monotonic()
            require(remaining > 0, "original component construction deadline reached")
            result = _run_captured(program, operation, wire, output, timeout=min(120, remaining))
            row.update(stdout=retain(result.stdout), stderr=retain(result.stderr),
                       returncode=result.returncode, status="returned")
        except BaseException as error:
            row.update(status="exception", error=type(error).__name__ + ": " + str(error))
            for name in ("stdout", "stderr"):
                raw = getattr(error, name, None)
                if isinstance(raw, bytes):
                    row[name] = retain(raw)
            raise
        finally:
            row["seconds"] = time.monotonic() - begin
            save()
        require(result.returncode == 0 and result.stderr == b"" and result.stdout,
                "native constructor successor call refused: " + str(calls[-1]))
        require(time.monotonic() <= deadline, "original component construction deadline reached")
        return result.stdout

    def begin_phase(name):
        nonlocal phase, deadline
        phase = name; deadline = time.monotonic() + 180
        print("BEGIN_NDU_PHASE", name, flush=True)

    def finish_phase():
        remaining = deadline - time.monotonic()
        require(remaining >= 0, "original component construction deadline reached")
        report["phase_results"].append({"phase": phase, "passed": True, "seconds": 180 - remaining,
                                        "original_limit_seconds": 180})
        save()

    def new_builds(contract_raw=None):
        def capture_sources(named):
            return {alias: take(output / "successor-contract.json") if name == CONTRACT and contract_raw is not None
                    else source(name) for alias, name in named.items()}

        def compile_sources(named):
            pinned = capture_sources(named)
            frame = call(seed, "sources", _named_source_request(pinned))
            return frame, _compiled_sources(frame, pinned), pinned
        return NativeReleaseSources(seed, compile_sources, capture_sources, call)

    try:
        require(git("rev-parse", "HEAD").decode().strip() == BASE
                and git("rev-parse", "HEAD^{tree}").decode().strip() == BASE_TREE
                and git("status", "--porcelain=v1") == b"", "exact clean public source is required")
        observer = take(Path(__file__))
        previous_raw = source(CONTRACT)
        require(pin(previous_raw) == PREVIOUS, "complete previous contract differs")
        previous = json.loads(previous_raw)
        compiler, seed = take(compiler_path), take(builder_path)
        require(pin(compiler) == previous["current_construction"]["compiler"]
                and pin(seed) == previous["current_construction"]["source_builder"],
                "current complete compiler or source-builder prerequisite differs")
        sources = {name: source(name) for name in previous["source_files"]}
        require(len(sources) == 89 and all(sha256(raw).hexdigest() == previous["source_files"][name]
                for name, raw in sources.items()), "complete current source domain differs")
        report.update(observer=pin(observer), previous_contract=PREVIOUS, compiler=pin(compiler),
                      source_builder=pin(seed), source_domain=89, rank_roles=21)
        (output / "predecessor-contract.json").write_bytes(previous_raw)
        begin_phase("discovery")
        require(call(seed, "compile", sources["examples/hia_bootstrap/selfhost.hepta"]) == compiler,
                "source builder does not reproduce the exact current compiler")
        builds = new_builds()
        admitted = {name: sha256(source(name)).hexdigest() for name in TRANSPORT_ROLES}
        first_normalizer = take(source_constructor(output / "normalizer-1", (seed, builds, call), admitted))
        require(pin(first_normalizer) == NORMALIZER, "first independently built current constructor differs")
        products, records, roles = discover_rank(builds, call, compiler, first_normalizer, previous_raw)
        declared = successor_contract(previous_raw, products, records)
        contract_raw = canonical(declared)
        declaration = output / "successor-contract.json"
        declaration.write_bytes(contract_raw); declaration.chmod(0o400); take(declaration)
        (output / "discovered-records.bin").write_bytes(records)
        report.update(successor_contract=pin(contract_raw), changed_complete_products=["context", "normalizer", "proof"],
                      unchanged_complete_roles=21, discovered_roles=roles,
                      discovered_products={name: pin(raw) for name, raw in sorted(products.items())})
        finish_phase()
        previous_products = None
        for ordinal in (1, 2):
            begin_phase("original-construction-" + str(ordinal))
            work = output / ("construction-" + str(ordinal)); work.mkdir(mode=0o700)
            builds = new_builds(contract_raw)
            normalizer = first_normalizer if ordinal == 1 else take(source_constructor(
                output / "normalizer-2", (seed, builds, call), admitted))
            require(normalizer == first_normalizer, "independent complete normalizer constructions differ")
            published = {}

            def publish(path, *, expected):
                path = Path(path); raw = take(path)
                require(path.parent == work and path.name not in published
                        and sha256(raw).hexdigest() == expected, "complete native publication differs")
                published[path.name] = raw
                path.chmod(0o500 if raw.startswith(b"\x7fELF") else 0o400)

            stage_ndu_evaluator(work, seed, builds, call, compiler, publish)
            built = stage_ndu_rank(work, seed, builds, call, compiler, normalizer, publish)
            require(built == products and len(published) == 8
                    and set(published) == {path.name for path in work.iterdir()}
                    and published[PUBLIC_CONTRACT_PRODUCT] == contract_raw,
                    "original full NDU construction differs from the frozen declaration")
            for role, name in PUBLIC_PRODUCTS.items():
                require(published[name] == products[role] and take(work / name) == products[role],
                        "complete published native product differs: " + role)
            require(previous_products is None or published == previous_products,
                    "two complete eight-product native constructions differ")
            previous_products = published
            report["products"].append({name: pin(raw) for name, raw in sorted(published.items())})
            finish_phase()
        snapshot_loaded()
        for path, raw in captured.items():
            require(_read(path) == raw, "physical construction input changed at completion: " + str(path))
        require(git("rev-parse", "HEAD").decode().strip() == BASE
                and git("rev-parse", "HEAD^{tree}").decode().strip() == BASE_TREE
                and git("status", "--porcelain=v1") == b"", "physical public source identity changed")
        report.update(passed=True, source_unchanged=True, independent_constructions=2,
                      independent_normalizer_constructions=2, all_eight_complete_products_equal=True,
                      original_stage_ndu_rank_assertions_retained=True,
                      original_stage_ndu_evaluator_assertions_retained=True)
    except BaseException as error:
        report.update(error=type(error).__name__ + ": " + str(error), traceback=traceback.format_exc())
        raise
    finally:
        report["captured_inputs"] = {str(path): pin(raw) for path, raw in sorted(captured.items())}
        save()
    return declaration


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--source-builder", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(build(args.source_root, args.compiler, args.source_builder, args.output))


if __name__ == "__main__":
    main()
