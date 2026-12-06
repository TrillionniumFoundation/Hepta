"""Declare the current-source native proof products as an HIASTD01 DAG.

This development author writes checked data. The installed release owner alone
executes that data: source capture, double compilation, kit construction, packing,
hash checks, and publication remain native HIA operations. Stage 2 supplies the
single current normalizer product. No previously built proof executable is a
source input, and the stage-12 evaluator is not republished here.
"""
from hashlib import sha256
from pathlib import Path
import json

from tools.generate_hia_native_controller_release import (
    BOOT, FILTER_POLICY, WIDE_FILTER, ControllerRecipe, current_source_compiler,
    bind_checked_kit_body,
)

from tools.hia_native_toolchain_binding import bind_recipe

from tools.generate_hia_proof_cold_sha256_nonalias import SOURCE_PATH as PROOF_SHA_PATH, SOURCE_PIN as PROOF_SHA_PIN

ROOT = Path(__file__).resolve().parents[1]
COLD_SHA_PATH = BOOT + "cold_sha256_nonalias.hepta"


def proof_source_path(path):
    """Resolve this proof domain without selecting the cold seed source."""
    return PROOF_SHA_PATH if path == COLD_SHA_PATH else path


def capture_proof_sha(record):
    rows = [row for row in record["modules"] if row["path"] == COLD_SHA_PATH]
    if (len(rows) != 1 or rows[0]["source"] != PROOF_SHA_PIN
            or record["source_files"].get(COLD_SHA_PATH) != PROOF_SHA_PIN):
        raise ValueError("proof component authority no longer binds the exact ordinary SHA source")
    raw = (ROOT / PROOF_SHA_PATH).read_bytes()
    if {"bytes": len(raw), "sha256": sha256(raw).hexdigest()} != PROOF_SHA_PIN:
        raise ValueError("ordinary proof SHA source differs from its fixed source domain")
    return raw

RECIPE = BOOT + "release_stage_proof.hiastd"
RECEIPT = "docs/HIA_BACKGROUND_NATIVE_PROOF_QUALIFICATION.json"
NORMALIZER = "hia-nominal-constructor"
PUBLISHED = (
    "hia-native-scalar-proof",
    "hia-native-call-proof",
    "hia-rank-public-proof.bin",
    "hia-native-proof-build.json",
)
SCALAR = (
    "native_scalar_proof_policy", "native_scalar_proof_hash", "core_admission",
    "json_canonical", "multiversion_proof_graph", "cnf",
    "evaluate_reference_wire", "scalar_reference", "general_cnf",
)
CALL = (
    "native_call_proof_policy", "native_scalar_proof_hash", "core_admission",
    "json_canonical", "multiversion_proof_graph", "native_call_closure_graph",
    "evaluate_reference_wire", "scalar_reference", "general_call_cnf",
    "native_call_graph_linker",
)
FACADE_PREFIX = (
    "public_proof_facade", "cold_sha256_combined", "multiversion_prepare_process",
    "native_public_proof_receipt", "native_public_proof_json",
    "native_public_call_proof_receipt", "public_proof_typed", "public_proof_values",
    "bounded_unroll_transform", "bounded_unroll_interface",
    "bounded_unroll_solver", "bounded_unroll_workflow",
)
ORIGINAL_GROUPS = (
    "qualify-facade-typed-public-v9.py",
    "qualify-facade-primitive-semantics-v8.py",
    "qualify-facade-call-semantics-v8.py",
    "qualify-facade-call-profile-v8.py",
    "qualify-facade-call-normalization-v8.py",
    "qualify-facade-call-signals-v8.py",
    "qualify-bounded-public-facade-v8.py",
    "qualify-bounded-concentrated-facade-v8.py",
    "qualify-call-receipt-v8.py",
    "qualify-native-call-proof-owner-semantics-v2.py",
    "qualify-native-call-proof-owner-private-api-v1.py",
    "qualify-native-call-proof-owner-faults-v1.py",
    "qualify-native-call-proof-owner-general-faults-v1.py",
    "qualify-native-call-proof-owner-profile-v1.py",
    "qualify-native-call-proof-owner-summary-faults-v1.py",
    "qualify-semantics.py", "qualify-order.py", "qualify-private.py",
    "qualify-expired-order.py", "qualify-primitive-absolute-endpoints-v3.py",
)


def pin(recipe, view, record):
    assert type(record["bytes"]) is int and record["bytes"] >= 0
    digest = bytes.fromhex(record["sha256"])
    assert len(digest) == 32
    recipe.node(8, (recipe.length(view), recipe.q(record["bytes"])))
    recipe.node(8, (recipe.digest(view), recipe.literal(digest)))


def pin_current_kit(recipe, view, record):
    """Retain the existing DAG's complete kit and immutable prefix checks.

    The native owner already verifies HIAKIMG1 and all three embedded image
    extents before accepting a kit.  The current kit adds that 64-byte trailer;
    the frozen component record identifies its unchanged executable prefix.
    """
    recipe.node(8, (recipe.length(view), recipe.q(record["bytes"] + 64)))
    prefix = recipe.node(15, (view, 0, record["bytes"]))
    pin(recipe, prefix, record)


def bind_proof_source_table(raw):
    """Change exactly the stage-18 source-domain row, preserving all others."""
    from tools.hia_native_release_dependencies import read_source_table
    read_source_table(raw)
    original = b"compile\t18\tproof-0\tcold_sha256_nonalias.hepta\tcold_sha256_nonalias.hepta\n"
    current = b"compile\t18\tproof-0\tproof_cold_sha256_nonalias.hepta\tproof_cold_sha256_nonalias.hepta\n"
    if raw.count(original) == 1 and raw.count(current) == 0:
        return raw.replace(original, current)
    if raw.count(original) == 0 and raw.count(current) == 1:
        return raw
    raise ValueError("proof source table does not contain one exact admitted domain row")


def declaration():
    raw = (ROOT / RECEIPT).read_bytes()
    record = json.loads(raw)
    assert record["schema"] == "hepta.hia.current-proof-native-release.v1"
    assert record["component_qualified"] is True
    assert record["current_source_native_construction"] is True
    assert record["native_filter_construction_passed"] is True
    assert record["original_assertions_domains_timeouts_unchanged"] is True
    groups = record["original_groups"]
    assert len(groups) == len(ORIGINAL_GROUPS)
    assert {row["script"] for row in groups} == set(ORIGINAL_GROUPS)
    assert all(row["passed"] is True and row["current_products_bound"] is True
               for row in groups)
    assert record["normalizer"]["current_source_constructed"] is True
    assert record["normalizer"]["name"] == NORMALIZER
    trees = record["recursive_algorithm_trees"]
    assert set(trees) == set(PUBLISHED[:3])
    for name, tree in trees.items():
        leaves = tree["leaves"]
        assert tree["physical_byte_locations_verified"] is True
        assert tree["recursive_algorithm_leaf_count"] == len(leaves)
        assert 1 <= len(leaves) <= 64
        assert all(0 < row["bytes"] <= 4194304 for row in leaves)
        assert 0 < record["products"][name]["bytes"] <= 16777216
    # These are component proofs. Whole-cold/installed-owner gates remain
    # separate, and cannot be converted to true by this data generator.
    assert record["whole_native_release"] is False
    return raw, record


def build_recipe():
    raw, record = declaration()
    modules = record["modules"]
    logical_paths = sorted(row["path"] for row in modules)
    assert len(logical_paths) == len(set(logical_paths))
    proof_sha = capture_proof_sha(record)
    paths = sorted(proof_source_path(path) for path in logical_paths)
    required = {
        BOOT + FILTER_POLICY, BOOT + WIDE_FILTER,
        BOOT + "native_filter_packer.hepta", BOOT + "selfhost.hepta",
        BOOT + "source_release_kit.hepta", BOOT + "source_build_packer.hepta",
        BOOT + "native_scalar_proof_packer.hepta",
        BOOT + "native_call_proof_packer.hepta",
        BOOT + "public_proof_facade_packer.hepta",
        BOOT + "cold_sha256_alias_packer.hepta",
    }
    required.update(BOOT + name + ".hepta" for name in (*SCALAR, *CALL))
    required.update(BOOT + name + ".hepta" for name in FACADE_PREFIX
                    if name != "cold_sha256_combined")
    required.update(BOOT + name + ".hepta" for name in (
        "cold_sha256_stream", "cold_sha256_nonalias", "bounded_unroll_receipt",
    ))
    assert required <= set(logical_paths)

    r = ControllerRecipe()
    r.compile_exact(paths)
    pin(r, r.import_product("hia-source-build"), current_source_compiler(record["compiler"]))
    for row in modules:
        assert row["two_compile_identical"] is True
        pin(r, r.source_views[proof_source_path(row["path"])], row["source"])
        pin(r, r.compiled[proof_source_path(row["path"])], row["flat"])
    for path, source_pin in sorted(record["source_files"].items()):
        pin(r, r.source(proof_source_path(path)), source_pin)

    r.small_builder = r.checked_kit("native_filter_packer.hepta")
    r.wide_builder = r.checked_kit(WIDE_FILTER)
    pin_current_kit(r, r.small_builder, record["kits"]["small"])
    pin_current_kit(r, r.wide_builder, record["kits"]["wide"])
    wrappers = {}
    for name, wide in (
        ("cold_sha256_alias_packer", False),
        ("native_scalar_proof_packer", False),
        ("native_call_proof_packer", False),
        ("public_proof_facade_packer", True),
    ):
        view = r.native_filter(r.compiled[BOOT + name + ".hepta"], wide=wide)
        pin(r, view, record["wrappers"][name])
        wrappers[name] = view

    def flat(name):
        return r.compiled[proof_source_path(BOOT + name + ".hepta")]

    def packed(name, magic, parts):
        packet = r.concat(r.literal(magic),
                          *(r.length(part) for part in parts), *parts)
        return r.run(wrappers[name], packet, 0)

    combined = packed("cold_sha256_alias_packer", b"HIASHA01",
                      (flat("cold_sha256_stream"), flat("cold_sha256_nonalias")))
    pin(r, combined, record["combined_sha"])
    scalar = packed("native_scalar_proof_packer", b"HIAMVK02",
                    tuple(flat(name) for name in SCALAR))
    pin(r, scalar, record["products"][PUBLISHED[0]])
    call = packed("native_call_proof_packer", b"HIAMCK01",
                  tuple(flat(name) for name in CALL))
    pin(r, call, record["products"][PUBLISHED[1]])
    normalizer = r.import_product(NORMALIZER)
    pin(r, normalizer, record["normalizer"])
    facade_parts = tuple(combined if name == "cold_sha256_combined" else flat(name)
                         for name in FACADE_PREFIX)
    facade_parts += (normalizer, scalar, call, flat("bounded_unroll_receipt"))
    assert len(facade_parts) == 16
    facade = packed("public_proof_facade_packer", b"HIAUFP01", facade_parts)
    pin(r, facade, record["products"][PUBLISHED[2]])
    for name, image in zip(PUBLISHED[:3], (scalar, call, facade), strict=True):
        r.publish(name, image, record["products"][name]["sha256"])

    frozen = r.source(RECEIPT)
    pin(r, frozen, {"bytes": len(raw), "sha256": sha256(raw).hexdigest()})
    r.publish(PUBLISHED[3], frozen, sha256(raw).hexdigest())
    resources = sorted(({proof_source_path(path) for path in record["source_files"]} - set(paths)) | {RECEIPT})
    # pin_current_kit already retains each full extent and exact frozen prefix.
    # Applying the generic body framing again would duplicate that operation.
    bind_recipe(r, 'proof', root=ROOT)
    assert tuple(r.published) == PUBLISHED
    assert len(r.nodes) <= 8192 and r.next_handle <= 2049
    assert len(r.binary()) <= 1048576
    if capture_proof_sha(record) != proof_sha:
        raise ValueError("ordinary proof SHA changed during recipe authoring")
    return r, paths, resources


def registration(stage, paths, resources, *, normalizer_stage=2):
    """Return rows for the root's single shared-table integration."""
    assert type(stage) is int and stage > normalizer_stage >= 1
    rows = [
        f"stage\t{stage}\tnative-proof-current-source",
        f"need\t{stage}\t0\thia-source-build",
        f"need\t{stage}\t0\tselfhost.image.bin",
        f"need\t{stage}\t{normalizer_stage}\t{NORMALIZER}",
    ]
    rows += [
        f"compile\t{stage}\tproof-{i // 96}\t{Path(path).name}\t"
        + path.removeprefix(BOOT)
        for i, path in enumerate(paths)
    ]
    rows += [
        f"kit\t{stage}\t{FILTER_POLICY}\tnative_filter_packer.hepta",
        f"kit\t{stage}\t{FILTER_POLICY}\t{WIDE_FILTER}",
    ]
    rows += [f"resource\t{stage}\t{path}" for path in resources]
    rows += [f"output\t{stage}\t{name}" for name in PUBLISHED]
    rows += [
        f"framing\t{stage}\t0\tHIAUFP01\tcurrent-native-proof-source-only",
    ]
    return rows


def main():
    recipe, paths, resources = build_recipe()
    target = ROOT / RECIPE
    table = ROOT / BOOT / "release_stage_sources.tsv"
    table_raw = bind_proof_source_table(table.read_bytes())
    target.write_bytes(recipe.binary())
    table.write_bytes(table_raw)
    print(json.dumps({
        "recipe": RECIPE, "bytes": len(recipe.binary()),
        "sha256": sha256(recipe.binary()).hexdigest(),
        "nodes": len(recipe.nodes), "handles": recipe.next_handle - 1,
        "paths": paths, "resources": resources,
        "imports": list(recipe.imports), "published": recipe.published,
        "shared_table_registration_pending_root": True,
    }, indent=2))


if __name__ == "__main__":
    main()
