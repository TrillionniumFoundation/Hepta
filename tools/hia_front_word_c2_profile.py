"""Compose guarded reference VMs after the complete frontend-only c2 caller.

The exact 57-root frontend predecessor and all its construction operations are
retained. Two separately authored VM products occupy roots 57/58. Only the 47
vm and two vm_30m bindings change. All sixty phase records, every non-target
binding and the complete predecessor authority have exact byte inverses.
"""
from __future__ import annotations

import ast
from hashlib import sha256
import json
from pathlib import Path
import struct

from tools import generate_hia_cold_toolchain_build as original
from tools import hia_front_inline_c2_profile as front
from tools import hia_reference_word_cold_profile as reference
from tools import hia_c2_source_history as history

PROFILE = "inline-read-guarded-word-c2-v1"
FRONT_AUTHOR_PIN = (10908, "ed3bf939885294d98c5eba655f7f0236f5ade55c7ed114346feb2231a829c61e")
REFERENCE_AUTHOR_PIN = (10806, "a6684a4d168b18ae3a6cbc0db8ed9105b27bbc21ff867e852a03d8dac067cb16")
WORD_AUTHOR_PIN = (8778, "c852df0f82a002f3c124f7915648e4835924c696003e7a029f0ad2b001148f3d")
FRONT_BUNDLE_PIN = history.RECIPE_IDENTITIES[front.CURRENT_BUNDLE][2]
FRONT_AUTHORITY_PIN = (114858, "25d77c145eaac707b54b9c2da7cf28e4f6baf0f2c66a354d32c91e45a1f1a3a1")
PREPARE_PIN = front.PREPARE_PIN
CAPTURE_PIN = front.CAPTURE_PIN
CURRENT_BUNDLE = original.BOOT + "cold_front_word_c2/cold_bundle_recipe.hiadat"
VM_ROWS = ((57, "reference_word_vm", "cold_reference_word/owned_reference", 7, "vm", 47),
           (58, "reference_word_vm_30m", "cold_reference_word/cold_export_reference_vm", 33, "vm_30m", 2))
EXTRA_SOURCES = tuple(sorted((CURRENT_BUNDLE, *(row["output"] for row in reference.words.PROFILES.values()))))


def require(ok, why):
    if not ok:
        raise ValueError(why)


def pin(raw):
    return len(raw), sha256(raw).hexdigest()


def authors():
    front.authors()
    require(pin(history.frontend_profile_predecessor(Path(front.__file__).read_bytes())) == FRONT_AUTHOR_PIN,
            "complete retained frontend caller changed")
    require(pin(Path(reference.__file__).read_bytes()) == REFERENCE_AUTHOR_PIN,
            "complete retained reference caller changed")
    require(pin(Path(reference.words.__file__).read_bytes()) == WORD_AUTHOR_PIN,
            "complete guarded-word component author changed")


def checked_front_recipe(raw):
    require(pin(raw) == FRONT_BUNDLE_PIN, "complete retained 57-root frontend recipe differs")
    require(front.compose_recipe(front.inverse_recipe(raw)) == raw,
            "complete retained frontend recipe inverse differs")
    return bytes(raw)


def inverse_recipe(raw):
    require(type(raw) is bytes and len(raw) >= 256 and raw[:8] == b"HIAQBT01",
            "combined caller bundle header")
    roots, phases, bindings = struct.unpack_from("<3Q", raw, 16)
    if roots == 57:
        return checked_front_recipe(raw)
    history.recipe_predecessor(CURRENT_BUNDLE, raw)
    require((roots, phases, bindings) == (59, 60, 907), "combined caller root/phase/binding inventory")
    require(len(raw) == 256 + (59 + 60) * 384 + 907 * 288, "combined caller complete extent")
    require(struct.unpack_from("<2Q", raw, 96) == (len(raw), len(raw)), "combined caller repeated extent")
    for index, name, *_ in VM_ROWS:
        require(raw[256 + index * 384:256 + (index + 1) * 384]
                == original.qualification_helper_row(index, name), "combined caller appended VM root differs")
    end = 256 + 57 * 384
    restored = bytearray(raw[:end] + raw[end + 768:])
    struct.pack_into("<Q", restored, 16, 57)
    struct.pack_into("<2Q", restored, 96, len(restored), len(restored))
    start = 256 + (57 + 60) * 384
    counts = {row[4]: 0 for row in VM_ROWS}
    for index in range(907):
        at = start + index * 288
        kind, role = struct.unpack_from("<2Q", restored, at)
        length = struct.unpack_from("<Q", restored, at + 24)[0]
        require(length <= 128, "combined caller binding alias extent")
        alias = bytes(restored[at + 160:at + 160 + length])
        for added, _, _, prior, label, _ in VM_ROWS:
            if kind == 0 and role == added:
                require(alias == label.encode(), "combined VM root used under another alias")
                struct.pack_into("<Q", restored, at + 8, prior)
                counts[label] += 1
    require(counts == {row[4]: row[5] for row in VM_ROWS}, "combined caller exact VM replacement counts")
    return checked_front_recipe(bytes(restored))


def compose_recipe(raw):
    parent = inverse_recipe(raw)
    end = 256 + 57 * 384
    extra = b"".join(original.qualification_helper_row(index, name) for index, name, *_ in VM_ROWS)
    result = bytearray(parent[:end] + extra + parent[end:])
    struct.pack_into("<Q", result, 16, 59)
    struct.pack_into("<2Q", result, 96, len(result), len(result))
    start = 256 + (59 + 60) * 384
    counts = {row[4]: 0 for row in VM_ROWS}
    for index in range(907):
        at = start + index * 288
        kind, role = struct.unpack_from("<2Q", result, at)
        length = struct.unpack_from("<Q", result, at + 24)[0]
        alias = bytes(result[at + 160:at + 160 + length])
        for added, _, _, prior, label, _ in VM_ROWS:
            if kind == 0 and role == prior and alias == label.encode():
                struct.pack_into("<Q", result, at + 8, added)
                counts[label] += 1
    require(counts == {row[4]: row[5] for row in VM_ROWS}, "retained VM alias inventory changed")
    result = bytes(result)
    require(inverse_recipe(result) == parent, "complete frontend predecessor recipe inverse differs")
    return result


def inverse_authority(raw):
    require(type(raw) is bytes, "complete authority bytes required")
    value = json.loads(raw)
    require(type(value) is dict and set(value) == {"schema", "paths"}, "combined source authority shape")
    paths = value["paths"]
    require(type(paths) is list and all(type(path) is str for path in paths)
            and paths == sorted(set(paths)), "combined source authority order")
    require(raw == (json.dumps(value, indent=2) + "\n").encode(), "combined source authority canonical bytes")
    if not set(EXTRA_SOURCES).intersection(paths):
        require(pin(raw) == FRONT_AUTHORITY_PIN, "complete retained frontend source authority differs")
        front.inverse_authority(raw)
        return raw
    require(set(EXTRA_SOURCES) <= set(paths), "partial combined source authority extension")
    previous = dict(value, paths=[path for path in paths if path not in EXTRA_SOURCES])
    restored = (json.dumps(previous, indent=2) + "\n").encode()
    require(pin(restored) == FRONT_AUTHORITY_PIN, "complete retained frontend authority inverse differs")
    front.inverse_authority(restored)
    return restored


def compose_authority(raw):
    parent = inverse_authority(raw)
    value = json.loads(parent)
    value["paths"] = sorted([*value["paths"], *EXTRA_SOURCES])
    result = (json.dumps(value, indent=2) + "\n").encode()
    require(len(value["paths"]) == 1910, "combined authority requires precisely three additional inputs")
    require(inverse_authority(result) == parent, "complete frontend source authority inverse differs")
    return result


def complete_common_authority(raw):
    """Return the exact fixed 1898 ancestor only after both complete inverses."""
    return front.inverse_authority(inverse_authority(raw))


def appended_vm_author():
    """Run the unchanged full former VM-append function in a private row scope."""
    authors()
    raw = Path(reference.__file__).read_bytes()
    tree = ast.parse(raw)
    functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                 and node.name == "appended_vm_author"]
    require(len(functions) == 1, "retained VM-append function inventory differs")
    scope = dict(vars(reference))
    scope["VM_ROWS"] = VM_ROWS
    module = ast.fix_missing_locations(ast.Module(body=functions, type_ignores=[]))
    exec(compile(module, "<complete-retained-VM-append-with-57-58-rows>", "exec"), scope)
    # The retained function independently restores and compares the complete
    # original stage_vms AST after deriving its appended loop.
    return scope["appended_vm_author"]()


class CurrentStage(original.Stage):
    def source(self, path):
        if self.name == "descriptor-and-entries" and path == original.BUNDLE_RECIPE:
            self.build.combined_bundle_uses += 1
            return original.Stage.source(self, CURRENT_BUNDLE)
        return super().source(path)


class CurrentBuild(original.Build):
    def __init__(self, root):
        super().__init__(root)
        self.combined_bundle_uses = 0

    def stage(self, name):
        stage = CurrentStage(self, len(self.stages), name)
        self.stages.append(stage)
        return stage


def graph(root, *, entry=True, current=True):
    authors()
    root = Path(root)
    parent = checked_front_recipe((root / front.CURRENT_BUNDLE).read_bytes())
    require(parent == front.compose_recipe((root / original.BUNDLE_RECIPE).read_bytes()),
            "physical retained frontend bundle is not complete author output")
    if not current:
        return front.graph(root, entry=entry, current=True)
    require((root / CURRENT_BUNDLE).read_bytes() == compose_recipe(parent),
            "physical combined bundle is not complete author output")
    history.reviewed_recipe_nodes(CURRENT_BUNDLE, (root / CURRENT_BUNDLE).read_bytes(), root=root)
    front.source_profiles(root)
    reference.source_profiles(root)
    build = CurrentBuild(root)
    original.stage_semantic(build)
    original.stage_orchestration(build, entry=entry)
    original.stage_tools(build)
    original.stage_vms(build)
    front.append_frontends(build.stages[-1])
    appended_vm_author()(build.stages[-1])
    original.stage_inventories(build, original.phase_sources(parent))
    original.stage_binding(build, entry=entry)
    require(len(build.stages) == 7, "combined caller retains seven original construction stages")
    require(build.combined_bundle_uses == 1, "one explicit combined bundle selection")
    require(all(len(stage.bindings) <= 64 for stage in build.stages), "original stage import bound")
    return build


def generate(root=original.ROOT, entry=True):
    root = Path(root)
    authors()
    require(pin((root / "tools/hia_native_cold_prepare.py").read_bytes()) == PREPARE_PIN,
            "complete original preparation caller changed")
    history.preparation_predecessor((root / "tools/hia_native_cold_prepare.py").read_bytes())
    authority = (root / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes()
    require(authority == compose_authority(authority), "combined authority requires explicit current selection")
    build = graph(root, entry=entry)
    result = build.finish(root / original.PLANS)
    require(set(EXTRA_SOURCES) <= set(result["source_paths"]), "combined construction omitted current inputs")
    require(set(front.EXTRA_SOURCES) - {front.CURRENT_BUNDLE} <= set(result["source_paths"]),
            "combined construction omitted retained frontend inputs")
    result.update(frontend_vm_profile=PROFILE, prior_roots_retained=57,
                  retained_frontend_roots=[55, 56], current_vm_roots=[57, 58])
    return result
