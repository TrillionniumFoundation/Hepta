"""Retain the exact C2 service construction for the explicit u64 compiler.

This successor changes the compiler support declaration and one independently
checked reference-core block-count expectation. The complete prior metadata,
phase plan and all sixty-phase checks are recoverable byte for byte. The
original C2 service authors, guarded VM sources, authority, stage topology,
input limits and native qualification budgets remain unchanged. This module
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


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable source bytes required")
    return len(raw), sha256(raw).hexdigest()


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
    """Only the precisely reviewed metadata/one-word phase successor differs."""
    def __getattr__(self, name):
        return getattr(prior_history, name)

    def reviewed_recipe_nodes(self, name, physical, *, root=ROOT):
        prior_history.recipe_predecessor(name, physical)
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
                                         {"history": CurrentHistory()})
    return selected(root, entry=entry, current=True)


def generate(root=ROOT, entry=True):
    selected = service.retained_function(service.prior, "generate", service.PRIOR_PROFILE_PIN,
        {"compose_authority": service.compose_authority, "PROFILE": PROFILE, "graph": graph})
    return selected(root, entry=entry)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    root = args.source.resolve(strict=True)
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
