"""Retain the exact C2 service construction for the explicit u64 compiler.

This successor changes the compiler support declaration, the current bundle's
typed report-profile field and one independently checked reference-core
block-count expectation. Complete prior metadata, bundle and phase-plan
bytes and all sixty-phase checks are recoverable byte for byte. The
original C2 service authors, guarded VM sources, stage topology, input limits
and native qualification budgets remain unchanged. The explicit assembly-input
source is the sole new authority member; its complete inverse recovers the
unchanged 1911-source service authority. This module
performs source preparation; it cannot grant a cold or delivery qualification.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import hia_front_word_c2_service_profile as service
from tools import hia_c2_source_history as prior_history

PROFILE = "inline-read-guarded-word-c2-service-borrowed-u64-v1"
METADATA = "docs/HIA_NATIVE_SELFHOST_METADATA.json"
CATALOG = "docs/HIA_COLD_PLAN_CATALOG.json"
CORE_PLAN = "examples/hia_bootstrap/cold_plans/reference-core.hiacases"
PREVIOUS_METADATA = (139986, "e0f6769b8d3771dbaa1712e7d6b197b60edff74a95d1f4509d8725f672f4b2b9")
CURRENT_METADATA = (141018, "2941b8975de700181ae328bb9073e63e36827931f81eb0b6f543d47230a17edf")
PREVIOUS_CATALOG = (13196, "7d8be609674687883f278882b9ffd949e1b0382d2750c778a3e8f5c32b3d2c7f")
CURRENT_CATALOG = (13196, "4f8b04db9206498cd93062a98c0541f5d5831b253f34fc6ceae274f2ab392071")
PREVIOUS_PLAN = (64761, "c270d00e9486451cec0dcbddaaf2f9839a1818879537d449cefe82c948841125")
CURRENT_PLAN = (64761, "2180a1c89a9fd72afd39916180e576405af998ebde22245fa04f080504a9db9f")
COMPILER = (475486, "d128e3db025798e802847184a95f798b6d9923c5ca5deb601bb35e009e374a6b")
PREVIOUS_PROFILE = "selfhost-core-linux-x86_64-v95-bounded-recursion"
CURRENT_PROFILE = "selfhost-core-linux-x86_64-v96-borrowed-u64-flat"
BUNDLE = service.prior.CURRENT_BUNDLE
PREVIOUS_BUNDLE = (307168, "33ee198adf20b1fdab5d7b6f989c2d7d9f3a05aa8c92374b57aa26ecaf6b9122")
CURRENT_BUNDLE = (307168, "f5310a818bcc6e65568071afa1baba5ec68b444de0f72e0a1b1dc95fdec4cc2d")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable source bytes required")
    return len(raw), sha256(raw).hexdigest()


def _bundle_profile(raw, expected):
    """Read the typed HIAQBT01 field consumed by the native descriptor author."""
    require(type(raw) is bytes and len(raw) == 307168 and raw[:8] == b"HIAQBT01",
            "complete current bundle extent or magic differs")
    require(struct.unpack_from("<4Q", raw, 8) == (1, 59, 60, 907)
            and struct.unpack_from("<2Q", raw, 96) == (len(raw), len(raw)),
            "complete current bundle topology differs")
    value = expected.encode("ascii")
    require(1 <= len(value) <= 95
            and struct.unpack_from("<Q", raw, 56) == (len(value),)
            and raw[160:256] == value.ljust(96, b"\0"),
            "typed current bundle report profile differs")
    return value


def bundle_predecessor(raw):
    """Recover every byte of the existing 59-root recipe before older inverses."""
    require(pin(raw) == CURRENT_BUNDLE, "unreviewed complete u64 bundle recipe")
    _bundle_profile(raw, CURRENT_PROFILE)
    previous = bytearray(raw)
    value = PREVIOUS_PROFILE.encode("ascii")
    struct.pack_into("<Q", previous, 56, len(value))
    previous[160:256] = value.ljust(96, b"\0")
    previous = bytes(previous)
    require(pin(previous) == PREVIOUS_BUNDLE,
            "complete u64 bundle profile inverse differs")
    _bundle_profile(previous, PREVIOUS_PROFILE)
    prior_history.recipe_predecessor(BUNDLE, previous)
    service.prior.inverse_recipe(previous)
    return previous


def compose_recipe(raw):
    """Select only this profile after the complete unchanged C2 composition."""
    previous = service.prior.compose_recipe(raw)
    require(pin(previous) == PREVIOUS_BUNDLE,
            "complete retained 59-root recipe differs")
    _bundle_profile(previous, PREVIOUS_PROFILE)
    current = bytearray(previous)
    value = CURRENT_PROFILE.encode("ascii")
    struct.pack_into("<Q", current, 56, len(value))
    current[160:256] = value.ljust(96, b"\0")
    current = bytes(current)
    require(bundle_predecessor(current) == previous,
            "complete retained bundle inverse/forward differs")
    return current


def bundle_profile_program(previous):
    """Author ordinary HIA that changes the typed data field, never machine code."""
    require(pin(previous) == PREVIOUS_BUNDLE,
            "native profile producer requires the complete retained recipe")
    _bundle_profile(previous, PREVIOUS_PROFILE)
    service.prior.inverse_recipe(previous)
    # The independent roots compile this ordinary bounds-checked HIA program.
    # Its entire 256-byte input header is checked before copying the complete
    # input. Only the declared ASCII profile data is stored over that copy.
    source = ("def change(s:readbuf,o:mutbuf,w:mutbuf) -> u32:\n"
              "    if length(s) != 307168 or length(o) < 307168:\n"
              "        return 4294967295\n")
    for index, value in enumerate(previous[:256]):
        source += (f"    if byte(s,{index}) != {value}:\n"
                   "        return 4294967295\n")
    source += ("    i = 0\n"
               "    while i < 307168:\n"
               "        store(o,i,byte(s,i))\n"
               "        i = i+1\n")
    value = CURRENT_PROFILE.encode("ascii")
    require(len(value) == len(PREVIOUS_PROFILE.encode("ascii")) == 48,
            "native profile producer requires the reviewed equal field extent")
    for index, byte in enumerate(value):
        source += f"    store(o,{160 + index},{byte})\n"
    source += "    return 307168\n"
    from hepta.hia_agent_assembly import render_assembly
    from tools.generate_hia_cold_allocator_witness import document
    return render_assembly(document(source, module="borrowed_u64_bundle_profile")).encode()


def author_bundle_recipe(root, output, bootstrap=None):
    """Produce the physical recipe with fixed independent native seed roots."""
    from tools.hia_native_seed_test_support import NativeSeeds
    root, output = Path(root), Path(output)
    path = root / BUNDLE
    physical = path.read_bytes()
    previous = bundle_predecessor(physical) if pin(physical) == CURRENT_BUNDLE else physical
    require(pin(previous) == PREVIOUS_BUNDLE,
            "native profile producer has an unreviewed recipe input")
    expected = compose_recipe(previous)
    program = bundle_profile_program(previous)
    require(output.is_absolute() and not output.exists()
            and not output.is_relative_to(root),
            "native recipe author requires a new absolute output outside the source")
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    seeds = NativeSeeds(root, bootstrap or root / "native/bootstrap/linux-x86_64/bin",
                        output / "seeds")
    (output / "profile-producer.hepta").write_bytes(program)
    (output / "original-recipe.hiadat").write_bytes(previous)
    flat = seeds.compile(program, "v1")
    (output / "profile-producer.flat").write_bytes(flat)
    packed = seeds.invoke(seeds.output / "hia-seed-filter-pack",
                          b"HIAFLT01" + struct.pack("<Q", len(flat)) + flat)
    executable = output / "profile-producer"
    executable.write_bytes(packed)
    executable.chmod(0o500)
    produced = seeds.invoke(executable, previous)
    seeds.save()
    require(produced == expected and bundle_predecessor(produced) == previous,
            "actual native recipe producer or complete inverse differs")
    require(path.read_bytes() == physical,
            "physical recipe changed during independent native authoring")
    (output / "recipe.hiadat").write_bytes(produced)
    path.write_bytes(produced)
    require(path.read_bytes() == produced,
            "native-produced physical recipe readback differs")
    record = {
        "schema": "hepta.hia.borrowed-u64-native-bundle-profile-author.v1",
        "passed": True, "native_seed_calls": len(seeds.calls),
        "source": str(root), "output": str(output), "recipe_path": BUNDLE,
        "profile_before": PREVIOUS_PROFILE, "profile_after": CURRENT_PROFILE,
        "original_recipe": {"bytes": len(previous), "sha256": sha256(previous).hexdigest()},
        "recipe": {"bytes": len(produced), "sha256": sha256(produced).hexdigest()},
        "producer_source": {"bytes": len(program), "sha256": sha256(program).hexdigest()},
        "producer_flat": {"bytes": len(flat), "sha256": sha256(flat).hexdigest()},
        "producer_executable": {"bytes": len(packed), "sha256": sha256(packed).hexdigest()},
        "target_or_successor_compiler_used": False,
        "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
    }
    (output / "report.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    return record


def metadata_predecessor(raw):
    require(pin(raw) == CURRENT_METADATA, "unreviewed complete u64 metadata")
    current = json.loads(raw)
    previous = deepcopy(current)
    require(previous["profile"] == CURRENT_PROFILE, "u64 compiler profile differs")
    previous["profile"] = PREVIOUS_PROFILE
    del previous["borrowed_u64_flat_entry"]
    del previous["syntax"]["borrowed_u64_flat_module"]
    previous["syntax"]["function_results"] = (
        "zero to six scalar, owned buffer/chain or parameter-bound borrowed values internally; public f0 remains exactly u32")
    rows = previous["native_cold_qualification"]["phase_plan_catalog"]
    require(len(rows) == 60, "complete sixty-phase catalog required")
    matches = [row for row in rows if row["id"] == "reference-core"]
    require(len(matches) == 1 and matches[0]["plan_sha256"] == CURRENT_PLAN[1]
            and matches[0]["node_count"] == 504, "reference-core successor differs")
    matches[0]["plan_sha256"] = PREVIOUS_PLAN[1]
    encoded = (json.dumps(previous, indent=2, sort_keys=True) + "\n").encode()
    require(pin(encoded) == PREVIOUS_METADATA, "complete metadata inverse differs")
    # All prior phase, budget, runtime and declaration controls remain admitted
    # by the unchanged original complete-history reader.
    prior_history.reviewed_phase_catalog(rows, metadata=encoded)
    return encoded


def plan_predecessor(raw):
    require(pin(raw) == CURRENT_PLAN and raw[:8] == b"HIAQPL01", "unreviewed complete reference-core plan")
    require(struct.unpack_from("<3Q", raw, 8) == (504, 0, 0), "reference plan header differs")
    restored = bytearray(raw)
    at = 32
    changed = 0
    for index in range(504):
        require(at + 32 <= len(raw), "reference plan node truncated")
        operation, identity, count, size = struct.unpack_from("<4Q", raw, at)
        at += 32
        require(count <= 128 and at + count * 8 + size <= len(raw), "reference plan node extent differs")
        args = struct.unpack_from("<" + "Q" * count, raw, at)
        if index == 498:
            require((operation, identity, args, size) == (7, 0, (20, 16, 8, 1516, (1 << 64) - 1), 0),
                    "reference compiler structure assertion differs")
            struct.pack_into("<Q", restored, at + 3 * 8, 1514)
            changed += 1
        at += count * 8 + size
    previous = bytes(restored)
    require(at == len(raw) and changed == 1 and pin(previous) == PREVIOUS_PLAN,
            "complete one-assertion plan inverse differs")
    return previous


def checked_sources(root=ROOT):
    root = Path(root)
    current_metadata = (root / METADATA).read_bytes()
    previous_metadata = metadata_predecessor(current_metadata)
    current = json.loads(current_metadata)
    bundle = (root / BUNDLE).read_bytes()
    bundle_predecessor(bundle)
    _bundle_profile(bundle, current["profile"])
    catalog_raw = (root / CATALOG).read_bytes()
    require(pin(catalog_raw) == CURRENT_CATALOG, "unreviewed complete u64 phase catalog")
    catalog = json.loads(catalog_raw)
    require(catalog == current["native_cold_qualification"]["phase_plan_catalog"],
            "metadata and physical phase catalog differ")
    old_catalog = deepcopy(catalog)
    next(row for row in old_catalog if row["id"] == "reference-core")["plan_sha256"] = PREVIOUS_PLAN[1]
    require(old_catalog == json.loads(previous_metadata)["native_cold_qualification"]["phase_plan_catalog"],
            "physical catalog predecessor differs from complete metadata")
    require(pin((json.dumps(old_catalog, indent=2) + "\n").encode()) == PREVIOUS_CATALOG,
            "complete physical catalog inverse differs")
    raw = (root / CORE_PLAN).read_bytes()
    plan_predecessor(raw)
    source = (root / "examples/hia_bootstrap/selfhost.hepta").read_bytes()
    require(pin(source) == COMPILER, "complete u64 compiler source differs")
    from tools.generate_hia_cold_source_phase_plans import compiler_structure
    structure = compiler_structure(source)
    require(structure["blocks"] == 1516, "checked compiler has a different block count")
    for row in catalog:
        path = "examples/hia_bootstrap/cold_plans/" + row["id"] + ".hiacases"
        body = (root / path).read_bytes()
        require(len(body) >= 32 and body[:8] == b"HIAQPL01"
                and struct.unpack_from("<3Q", body, 8) == (row["node_count"], 0, 0)
                and sha256(body).hexdigest() == row["plan_sha256"],
                "complete current source phase differs: " + row["id"])
    return catalog


class CurrentHistory:
    """Admit only the exact metadata, profile field and one-word phase successor."""
    def __getattr__(self, name):
        return getattr(prior_history, name)

    def reviewed_recipe_nodes(self, name, physical, *, root=ROOT):
        retained = bundle_predecessor(physical) if name == BUNDLE else physical
        prior_history.recipe_predecessor(name, retained)
        catalog = checked_sources(root)
        roots = prior_history.RECIPE_IDENTITIES[name][0]
        for index, row in enumerate(catalog):
            at = 256 + (roots + index) * 384
            name_size = struct.unpack_from("<Q", physical, at + 168)[0]
            path_size = struct.unpack_from("<Q", physical, at + 176)[0]
            path = "examples/hia_bootstrap/cold_plans/" + row["id"] + ".hiacases"
            require(physical[at:at + name_size] == row["id"].encode("ascii")
                    and physical[at + 256:at + 256 + path_size] == path.encode("ascii")
                    and struct.unpack_from("<Q", physical, at + 104)[0] == row["node_count"],
                    "retained C2 recipe phase binding differs: " + row["id"])
        return prior_history.CURRENT_QUALIFICATION_NODES


def graph(root=ROOT, *, entry=True):
    checked_sources(root)
    selected = service.retained_function(service.prior, "graph", service.PRIOR_PROFILE_PIN,
                                         {"history": CurrentHistory(), "compose_recipe": compose_recipe})
    return selected(root, entry=entry, current=True)


EXPLICIT_SOURCE_INPUT = "examples/hia_bootstrap/core_cli/source_input.hepta"
EXPLICIT_SOURCE_AUTHORITY_PIN = (115203, "abd770906747327917747b7076bd78a25341808edea3b07de7b45d3b35ce6709")


def source_authority_predecessor(raw):
    """Recover the whole service authority from exactly one reviewed input addition."""
    require(pin(raw) == EXPLICIT_SOURCE_AUTHORITY_PIN,
            "unreviewed complete explicit-source authority")
    value = json.loads(raw)
    paths = value["paths"]
    require(type(value) is dict and set(value) == {"schema", "paths"}
            and value["schema"] == "hepta.hia.native-source-authority.v1"
            and type(paths) is list and len(paths) == 1912
            and all(type(path) is str for path in paths)
            and paths == sorted(set(paths))
            and paths.count(EXPLICIT_SOURCE_INPUT) == 1
            and service.encoded(value) == raw,
            "explicit-source authority canonical domain differs")
    previous = service.encoded(dict(value, paths=[path for path in paths
                                                if path != EXPLICIT_SOURCE_INPUT]))
    require(pin(previous) == service.AUTHORITY_PIN
            and service.compose_authority(previous) == previous,
            "complete service source authority inverse differs")
    replay = service.encoded(dict(json.loads(previous),
                                  paths=sorted([*json.loads(previous)["paths"], EXPLICIT_SOURCE_INPUT])))
    require(replay == raw, "complete explicit-source authority forward replay differs")
    return previous


def compose_source_authority(raw):
    """Keep the original service author intact and append one source, never a root."""
    if pin(raw) == EXPLICIT_SOURCE_AUTHORITY_PIN:
        source_authority_predecessor(raw)
        return raw
    previous = service.compose_authority(raw)
    value = json.loads(previous)
    require(EXPLICIT_SOURCE_INPUT not in value["paths"],
            "explicit source input already belongs to predecessor")
    current = service.encoded(dict(value, paths=sorted([*value["paths"], EXPLICIT_SOURCE_INPUT])))
    require(source_authority_predecessor(current) == previous,
            "complete explicit-source authority composition differs")
    return current


def generate(root=ROOT, entry=True):
    selected = service.retained_function(service.prior, "generate", service.PRIOR_PROFILE_PIN,
        {"compose_authority": compose_source_authority, "PROFILE": PROFILE, "graph": graph})
    return selected(root, entry=entry)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--author-bundle-recipe", type=Path,
                        help="New evidence directory for actual independent-seed HIA recipe authoring")
    parser.add_argument("--bootstrap", type=Path,
                        help="Directory containing the four fixed original computational seed roots")
    args = parser.parse_args()
    root = args.source.resolve(strict=True)
    if args.author_bundle_recipe is not None:
        require(not args.write, "native bundle authoring and graph writing are separate operations")
        result = author_bundle_recipe(root, args.author_bundle_recipe, args.bootstrap)
        print(json.dumps(result, sort_keys=True))
        return
    require(args.bootstrap is None, "bootstrap selection is only for native bundle authoring")
    if args.write:
        result = generate(root)
        print(json.dumps({"profile": PROFILE, "stages": len(result["stages"]),
                          "maximum_stage_imports": result["maximum_stage_imports"],
                          "whole_cold_qualified": False}, sort_keys=True))
    else:
        build = graph(root)
        for stage in build.stages:
            path = root / build.plan_prefix / (f"{stage.index:02d}-{stage.name}.hiacases")
            require(path.read_bytes() == stage.p.pack(), "retained current construction plan differs: " + str(path))
        print(json.dumps({"profile": PROFILE, "stages": len(build.stages),
                          "mode": "checked", "whole_cold_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
