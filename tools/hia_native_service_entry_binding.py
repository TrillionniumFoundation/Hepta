"""Bind the complete service-entry DAG to its actually constructed HIA sources.

The historical construction record and all earlier binding authors remain
immutable. This finite successor changes twelve identity literals, one complete
ELF prefix, and one body slice extent. The HIA release owner still performs every
original capture, both compilations, all comparisons and all five publications.
This development author grants neither whole-release nor installation admission.
"""
from __future__ import annotations

import argparse
from hashlib import sha256, sha1
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import hia_native_generation_catalog_binding as prior

builder = prior.prior.prior
toolchain = builder.prior
require, pin = builder.require, builder.pin
BOOT = toolchain.BOOT
STAGE = "service_slot_lease_entry"
PROFILE_PATH = "docs/HIA_NATIVE_SERVICE_ENTRY_BINDING_V1.json"
PROFILE_SHA256 = "552382673a65c6c9dcd279d5130052cb996a86f04f902e7be121c8025743613b"
HISTORY_PATH = "docs/HIA_NATIVE_SERVICE_SLOT_LEASE_ENTRY_RELEASE_BUILD.json"
HISTORY_PIN = {"bytes": 29427,
    "sha256": "d240816e92ddbbf58cb6981d79ae595f5c769a6c6931f65a4275a74b5ada4ef7"}
LEGACY_FILES = {
    "docs/HIA_NATIVE_GENERATION_CATALOG_BINDING_V1.json": {"bytes": 16303,
        "sha256": "05285b097d42c53d812a71e158fa2b14602b432747735554d5e2442a97a8c513"},
    "tools/hia_native_generation_catalog_binding.py": {"bytes": 14126,
        "sha256": "6793f72ba433cf1c5f80205fb7e4380e377754b43227372fa3f1d2773cce561f"},
    "tests/test_hia_native_generation_catalog_binding.py": {"bytes": 13588,
        "sha256": "1546c1d18cf1c381f62a9df05bd5502139f1bac4a2ad43375dec410286c8b54c"},
}
SOURCE_ROLES = {
    "capsule": ("service_slot_lease_capsule", 2),
    "checker": ("service_slot_lease_capsule_check", 3),
    "binder": ("service_slot_lease_install_bind", 7),
}
PRODUCT_HANDLES = {
    "hia-service-slot-lease-launcher": 198,
    "hia-service-slot-lease-install-bind": 216,
    "hia-service-slot-lease-capsule-check": 232,
    "hia-service-slot-lease-entry-pack": 241,
}
ROLE_HANDLES = {
    "capsule_source": 6, "capsule_flat": 18,
    "checker_source": 7, "checker_flat": 19,
    "binder_source": 11, "binder_flat": 23,
    "launcher_product": 198, "binder_product": 216, "checker_product": 232,
}


SOURCE_COMMIT = "7d9b8e7a6f9ed02e42623d61a35799eb76c8198d"
SOURCE_BLOBS = {
    BOOT+"service_slot_lease_capsule.hepta": "efb76f9cdbc076c579ab1af24e9e01d0473d8be6",
    BOOT+"service_slot_lease_capsule_check.hepta": "a3f42e9f87bb503729df078bc7665068708e47b0",
    BOOT+"service_slot_lease_install_bind.hepta": "4e180a2a4ff5277b789a1cf88c458257bc02284a",
}


def _git_blob(raw):
    return sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()


def _source_rewrite(raw, record, *, inverse=False):
    require(type(raw) is bytes and type(inverse) is bool,
            "complete immutable HIA source required")
    source, target = ("current", "previous") if inverse else ("previous", "current")
    require(pin(raw) == record[source], "complete HIA source input differs")
    result, at = bytearray(), 0
    require(record["hunks"], "complete finite source edit inventory required")
    for hunk in record["hunks"]:
        old_offset, new_offset = hunk["before_offset"], hunk["after_offset"]
        old, new = bytes.fromhex(hunk["before_hex"]), bytes.fromhex(hunk["after_hex"])
        require(type(old_offset) is int and type(new_offset) is int
                and old != new and (old or new), "invalid finite HIA source edit")
        offset, target_offset, present, replacement = (
            (new_offset, old_offset, new, old) if inverse else
            (old_offset, new_offset, old, new))
        require(at <= offset <= len(raw) and len(present) <= len(raw)-offset
                and raw[offset:offset+len(present)] == present,
                "complete original HIA source edit does not match")
        result += raw[at:offset]
        require(len(result) == target_offset, "HIA source edit order or output offset differs")
        result += replacement
        at = offset+len(present)
    result += raw[at:]
    result = bytes(result)
    require(pin(result) == record[target], "complete transformed HIA source differs")
    return result


def original_source(raw, path, *, profile):
    require(path in SOURCE_BLOBS and set(profile["source_transitions"]) == set(SOURCE_BLOBS),
            "source outside the exact three-source entry relation")
    record = profile["source_transitions"][path]
    require(record["original_commit"] == SOURCE_COMMIT
            and record["original_blob"] == SOURCE_BLOBS[path]
            and record["current"] == profile["source_files"][path]
            and type(raw) is bytes and pin(raw) == record["current"]
            and _git_blob(raw) == record["current_blob"],
            "complete current/original HIA source identity differs")
    previous = _source_rewrite(raw, record, inverse=True)
    require(_git_blob(previous) == SOURCE_BLOBS[path]
            and _source_rewrite(previous, record) == raw,
            "complete original HIA Git object or forward replay differs")
    return previous


def history(root=ROOT):
    raw = (Path(root)/HISTORY_PATH).read_bytes()
    require(pin(raw) == HISTORY_PIN, "complete historical entry construction changed")
    return json.loads(raw)


def product_layout(old, compiled):
    """Derive only ELF extents and the original rel32 sites from actual bodies."""
    layout = old["layout"]
    prefix = bytearray.fromhex(layout["prefix_hex"])
    require(len(prefix) == layout["prefix_bytes"] and len(prefix) >= 112
            and prefix[:4] == b"\x7fELF", "complete historical ELF prefix differs")
    paths = old["body_paths"]
    require(paths == [body["path"] for body in layout["bodies"]]
            and len(paths) == len(layout["actual_rel32_holes"]),
            "complete historical native body inventory differs")
    size = len(prefix) + sum(compiled[path]["bytes"] for path in paths)
    struct.pack_into("<2Q", prefix, 96, size, size)
    at, bodies = len(prefix), []
    for path, site, original in zip(paths, layout["actual_rel32_holes"],
                                    layout["bodies"], strict=True):
        require(0 < site < len(prefix)-3 and prefix[site-1] in (0xe8, 0xe9),
                "historical rel32 site does not identify a call/jump")
        require(struct.unpack_from("<i", bytes.fromhex(layout["prefix_hex"]), site)[0]
                == original["offset"]-site-4, "historical rel32 target differs")
        struct.pack_into("<i", prefix, site, at-site-4)
        bodies.append({"path": path, "offset": at, **compiled[path]})
        at += compiled[path]["bytes"]
    return {"prefix_hex": bytes(prefix).hex(), "prefix_bytes": len(prefix),
            "bodies": bodies, "rel32_holes": layout["actual_rel32_holes"]}


def load_profile(root=ROOT):
    root = Path(root)
    prior.load_profile(root)
    for relative, expected in LEGACY_FILES.items():
        require(pin((root/relative).read_bytes()) == expected,
                "complete prior catalog author, profile or controls changed: "+relative)
    raw = (root/PROFILE_PATH).read_bytes()
    require(sha256(raw).hexdigest() == PROFILE_SHA256,
            "unreviewed complete service-entry binding profile")
    profile = json.loads(raw)
    require(profile["schema"] == "hepta.hia.native-service-entry-binding.v1"
            and profile["stage"] == STAGE and profile["legacy_files"] == LEGACY_FILES
            and profile["component_constructed"] is True
            and all(profile[key] is False for key in (
                "whole_release_qualified", "same_installation_qualified",
                "native_protocol_changed", "budgets_changed")),
            "service-entry finite scope differs")
    old = history(root)
    require(profile["historical_record"] == {"path": HISTORY_PATH, **HISTORY_PIN},
            "entry historical record identity differs")
    sources, compiled, products = (profile[key] for key in (
        "source_files", "compiled", "products"))
    require(set(sources) == set(old["source_files"]) and len(sources) == 14
            and set(compiled) == set(old["compiled"]) and len(compiled) == 12
            and set(products) == {row["name"] for row in old["products"]},
            "complete service-entry source/compiled/product closure differs")
    changed = {BOOT+stem+".hepta" for stem, _ in SOURCE_ROLES.values()}
    tc = toolchain.load_profile(root)
    for relative, expected in sources.items():
        require(pin((root/relative).read_bytes()) == expected,
                "actual complete entry source differs: "+relative)
        if relative == toolchain.SELFHOST:
            require(expected == tc["current"]["selfhost_source"],
                    "entry source compiler differs from the retained V3 relation")
        elif relative not in changed:
            require(expected == old["source_files"][relative],
                    "unrelated entry source changed")
    require(set(profile["source_transitions"]) == changed, "complete original HIA source domain differs")
    for relative in changed:
        restored = original_source((root/relative).read_bytes(), relative, profile=profile)
        require(pin(restored) == old["source_files"][relative],
                "complete original HIA source differs from historical construction")
    for relative, expected in compiled.items():
        if relative == toolchain.SELFHOST:
            require(expected == tc["current"]["selfhost_flat"],
                    "entry compiler image differs from the retained V3 relation")
        elif relative not in changed:
            require(expected == old["compiled"][relative],
                    "unrelated compiled entry source changed")
    construction = profile["construction"]
    require(construction["source_builder"] == builder.CURRENT
            and construction["compiler"] == tc["current"]["selfhost_flat"]
            and profile["small_kit"]["executable"] == tc["current"]["small_body"],
            "entry construction does not bind the actual retained native tools")
    require(len(construction["calls"]) == 11 and all(
        call["returncode"] == 0 and call["stderr"] == pin(b"")
        for call in construction["calls"]), "complete actual construction observations differ")
    native_packers = {}
    for row in old["products"]:
        if row["kind"] == "custom_pack":
            native_packers[row["name"]] = row["native_packer"]
        if row["kind"] == "raw_flat":
            require(products[row["name"]] == compiled[row["body_paths"][0]],
                    "raw entry publication differs from its complete compiled body")
        else:
            layout = product_layout(row, compiled)
            require(products[row["name"]]["bytes"] == layout["prefix_bytes"] +
                    sum(body["bytes"] for body in layout["bodies"]),
                    "complete product extent does not cover every native body")
    require(profile["native_packers"] == native_packers,
            "original complete native packers changed")
    graph = profile["graph"]
    require(graph["previous"] == tc["graphs"][STAGE]["current"]
            and graph["nodes"] == 371 and graph["published"] == 5
            and len(graph["identity_bindings"]) == 18
            and len(graph["prefix_bindings"]) == 4
            and len(graph["body_bindings"]) == 5
            and len(graph["edits"]) == 14 and graph["comparison_sites"] == 21,
            "complete service-entry graph relation differs")
    return profile


def _source_role(definitions, subject, role):
    base, kind = role.rsplit("_", 1)
    stem, ordinal = SOURCE_ROLES[base]
    path = BOOT+stem+".hepta"
    require(subject["kind"] == kind and subject["path"] == path
            and subject["ordinal"] == ordinal, "entry source/image identity role differs")
    parent = 3 if kind == "flat" else 2
    require(subject["operation"] == 4 and tuple(subject["args"]) ==
            (parent, ordinal, int(kind == "flat")), "entry source/image selector differs")
    if kind == "flat":
        require(definitions[3][1:] == (2, (2,), b""),
                "entry image no longer comes from its original compilation")
    _, operation, args, payload = definitions[2]
    require(operation == 1 and args == (int.from_bytes(b"HIANAM01", "little"),),
            "entry source no longer comes from the original named capture")
    names = toolchain._capture_names(payload)
    require(len(names) == 12 and names[ordinal] == ("unit-"+str(ordinal)+".hepta", path),
            "entry selector names another captured source")


def rewrite(raw, profile, old, *, inverse=False):
    """Typed exact relation; whole before/after authentication is additional."""
    require(type(raw) is bytes and type(inverse) is bool, "immutable complete entry graph required")
    record = profile["graph"]
    published, nodes = toolchain.parse_graph(raw)
    require(toolchain.encode_graph(published, nodes) == raw, "noncanonical entry graph")
    require(published == 5 == record["published"] and len(nodes) == 371 == record["nodes"],
            "original entry graph inventory differs")
    definitions, users = {}, {}
    for index, (operation, handle, args, payload) in enumerate(nodes):
        for reference in builder._operands(operation, args):
            if reference:
                require(reference in definitions, "undefined or forward entry handle")
                users.setdefault(reference, []).append(index)
        if handle:
            require(handle not in definitions, "duplicate entry handle")
            definitions[handle] = (index, operation, args, payload)
    subjects = record["subjects"]
    require(set(subjects) == set(ROLE_HANDLES), "complete entry identity role inventory differs")
    old_products = {row["name"]: row for row in old["products"]}
    for role, subject in subjects.items():
        handle = subject["handle"]
        require(handle == ROLE_HANDLES[role] and definitions.get(handle) == (
            subject["producer_node"], subject["operation"], tuple(subject["args"]),
            bytes.fromhex(subject["payload_hex"])), "entry identity producer differs")
        if subject["kind"] in ("source", "flat"):
            _source_role(definitions, subject, role)
            section = "source_files" if subject["kind"] == "source" else "compiled"
            path = subject["path"]
            before, after = old[section][path], profile[section][path]
        else:
            name = subject["name"]
            require(subject["kind"] == "product" and PRODUCT_HANDLES.get(name) == handle,
                    "entry product selects another native result")
            before, after = old_products[name]["product"], profile["products"][name]
        require(subject["previous"] == before and subject["current"] == after,
                "entry subject identity differs from its complete source/product")
    result, edits, seen = list(nodes), [], set()
    comparisons = 0
    for binding in record["identity_bindings"]:
        index, literal, role, field = (binding[key] for key in ("node", "handle", "role", "field"))
        require(role in subjects and field in ("sha256", "bytes") and (role, field) not in seen,
                "duplicate or unknown entry identity")
        subject = subjects[role]
        require(binding["subject"] == subject["handle"], "entry identity selects another object")
        before, after = (subject[side][field] for side in ("previous", "current"))
        old_bytes = bytes.fromhex(before) if field == "sha256" else struct.pack("<Q", before)
        new_bytes = bytes.fromhex(after) if field == "sha256" else struct.pack("<Q", after)
        require(binding["before_hex"] == old_bytes.hex()
                and binding["after_hex"] == new_bytes.hex()
                and binding["changed"] is (old_bytes != new_bytes),
                "entry identity does not cover the actual complete transition")
        present, replacement = (new_bytes, old_bytes) if inverse else (old_bytes, new_bytes)
        require(definitions.get(literal) == (index, 12, (), present), "entry identity literal differs")
        consumers = users.get(literal, [])
        require(consumers and consumers == binding["consumers"],
                "entry identity has a missing, extra or non-comparison consumer")
        for consumer in consumers:
            operation, handle, args, payload = nodes[consumer]
            require(handle == 0 and index < consumer, "entry comparison order differs")
            if operation == 8:
                require(payload == b"" and len(args) == 2 and args.count(literal) == 1,
                        "original entry byte comparison required")
                other = args[1-args.index(literal)]
                require(definitions[other][1:] == (
                    13 if field == "sha256" else 17, (subject["handle"],), b""),
                    "entry digest/extent comparison identifies another object")
            elif operation == 7:
                require(subject["kind"] == "product" and field == "sha256"
                        and args == (subject["handle"], literal)
                        and payload.decode("ascii") == subject["name"],
                        "only the original publication may consume its own digest")
            else:
                raise ValueError("entry identity has a non-comparison consumer")
        if old_bytes != new_bytes:
            result[index] = (12, literal, (), replacement)
            edits.append({"node": index, "operation": 12, "role": role, "field": field,
                          "before_hex": old_bytes.hex(), "after_hex": new_bytes.hex()})
        seen.add((role, field))
        comparisons += len(consumers)
    require(seen == {(role, field) for role in subjects for field in ("sha256", "bytes")}
            and comparisons == 21 == record["comparison_sites"],
            "complete entry identity/comparison inventory differs")
    seen_prefix, seen_body = set(), set()
    for binding in record["prefix_bindings"]:
        name, handle = binding["name"], binding["subject"]
        require(name not in seen_prefix and PRODUCT_HANDLES.get(name) == handle,
                "duplicate or unknown complete entry prefix")
        previous = old_products[name]["layout"]
        current = product_layout(old_products[name], profile["compiled"])
        old_bytes, new_bytes = (bytes.fromhex(layout["prefix_hex"]) for layout in (previous, current))
        present, replacement = (new_bytes, old_bytes) if inverse else (old_bytes, new_bytes)
        index, literal = binding["node"], binding["handle"]
        require(binding["changed"] is (old_bytes != new_bytes)
                and definitions.get(literal) == (index, 12, (), present),
                "complete entry prefix literal differs")
        require(definitions.get(binding["view"]) == (
            binding["view_node"], 15, (handle, 0, len(present)), b""),
            "complete entry prefix slice differs")
        consumers = users.get(literal, [])
        require(len(consumers) == 1 and consumers == binding["consumers"]
                and nodes[consumers[0]] == (8, 0, (binding["view"], literal), b""),
                "entry prefix has another consumer or comparison")
        if old_bytes != new_bytes:
            result[index] = (12, literal, (), replacement)
            edits.append({"node": index, "operation": 12, "role": name,
                          "field": "complete_prefix", "before_hex": old_bytes.hex(),
                          "after_hex": new_bytes.hex()})
        seen_prefix.add(name)
    require(seen_prefix == set(PRODUCT_HANDLES), "complete entry prefix inventory differs")
    for binding in record["body_bindings"]:
        name, path = binding["name"], binding["path"]
        require(name in PRODUCT_HANDLES and (name, path) not in seen_body,
                "duplicate or unknown entry body slice")
        handle = PRODUCT_HANDLES[name]
        before = next(body for body in old_products[name]["layout"]["bodies"] if body["path"] == path)
        after = next(body for body in product_layout(old_products[name], profile["compiled"])["bodies"]
                     if body["path"] == path)
        old_args, new_args = (handle, before["offset"], before["bytes"]), (handle, after["offset"], after["bytes"])
        require(binding["subject"] == handle and tuple(binding["before_args"]) == old_args
                and tuple(binding["after_args"]) == new_args
                and binding["changed"] is (old_args != new_args),
                "entry body slice does not cover its complete actual body")
        present, replacement = (new_args, old_args) if inverse else (old_args, new_args)
        index, view, flat = binding["node"], binding["handle"], binding["flat"]
        require(definitions.get(view) == (index, 15, present, b""),
                "complete entry body slice differs")
        names = toolchain._capture_names(definitions[2][3])
        ordinal = [name[1] for name in names].index(path)
        require(flat == 16+ordinal and definitions[flat][1:] == (4, (3, ordinal, 1), b""),
                "entry body comparison selects another compiled image")
        consumers = users.get(view, [])
        require(len(consumers) == 1 and consumers == binding["consumers"]
                and nodes[consumers[0]] == (8, 0, (view, flat), b""),
                "entry body has another consumer or comparison")
        if old_args != new_args:
            result[index] = (15, view, replacement, b"")
            edits.append({"node": index, "operation": 15, "role": name,
                          "field": "complete_body_slice",
                          "before_args": list(old_args), "after_args": list(new_args)})
        seen_body.add((name, path))
    require(seen_body == {(name, path) for name in PRODUCT_HANDLES
                          for path in old_products[name]["body_paths"]},
            "complete entry body comparison inventory differs")
    edits.sort(key=lambda item: item["node"])
    require(edits == record["edits"] and len(edits) == 14
            and len({edit["node"] for edit in edits}) == 14,
            "complete reviewed entry edit table differs")
    encoded = toolchain.encode_graph(published, result)
    changed = {edit["node"] for edit in edits}
    require(len(encoded) == len(raw) == 30307, "entry graph byte budget changed")
    for index, (before, after) in enumerate(zip(nodes, result, strict=True)):
        require(before[:2] == after[:2] and len(before[3]) == len(after[3])
                and (index in changed or before == after)
                and (before[0] == 15 or before[2] == after[2]),
                "entry successor changed an unrelated operation, value or capture")
    return encoded


def bind_graph(raw, *, root=ROOT):
    profile = load_profile(root)
    record = profile["graph"]
    require(type(raw) is bytes, "complete immutable entry graph required")
    if pin(raw) == record["current"]:
        inverse_graph(raw, root=root)
        return raw
    require(pin(raw) == record["previous"], "complete predecessor entry graph differs")
    require(toolchain.bind_graph(raw, STAGE, profile=toolchain.load_profile(root)) == raw,
            "entry predecessor is not the retained V3 domain")
    current = rewrite(raw, profile, history(root))
    require(pin(current) == record["current"]
            and rewrite(current, profile, history(root), inverse=True) == raw,
            "complete entry successor or inverse differs")
    return current


def inverse_graph(raw, *, root=ROOT):
    profile = load_profile(root)
    require(type(raw) is bytes and pin(raw) == profile["graph"]["current"],
            "complete current entry graph differs")
    previous = rewrite(raw, profile, history(root), inverse=True)
    require(pin(previous) == profile["graph"]["previous"]
            and rewrite(previous, profile, history(root)) == raw,
            "complete original entry graph or forward replay differs")
    require(toolchain.bind_graph(previous, STAGE, profile=toolchain.load_profile(root)) == previous,
            "entry inverse is not the exact retained V3 graph")
    return previous


def retained_graph(raw, stage, *, root=ROOT):
    """Admit all earlier graph relations without modifying their frozen authors."""
    require(stage in toolchain.STAGES and stage != STAGE, "unselected retained graph domain")
    if stage not in builder.STAGES:
        return toolchain.bind_graph(raw, stage, profile=toolchain.load_profile(root))
    selected = raw
    if stage == prior.STAGE and pin(selected) == prior.load_profile(root)["graph"]["current"]:
        selected = prior.inverse_graph(selected, root=root)
    composite = prior.prior.load_profile(root)
    if stage in prior.prior.STAGES and pin(selected) == composite["graphs"][stage]["current"]:
        selected = prior.prior.inverse_graph(selected, stage, root=root)
    selected = builder.bind_graph(selected, stage, root=root)
    if stage in prior.prior.STAGES:
        selected = prior.prior.bind_graph(selected, stage, root=root)
    return prior.bind_graph(selected, root=root) if stage == prior.STAGE else selected


def prepare(root=ROOT, *, write=False):
    root = Path(root)
    load_profile(root)
    prepared = []
    for stage in toolchain.STAGES:
        path = root/BOOT/("release_stage_"+stage+".hiastd")
        before = path.read_bytes()
        after = bind_graph(before, root=root) if stage == STAGE else retained_graph(before, stage, root=root)
        prepared.append((path, before, after))
    require(write or all(before == after for _, before, after in prepared),
            "retained graphs require explicit service-entry binding")
    if write:
        for path, before, _ in prepared:
            require(path.read_bytes() == before, "entry binding input changed before publication")
        for path, before, after in prepared:
            if before != after:
                path.write_bytes(after)
    return {"schema": "hepta.hia.service-entry-binding-preparation.v1",
            "graphs": len(prepared), "entry_edited_nodes": 14, "entry_identity_literals": 12,
            "entry_identity_bindings": 18, "entry_comparison_sites": 21,
            "entry_prefix_comparisons": 4, "entry_body_comparisons": 5,
            "all_current": True, "profile_sha256": PROFILE_SHA256,
            "native_execution_claimed": False, "whole_release_qualified": False,
            "same_installation_qualified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    print(json.dumps(prepare(args.root, write=args.write), sort_keys=True))


if __name__ == "__main__":
    main()
