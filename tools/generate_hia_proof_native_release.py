"""Declare the current-source native proof products as an HIASTD01 DAG.

This development author writes checked data. The installed release owner alone
executes that data: source capture, double compilation, kit construction, packing,
hash checks, and publication remain native HIA operations. Stage 2 supplies the
single current normalizer product. No previously built proof executable is a
source input, and the stage-12 evaluator is not republished here.
"""
from hashlib import sha256
from pathlib import Path, PurePosixPath
import json
import os
import re
import stat
import struct

from tools.generate_hia_native_controller_release import (
    BOOT, FILTER_POLICY, WIDE_FILTER, ControllerRecipe, current_source_compiler,
)

ROOT = Path(__file__).resolve().parents[1]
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


def relative_data_path(value):
    if type(value) is not str:
        raise ValueError("proof data path must be a canonical relative path")
    path = PurePosixPath(value)
    if (path.is_absolute() or str(path) != value or not path.parts
            or any(part in ("", ".", "..") for part in path.parts)
            or "\\" in value or "\x00" in value):
        raise ValueError("proof data path must be a canonical relative path")
    return path


def declaration(*, root=None, receipt=None):
    root = Path(ROOT if root is None else root).resolve(strict=True)
    receipt = RECEIPT if receipt is None else receipt
    relative = relative_data_path(receipt)
    chain = [root.joinpath(*relative.parts[:i]) for i in range(1, len(relative.parts) + 1)]
    if any(path.is_symlink() for path in chain):
        raise ValueError("proof declaration has a symlink component")
    path = root / relative
    before = path.lstat()
    fields = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
              "st_size", "st_mtime_ns", "st_ctime_ns")
    identity = tuple(getattr(before, name) for name in fields)
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > 1048576:
        raise ValueError("proof declaration must be a bounded single-link regular file")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        if tuple(getattr(os.fstat(stream.fileno()), name) for name in fields) != identity:
            raise ValueError("proof declaration changed while opening")
        raw = stream.read(1048577)
        if (len(raw) != before.st_size
                or tuple(getattr(os.fstat(stream.fileno()), name) for name in fields) != identity
                or tuple(getattr(path.lstat(), name) for name in fields) != identity
                or any(part.is_symlink() for part in chain)):
            raise ValueError("proof declaration changed during capture")
    record = json.loads(raw)
    assert record["schema"] == "hepta.hia.current-proof-native-release.v1"
    assert record["component_qualified"] is True
    assert record["current_source_native_construction"] is True
    assert record["native_filter_construction_passed"] is True
    assert record["original_assertions_domains_timeouts_unchanged"] is True
    groups = record["original_groups"]
    assert len(groups) == len(ORIGINAL_GROUPS)
    assert tuple(row["script"] for row in groups) == ORIGINAL_GROUPS
    assert [row["index"] for row in groups] == list(range(len(ORIGINAL_GROUPS)))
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


def source_snapshot(record, root):
    """Admit all original source pins before authoring or replacing any recipe.

    This checks current physical inputs. It never updates a historical pin or
    treats matching source bytes as a fresh native qualification.
    """
    sources = record.get("source_files")
    modules = record.get("modules")
    if (type(sources) is not dict or len(sources) != 40
            or type(modules) is not list or len(modules) != 37):
        raise ValueError("proof declaration must retain all 40 sources and 37 modules")
    if any(type(name) is not str for name in sources):
        raise ValueError("proof source path must be a canonical relative path")
    names = [row.get("path") for row in modules if type(row) is dict]
    if (len(names) != 37 or any(type(name) is not str for name in names)
            or len(set(names)) != 37):
        raise ValueError("proof declaration module domain differs")
    for row in modules:
        if row["path"] not in sources or row.get("source") != sources[row["path"]]:
            raise ValueError("proof module source differs from its complete source map")
    root = Path(root).resolve(strict=True)
    fields = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
              "st_size", "st_mtime_ns", "st_ctime_ns")
    result = {}
    for name, wanted in sorted(sources.items()):
        if type(name) is not str:
            raise ValueError("proof source path must be a canonical relative path")
        relative = PurePosixPath(name)
        if (relative.is_absolute() or str(relative) != name
                or any(part in ("", ".", "..") for part in relative.parts)
                or "\\" in name or "\x00" in name):
            raise ValueError("proof source path must be a canonical relative path: " + name)
        if (type(wanted) is not dict or set(wanted) != {"bytes", "sha256"}
                or type(wanted["bytes"]) is not int or not 0 <= wanted["bytes"] <= 67108864
                or type(wanted["sha256"]) is not str
                or re.fullmatch("[0-9a-f]{64}", wanted["sha256"]) is None):
            raise ValueError("invalid complete proof source pin: " + name)
        path = root / name
        chain = [root.joinpath(*relative.parts[:i]) for i in range(1, len(relative.parts) + 1)]
        if any(part.is_symlink() for part in chain):
            raise ValueError("proof source has a symlink component: " + name)
        try:
            before = path.lstat()
            if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                    or before.st_size > 67108864):
                raise ValueError("proof source is not a bounded single-link regular file: " + name)
            identity = tuple(getattr(before, field) for field in fields)
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
            with os.fdopen(fd, "rb") as stream:
                if tuple(getattr(os.fstat(stream.fileno()), field) for field in fields) != identity:
                    raise ValueError("proof source changed while opening: " + name)
                raw = stream.read(67108865)
                if len(raw) > 67108864:
                    raise ValueError("proof source exceeded its capture bound: " + name)
                if tuple(getattr(os.fstat(stream.fileno()), field) for field in fields) != identity:
                    raise ValueError("proof source changed while reading: " + name)
            after = path.lstat()
            if (tuple(getattr(after, field) for field in fields) != identity
                    or any(part.is_symlink() for part in chain)):
                raise ValueError("proof source changed during capture: " + name)
        except OSError as exc:
            raise ValueError("proof source cannot be captured: " + name) from exc
        actual = {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
        if actual != wanted:
            raise ValueError("proof source pin differs: " + name
                             + "; expected " + json.dumps(wanted, sort_keys=True)
                             + "; actual " + json.dumps(actual, sort_keys=True))
        result[name] = {"pin": actual, "identity": identity}
    return result



def retain_kit_image_checks(recipe, bindings):
    """Reproduce the kit-body views retained by commit 0e7100870ffc.

    A native kit view includes its 64-byte metadata suffix. The frozen kit pins
    identify only the executable body. Preserve the original handles and checks,
    add the complete view length check, and direct those body checks at a slice.
    This runs after authoring all ordinary nodes so the retained handle numbers
    and the entire existing recipe remain reproducible.
    """
    for view, wanted in bindings:
        length = recipe.lengths.get(view)
        digest = recipe.digests.get(view)
        size_literal = recipe.constants.get(struct.pack("<Q", wanted["bytes"]))
        hash_literal = recipe.constants.get(bytes.fromhex(wanted["sha256"]))
        expected = [
            (17, length, (view,), b""),
            (12, size_literal, (), struct.pack("<Q", wanted["bytes"])),
            (8, 0, (length, size_literal), b""),
            (13, digest, (view,), b""),
            (12, hash_literal, (), bytes.fromhex(wanted["sha256"])),
            (8, 0, (digest, hash_literal), b""),
        ]
        starts = [at for at, node in enumerate(recipe.nodes) if node == expected[0]]
        if (not all(type(handle) is int and handle > 0
                    for handle in (length, digest, size_literal, hash_literal))
                or len(starts) != 1
                or recipe.nodes[starts[0]:starts[0] + 6] != expected):
            raise ValueError("retained proof kit body checks differ")
        at = starts[0]
        end = len(recipe.nodes)
        extent = recipe.node(17, (view,))
        total_size = recipe.node(12, payload=struct.pack("<Q", wanted["bytes"] + 64))
        recipe.node(8, (extent, total_size))
        body = recipe.node(15, (view, 0, wanted["bytes"]))
        prefix = recipe.nodes[end:]
        del recipe.nodes[end:]
        expected[0] = (17, length, (body,), b"")
        expected[3] = (13, digest, (body,), b"")
        recipe.nodes[at:at + 6] = [*prefix, *expected]
        recipe.lengths[view] = extent
        recipe.lengths[body] = length
        del recipe.digests[view]
        recipe.digests[body] = digest
        recipe.constants[struct.pack("<Q", wanted["bytes"] + 64)] = total_size


def build_recipe(*, root=None, receipt=None):
    root = Path(ROOT if root is None else root).resolve(strict=True)
    receipt = RECEIPT if receipt is None else receipt
    relative_data_path(receipt)
    raw, record = declaration(root=root, receipt=receipt)
    compiler_pin = current_source_compiler(record["compiler"])
    before_sources = source_snapshot(record, root)
    modules = record["modules"]
    paths = sorted(row["path"] for row in modules)
    assert len(paths) == len(set(paths))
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
    assert required <= set(paths)

    r = ControllerRecipe()
    r.compile_exact(paths)
    pin(r, r.import_product("hia-source-build"), compiler_pin)
    for row in modules:
        assert row["two_compile_identical"] is True
        pin(r, r.source_views[row["path"]], row["source"])
        pin(r, r.compiled[row["path"]], row["flat"])
    for path, source_pin in sorted(record["source_files"].items()):
        pin(r, r.source(path), source_pin)

    r.small_builder = r.checked_kit("native_filter_packer.hepta")
    r.wide_builder = r.checked_kit(WIDE_FILTER)
    kit_bindings = (
        (r.small_builder, record["kits"]["small"]),
        (r.wide_builder, record["kits"]["wide"]),
    )
    for view, wanted in kit_bindings:
        pin(r, view, wanted)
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
        return r.compiled[BOOT + name + ".hepta"]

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

    frozen = r.source(receipt)
    pin(r, frozen, {"bytes": len(raw), "sha256": sha256(raw).hexdigest()})
    r.publish(PUBLISHED[3], frozen, sha256(raw).hexdigest())
    resources = sorted((set(record["source_files"]) - set(paths)) | {receipt})
    assert tuple(r.published) == PUBLISHED
    retain_kit_image_checks(r, kit_bindings)
    assert len(r.nodes) <= 8192 and r.next_handle <= 2049
    assert len(r.binary()) <= 1048576
    if source_snapshot(record, root) != before_sources:
        raise ValueError("proof source identities changed during recipe authoring")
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


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--declaration", default=RECEIPT)
    parser.add_argument("--output", default=RECIPE)
    args = parser.parse_args([] if argv is None else argv)
    relative_data_path(args.declaration)
    relative_data_path(args.output)
    if args.declaration != RECEIPT and args.output == RECIPE:
        raise ValueError("a separate proof declaration requires a separate recipe output")
    root = args.source.resolve(strict=True)
    recipe, paths, resources = build_recipe(root=root, receipt=args.declaration)
    target = root / args.output
    if args.output == RECIPE:
        target.write_bytes(recipe.binary())
    else:
        if target.parent.resolve(strict=True) != target.parent or target.is_symlink():
            raise ValueError("proof recipe output has a symlink component")
        with target.open("xb") as stream:
            stream.write(recipe.binary())
    print(json.dumps({
        "recipe": args.output, "bytes": len(recipe.binary()),
        "sha256": sha256(recipe.binary()).hexdigest(),
        "nodes": len(recipe.nodes), "handles": recipe.next_handle - 1,
        "paths": paths, "resources": resources,
        "imports": list(recipe.imports), "published": recipe.published,
        "shared_table_registration_pending_root": True,
    }, indent=2))


if __name__ == "__main__":
    import sys
    main(sys.argv[1:])
