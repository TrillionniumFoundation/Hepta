"""Select guarded reference VMs in the current source-framed cold topology.

The current factory remains root 55.  Two separately constructed VM products
are appended at roots 56 and 57; only the 47 vm and two vm_30m consumer bindings
change.  The original VM construction, sixty qualification phase sources,
factory, budgets and every unrelated byte of the parent bundle are retained.
This development serializer does not grant native cold qualification.
"""
from __future__ import annotations

import argparse
import ast
import copy
from hashlib import sha256
import json
from pathlib import Path
import struct

from tools import generate_hia_cold_toolchain_build as original
from tools import hia_reference_word_access as words

PROFILE = "current-guarded-word-v1"
AUTHOR_PIN = (44025, "e209a937885727880e6925d6e6b20b520f6acd58377188d26be58e1b70b79a75")
BUNDLE_PIN = (306016, "e7f244f3cd9800190d1e21f9dd48217b713547f169ce8c6ccf154d49b60eb085")
AUTHORITY_PIN = (114992, "08f2fa3ea89c9e0cc62570c21c9a216d2a170a4f6493a380a1d26a55d7c16e2c")
PREPARE_PIN = (15137, "f70c4401661494cf2e65906b80ede2ea8bfe393f1d37e683f44b6a2ffe77bf89")
# Only the complete current-base caller has this additional comparison relation.
# The actual caller still executes its own new selection; these bytes are never run.
PREPARE_REFERENCE_PIN = (15953, "0f786522de7622dfaa5c09a99635e431c8e1c8058275b53205aef09339cf73eb")
PREPARE_CURRENT_BASE_PIN = (15975, "723961d22a42128f3c796f273ef00fd128f47162bf030a291c98fd50412a8871")
NDU_PREPARE_CHOICES = (
    b'choices=("current-composition-ndu-v1",)',
    b'choices=("current-composition-ndu-v1", "current-base-ndu-v1")',
)
CURRENT_BUNDLE = original.BOOT + "cold_reference_word_current/cold_bundle_recipe.hiadat"
SOURCE_PINS = {
    "owned": (287942, "1c02032030248239a41eda6ab26c4afcbaf6c9946829b430990d1a788dc4b1e9"),
    "export-30m": (287951, "c19b28fbb3e895602bfdbe20debe12147fc106f816a541c9a3a883468b86e93b"),
}
VM_ROWS = (
    (56, "reference_word_vm", "cold_reference_word/owned_reference", 7, "vm", 47),
    (57, "reference_word_vm_30m", "cold_reference_word/cold_export_reference_vm", 33, "vm_30m", 2),
)
EXTRA_SOURCES = (CURRENT_BUNDLE,)
PREPARE_ADDITIONS = (
    '    parser.add_argument("--reference-vm-profile", choices=("current-guarded-word-v1",))\n',
    '    if args.reference_vm_profile is not None and (args.source_phase_profile != "current-source-length-frame-v1"\n'
    '            or args.qualification_factory_profile != "current-word-factory-v1"):\n'
    '        parser.error("current reference VM profile requires the current source-phase and factory profiles")\n',
    '    if args.reference_vm_profile is not None:\n'
    '        report["reference_vm_profile"] = args.reference_vm_profile\n',
    '        if args.reference_vm_profile is not None:\n'
    '            from tools.hia_reference_word_current_cold_profile import generate\n',
    '        if args.reference_vm_profile is not None:\n'
    '            from tools.hia_reference_word_current_cold_profile import CURRENT_BUNDLE\n'
    '            plan_output_names.add(CURRENT_BUNDLE)\n',
)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def pin(raw):
    return len(raw), sha256(raw).hexdigest()


def author_bytes():
    raw = Path(original.__file__).read_bytes()
    require(pin(raw) == AUTHOR_PIN, "complete current cold author changed")
    return raw


def inverse_prepare(raw):
    if pin(raw) == PREPARE_PIN:
        return raw
    restored = bytes(raw)
    if pin(restored) == PREPARE_CURRENT_BASE_PIN:
        before, after = NDU_PREPARE_CHOICES
        current = restored
        require(current.count(after) == 1, "current-base preparation selection differs")
        restored = current.replace(after, before, 1)
        require(pin(restored) == PREPARE_REFERENCE_PIN
                and restored.count(before) == 1
                and restored.replace(before, after, 1) == current,
                "complete current-base preparation inverse/forward differs")
    for addition in PREPARE_ADDITIONS:
        data = addition.encode()
        require(restored.count(data) == 1, "current reference profile caller addition differs")
        restored = restored.replace(data, b"", 1)
    require(pin(restored) == PREPARE_PIN, "complete preparation caller inverse differs")
    return restored


def checked_parent_recipe(raw):
    require(pin(raw) == BUNDLE_PIN, "complete current 56-root recipe differs")
    require(original.qualification_factory_recipe(
        raw, profile=original.QUALIFICATION_FACTORY_PROFILE) == raw,
        "current qualification factory composition changed")
    return raw


def inverse_recipe(raw):
    require(len(raw) >= 256 and raw[:8] == b"HIAQBT01", "current reference bundle header")
    roots, phases, bindings = struct.unpack_from("<3Q", raw, 16)
    if roots == 56:
        return checked_parent_recipe(bytes(raw))
    require((roots, phases, bindings) == (58, 60, 907), "current reference inventory differs")
    require(len(raw) == 256 + (58 + 60) * 384 + 907 * 288, "current reference complete extent")
    require(struct.unpack_from("<2Q", raw, 96) == (len(raw), len(raw)),
            "current reference repeated extent")
    end = 256 + 56 * 384
    for added, name, *_ in VM_ROWS:
        require(raw[256 + added * 384:256 + (added + 1) * 384]
                == original.qualification_helper_row(added, name),
                "current reference appended root differs")
    restored = bytearray(raw[:end] + raw[end + 2 * 384:])
    struct.pack_into("<Q", restored, 16, 56)
    struct.pack_into("<2Q", restored, 96, len(restored), len(restored))
    start = 256 + (56 + 60) * 384
    counts = {row[4]: 0 for row in VM_ROWS}
    for index in range(907):
        at = start + index * 288
        kind, role = struct.unpack_from("<2Q", restored, at)
        size = struct.unpack_from("<Q", restored, at + 24)[0]
        require(size <= 128, "current reference binding alias extent")
        alias = bytes(restored[at + 160:at + 160 + size])
        for added, _, _, prior, label, _ in VM_ROWS:
            if kind == 0 and role == added:
                require(alias == label.encode(), "current reference root used under another alias")
                struct.pack_into("<Q", restored, at + 8, prior)
                counts[label] += 1
    require(counts == {row[4]: row[5] for row in VM_ROWS}, "current reference replacement counts")
    return checked_parent_recipe(bytes(restored))


def compose_recipe(raw):
    parent = inverse_recipe(raw)
    end = 256 + 56 * 384
    extra = b"".join(original.qualification_helper_row(index, name)
                     for index, name, *_ in VM_ROWS)
    result = bytearray(parent[:end] + extra + parent[end:])
    struct.pack_into("<Q", result, 16, 58)
    struct.pack_into("<2Q", result, 96, len(result), len(result))
    start = 256 + (58 + 60) * 384
    counts = {row[4]: 0 for row in VM_ROWS}
    for index in range(907):
        at = start + index * 288
        kind, role = struct.unpack_from("<2Q", result, at)
        size = struct.unpack_from("<Q", result, at + 24)[0]
        alias = bytes(result[at + 160:at + 160 + size])
        for added, _, _, prior, label, _ in VM_ROWS:
            if kind == 0 and role == prior and alias == label.encode():
                struct.pack_into("<Q", result, at + 8, added)
                counts[label] += 1
    require(counts == {row[4]: row[5] for row in VM_ROWS}, "original VM binding inventory changed")
    result = bytes(result)
    require(inverse_recipe(result) == parent, "complete current recipe inverse differs")
    return result


def inverse_authority(raw):
    value = json.loads(raw)
    require(isinstance(value, dict) and set(value) == {"schema", "paths"}, "source authority shape")
    paths = value["paths"]
    require(isinstance(paths, list) and paths == sorted(set(paths)), "source authority order")
    if CURRENT_BUNDLE not in paths:
        require(pin(raw) == AUTHORITY_PIN, "complete current source authority differs")
        return raw
    restored = (json.dumps(dict(value, paths=[path for path in paths if path != CURRENT_BUNDLE]),
                           indent=2) + "\n").encode()
    require(pin(restored) == AUTHORITY_PIN, "complete source authority inverse differs")
    return restored


def compose_authority(raw):
    value = json.loads(inverse_authority(raw))
    require(all(spec["output"] in value["paths"] for spec in words.PROFILES.values()),
            "current authority omitted an existing guarded VM source")
    value["paths"] = sorted([*value["paths"], CURRENT_BUNDLE])
    result = (json.dumps(value, indent=2) + "\n").encode()
    require(inverse_authority(result) == inverse_authority(raw), "source authority inverse changed")
    return result


def source_profiles(root):
    result = {}
    for profile, spec in words.PROFILES.items():
        parent = (Path(root) / spec["parent"]).read_bytes()
        require(pin(parent) == (spec["bytes"], spec["sha256"]), "original VM source changed")
        current = (Path(root) / spec["output"]).read_bytes()
        require(pin(current) == SOURCE_PINS[profile], "complete guarded VM source changed")
        require(current == words.rendered(profile, root=root), "guarded VM source author differs")
        result[profile] = {"source": spec["output"], "bytes": len(current),
                           "sha256": sha256(current).hexdigest()}
    return result


def appended_vm_author():
    """Retain the full current VM author, including its offset-56 assertion."""
    tree = ast.parse(author_bytes())
    old = next(node for node in tree.body
               if isinstance(node, ast.FunctionDef) and node.name == "stage_vms")
    require([arg.arg for arg in old.args.args] == ["build"] and not old.args.kwonlyargs,
            "fixed VM author arguments")
    expected = ast.parse('s = build.stage("complete-vms").semantic_roots()').body[0]
    require(ast.dump(old.body[0], include_attributes=False)
            == ast.dump(expected, include_attributes=False), "fixed VM author stage creation")
    loops = [node for node in old.body if isinstance(node, ast.For)]
    require(len(loops) == 1, "fixed VM author loop inventory")
    expected_iter = ast.parse('((7,"vm","owned_reference"),(33,"vm_30m","cold_export_reference_vm"))',
                              mode="eval").body
    require(ast.dump(loops[0].iter, include_attributes=False)
            == ast.dump(expected_iter, include_attributes=False), "fixed VM author products")
    new = copy.deepcopy(old)
    new.name = "append_current_reference_word_vms"
    new.args.args[0].arg = "s"
    new.body = new.body[1:]
    next(node for node in new.body if isinstance(node, ast.For)).iter = ast.parse(
        repr(tuple(row[:3] for row in VM_ROWS)), mode="eval").body
    restored = copy.deepcopy(new)
    restored.name = old.name
    restored.args = copy.deepcopy(old.args)
    restored.body.insert(0, copy.deepcopy(old.body[0]))
    next(node for node in restored.body if isinstance(node, ast.For)).iter = copy.deepcopy(loops[0].iter)
    require(ast.dump(restored, include_attributes=False) == ast.dump(old, include_attributes=False),
            "complete current VM author AST inverse differs")
    module = ast.fix_missing_locations(ast.Module(body=[new], type_ignores=[]))
    scope = dict(vars(original))
    exec(compile(module, "<current-guarded-reference-vm-author>", "exec"), scope)
    return scope[new.name]


class CurrentStage(original.Stage):
    def source(self, path):
        if self.name == "descriptor-and-entries" and path == original.BUNDLE_RECIPE:
            self.build.reference_bundle_uses += 1
            path = CURRENT_BUNDLE
        return super().source(path)


class CurrentBuild(original.Build):
    def __init__(self, root):
        super().__init__(root)
        self.reference_bundle_uses = 0

    def stage(self, name):
        stage = CurrentStage(self, len(self.stages), name)
        self.stages.append(stage)
        return stage


def graph(root, *, entry=True, current=True, source_phase_profile=None,
          qualification_factory_profile=None):
    author_bytes()
    require(source_phase_profile == original.SOURCE_FRAME_PROFILE
            and qualification_factory_profile == original.QUALIFICATION_FACTORY_PROFILE,
            "current guarded VM caller requires the source-frame and factory profiles")
    root = Path(root)
    parent = checked_parent_recipe(original.normalize_bundle_recipe(
        root / original.BUNDLE_RECIPE, source_phase_profile=source_phase_profile,
        qualification_factory_profile=qualification_factory_profile))
    if current:
        require((root / CURRENT_BUNDLE).read_bytes() == compose_recipe(parent),
                "current reference bundle is not exact author output")
        source_profiles(root)
        build = CurrentBuild(root)
    else:
        build = original.Build(root)
    original.stage_semantic(build, qualification_factory_profile=qualification_factory_profile)
    original.stage_orchestration(build, entry=entry)
    original.stage_tools(build)
    original.stage_vms(build)
    if current:
        appended_vm_author()(build.stages[-1])
    original.stage_inventories(build, original.phase_sources(parent))
    original.stage_binding(build, entry=entry)
    require(len(build.stages) == 7, "current reference caller keeps seven construction stages")
    if current:
        require(build.reference_bundle_uses == 1, "current reference bundle must be selected once")
    require(all(len(stage.bindings) <= 64 for stage in build.stages), "original stage import bound")
    return build


def generate(root=original.ROOT, entry=True, *, source_phase_profile=None,
             qualification_factory_profile=None):
    root = Path(root)
    inverse_prepare((root / "tools/hia_native_cold_prepare.py").read_bytes())
    authority = (root / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes()
    require(authority == compose_authority(authority), "current source authority is not selected")
    build = graph(root, entry=entry, source_phase_profile=source_phase_profile,
                  qualification_factory_profile=qualification_factory_profile)
    result = build.finish(root / original.PLANS)
    require(set(EXTRA_SOURCES) <= set(result["source_paths"]), "current construction omitted bundle")
    result.update(reference_vm_profile=PROFILE, original_roots_retained=56,
                  current_vm_roots=[row[0] for row in VM_ROWS])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=original.ROOT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    author_bytes()
    inverse_prepare((args.source / "tools/hia_native_cold_prepare.py").read_bytes())
    bundle = compose_recipe((args.source / original.BUNDLE_RECIPE).read_bytes())
    authority_path = args.source / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
    authority = compose_authority(authority_path.read_bytes())
    outputs = ((args.source / CURRENT_BUNDLE, bundle), (authority_path, authority))
    for path, raw in outputs:
        if args.check:
            require(path.read_bytes() == raw, "current reference profile output differs: " + str(path))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists() or path.read_bytes() != raw:
                path.write_bytes(raw)
    print(json.dumps({"profile": PROFILE, "roots": 58, "phases": 60, "bindings": 907,
                      "source_paths": len(json.loads(authority)["paths"]),
                      "whole_cold_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
