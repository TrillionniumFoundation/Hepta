"""Bind retained release declarations to one independently constructed toolchain.

This development author is absent from release execution. The HIA owner still
captures, compiles, compares, constructs and publishes every original node.
Historical construction records remain unchanged. A binding is admitted only
for an exact predecessor graph and an exact current graph in the frozen profile.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

PROFILE_PATH = "docs/HIA_NATIVE_TOOLCHAIN_BINDING_V3.json"
PROFILE_SHA256 = "1f55d9d4430905c210cdcb88f9606d237f5ace826b710157e57c11f663b1229d"
ROOT = Path(__file__).resolve().parents[1]
BOOT = "examples/hia_bootstrap/"
SELFHOST = BOOT + "selfhost.hepta"
SMALL_PACKER = BOOT + "native_filter_packer.hepta"
WIDE_PACKER = BOOT + "native_controller_filter_packer.hepta"
STAGES = (
    "value", "value_extension", "llvm_engine", "llvm_budget", "llvm_public",
    "proof", "background_core", "background_rank", "generation_sidecar",
    "generation_frontend", "generation_prepare", "generation_root",
    "service_slot_lease", "service_slot_lease_entry",
)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def parse_graph(raw):
    if not 24 <= len(raw) <= 1048576 or raw[:8] != b"HIASTD01":
        raise ValueError("invalid retained HIASTD01 graph")
    count, published = struct.unpack_from("<2Q", raw, 8)
    if not 0 < count <= 8192 or not 0 < published <= 128:
        raise ValueError("retained graph budget or publications differ")
    at = 24
    nodes = []
    for _ in range(count):
        if len(raw) - at < 32:
            raise ValueError("truncated retained node")
        op, handle, nargs, nbytes = struct.unpack_from("<4Q", raw, at)
        at += 32
        if not 1 <= op <= 19 or handle > 2048 or nargs > 128:
            raise ValueError("invalid retained node fields")
        if nargs * 8 + nbytes > len(raw) - at:
            raise ValueError("truncated retained node fields")
        args = struct.unpack_from("<" + "Q" * nargs, raw, at)
        at += 8 * nargs
        payload = raw[at:at + nbytes]
        at += nbytes
        nodes.append((op, handle, args, payload))
    if at != len(raw) or sum(n[0] == 7 for n in nodes) != published:
        raise ValueError("retained graph extent or publication count differs")
    return published, nodes


def encode_graph(published, nodes):
    raw = bytearray(struct.pack("<8s2Q", b"HIASTD01", len(nodes), published))
    for op, handle, args, payload in nodes:
        raw += struct.pack("<4Q", op, handle, len(args), len(payload))
        raw += struct.pack("<" + "Q" * len(args), *args) + payload
    return bytes(raw)


def _capture_names(payload):
    if len(payload) < 8:
        raise ValueError("invalid named source capture")
    count, = struct.unpack_from("<Q", payload)
    at = 8
    result = []
    for _ in range(count):
        if len(payload) - at < 16:
            raise ValueError("truncated named source capture")
        na, np = struct.unpack_from("<2Q", payload, at)
        at += 16
        if na + np > len(payload) - at:
            raise ValueError("truncated named source path")
        alias = payload[at:at + na].decode("ascii")
        at += na
        path = payload[at:at + np].decode("ascii")
        at += np
        result.append((alias, path))
    if at != len(payload):
        raise ValueError("trailing named source capture")
    return result


def _graph_roles(nodes, previous):
    captures = {}
    compiled = {}
    roles = {}
    kit_handles = {}
    for op, handle, args, payload in nodes:
        if op == 1:
            captures[handle] = _capture_names(payload)
        elif op == 2:
            compiled[handle] = captures[args[0]]
        elif op == 3:
            named = dict(captures[args[0]])
            if named.get("selfhost.hepta") != SELFHOST:
                raise ValueError("kit compiler source domain differs")
            packer = named.get("source_build_packer.hepta")
            kind = {SMALL_PACKER: "small", WIDE_PACKER: "wide"}.get(packer)
            if kind is not None:
                if named.get("source_build_policy.hepta") != BOOT + "source_native_filter_pack.hepta":
                    raise ValueError("kit policy source domain differs")
                roles[handle] = kind + "_raw"
                kit_handles[handle] = kind
        elif op == 4:
            parent, ordinal, image = args
            named = compiled.get(parent) if image else captures.get(parent)
            if named is not None and ordinal < len(named) and named[ordinal][1] == SELFHOST:
                roles[handle] = "selfhost_flat" if image else "selfhost_source"
        elif op == 11 and payload == b"selfhost.image.bin":
            roles[handle] = "selfhost_flat"
        elif op == 15 and args[0] in kit_handles:
            kind = kit_handles[args[0]]
            extent = previous[kind + "_body"]["bytes"]
            if args[1:] == (0, extent):
                roles[handle] = kind + "_body"
            elif args[1:] == (extent, 64):
                roles[handle] = kind + "_footer"
    return roles, kit_handles


def _binding_values(previous, current):
    result = {}
    for role in ("selfhost_source", "selfhost_flat", "small_body", "wide_body", "small_raw", "wide_raw"):
        for field in ("sha256", "bytes"):
            if field not in previous[role]:
                if role != "wide_raw" or field != "sha256":
                    raise ValueError("missing historical identity field")
                continue
            before, after = previous[role][field], current[role][field]
            old = bytes.fromhex(before) if field == "sha256" else struct.pack("<Q", before)
            new = bytes.fromhex(after) if field == "sha256" else struct.pack("<Q", after)
            if old in result and result[old] != (new, role, field):
                raise ValueError("ambiguous historical binding literal")
            result[old] = (new, role, field)
    for kind in ("small", "wide"):
        old = bytes.fromhex(previous[kind + "_footer"])
        new = bytes.fromhex(current[kind + "_footer"])
        if len(old) != len(new) or len(old) != 64:
            raise ValueError("invalid kit construction footer")
        result[old] = (new, kind + "_footer", "whole_footer")
    return result


def rewrite_predecessor(raw, previous, current):
    """Return exact data edits, rejecting a literal used outside its bound role.

    Callers must additionally authenticate the complete predecessor/current
    graphs. This pure helper exposes the narrowly scoped transformation for
    independent review and deterministic refusal tests.
    """
    published, nodes = parse_graph(raw)
    roles, kit_handles = _graph_roles(nodes, previous)
    views = {h: (op, args) for op, h, args, _ in nodes if h}
    replacements = _binding_values(previous, current)
    users = {}
    all_users = {}
    # Enumerate typed handle operands, excluding numeric modes and offsets.
    # These fourteen frozen domains need no other HIASTD01 operations.
    for index, (op, _, args, _) in enumerate(nodes):
        if op in (1, 11, 12):
            refs = ()
        elif op in (2, 3, 4, 13, 15, 17):
            refs = args[:1]
        elif op == 6:
            refs = (args[0], args[2])
        elif op in (7, 8, 16):
            refs = args
        else:
            raise ValueError("unexpected operation in fixed toolchain-binding domain")
        for ref in refs:
            if ref:
                all_users.setdefault(ref, []).append((index, op, args))
        if op == 8:
            for handle in args:
                users.setdefault(handle, []).append((index, op, args))
    changed = []
    result = []
    seen = {}
    for index, node in enumerate(nodes):
        op, handle, args, payload = node
        new_args, new_payload = args, payload
        if op == 12 and payload in replacements:
            replacement, role, field = replacements[payload]
            if args or not users.get(handle):
                raise ValueError("toolchain identity has no retained comparison")
            if all_users.get(handle) != users[handle]:
                raise ValueError("toolchain identity literal has a non-comparison consumer")
            for _, _, pair in users[handle]:
                if len(pair) != 2 or pair.count(handle) != 1:
                    raise ValueError("invalid retained identity comparison")
                other = pair[1] if pair[0] == handle else pair[0]
                if field == "whole_footer":
                    actual_role = roles.get(other)
                else:
                    expected_op = 13 if field == "sha256" else 17
                    view_op, inputs = views.get(other, (None, ()))
                    if view_op != expected_op or len(inputs) != 1:
                        raise ValueError("identity literal is not a digest/extent comparison")
                    actual_role = roles.get(inputs[0])
                if actual_role != role:
                    raise ValueError("identity literal aliases a different source/product role")
            new_payload = replacement
            seen[(role, field)] = seen.get((role, field), 0) + 1
            changed.append({"node": index, "handle": handle, "operation": op,
                            "role": role, "field": field,
                            "before_hex": payload.hex(), "after_hex": replacement.hex()})
        elif op == 15 and args[0] in kit_handles:
            kind = kit_handles[args[0]]
            old = previous[kind + "_body"]["bytes"]
            new = current[kind + "_body"]["bytes"]
            if args[1:] == (0, old):
                new_args = (args[0], 0, new)
            elif args[1:] == (old, 64):
                new_args = (args[0], new, 64)
            else:
                raise ValueError("unexpected slice of a bound native kit")
            changed.append({"node": index, "handle": handle, "operation": op,
                            "role": kind + "_slice", "field": "args",
                            "before_args": list(args), "after_args": list(new_args)})
        result.append((op, handle, new_args, new_payload))
    required = ("selfhost_source", "selfhost_flat", "small_body")
    if "wide" in kit_handles.values():
        required += ("wide_body",)
    for role in required:
        for field in ("bytes", "sha256"):
            if seen.get((role, field)) != 1:
                raise ValueError("missing/duplicate original toolchain identity comparison")
    for kind in set(kit_handles.values()):
        if seen.get((kind + "_raw", "bytes")) != 1:
            raise ValueError("missing/duplicate complete kit extent comparison")
    encoded = encode_graph(published, result)
    if len(encoded) != len(raw):
        raise ValueError("toolchain binding changed the retained graph byte budget")
    # These checks retain capture aliases, double compilation, all comparison
    # nodes, execution order, imports, publications and every business pin.
    if len(result) != len(nodes):
        raise ValueError("toolchain binding changed node count")
    for before, after in zip(nodes, result, strict=True):
        if before[:2] != after[:2] or (before[0] not in (12, 15) and before != after):
            raise ValueError("toolchain binding changed an original operation")
    return encoded, changed


def load_profile(root=ROOT):
    raw = (Path(root) / PROFILE_PATH).read_bytes()
    if sha256(raw).hexdigest() != PROFILE_SHA256:
        raise ValueError("unqualified native toolchain binding profile")
    profile = json.loads(raw)
    if (profile["schema"] != "hepta.hia.native-toolchain-binding.v3"
            or profile["component_construction_passed"] is not True
            or set(profile["graphs"]) != set(STAGES)):
        raise ValueError("incomplete native toolchain binding profile")
    return profile


def bind_graph(raw, stage, *, profile):
    if stage not in STAGES:
        raise ValueError("unqualified release stage for this toolchain binding")
    record = profile["graphs"][stage]
    identity = pin(raw)
    if identity == record["current"]:
        return raw
    if identity != record["predecessor"]:
        raise ValueError("release declaration differs from both exact admitted graphs")
    encoded, edits = rewrite_predecessor(raw, profile["previous"], profile["current"])
    if pin(encoded) != record["current"] or edits != record["edits"]:
        raise ValueError("toolchain binding differs from its complete reviewed edit table")
    return encoded


def bind_recipe(recipe, stage, *, root=ROOT):
    profile = load_profile(root)
    before = recipe.binary()
    after = bind_graph(before, stage, profile=profile)
    if before != after:
        _, recipe.nodes = parse_graph(after)
        if hasattr(recipe, "constants"):
            recipe.constants = {payload: handle for op, handle, _, payload in recipe.nodes if op == 12}
    if recipe.binary() != after:
        raise ValueError("recipe object did not retain the exact current graph")
    return recipe


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    profile = load_profile(args.root)
    prepared = []
    for stage in STAGES:
        path = args.root / BOOT / ("release_stage_" + stage + ".hiastd")
        original = path.read_bytes()
        current = bind_graph(original, stage, profile=profile)
        prepared.append((path, original, current))
    if args.write:
        for path, original, current in prepared:
            if path.read_bytes() != original:
                raise ValueError("release declaration changed during binding")
            if original != current:
                path.write_bytes(current)
    elif any(old != new for _, old, new in prepared):
        raise ValueError("retained graphs still use predecessor toolchain bindings")
    print(json.dumps({"profile": PROFILE_PATH, "graphs": len(prepared),
                      "all_current": args.write or all(a == b for _, a, b in prepared),
                      "whole_release_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
