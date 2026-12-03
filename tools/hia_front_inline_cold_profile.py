"""Explicit cold caller for the separately qualified fixed-read frontends.

All 57 prior roots, both prior frontend images and all sixty qualification
plans remain intact. Two independent products are appended to stage index three;
only the 52 assembly and 52 projector aliases select the additional roots.
Every bundle and authority change has a complete fixed-parent inverse.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import struct

from tools import generate_hia_cold_toolchain_build as original
from tools import hia_reference_word_cold_profile as reference
from tools import hia_front_inline_reads as front

PROFILE = "inline-read-v1"
REFERENCE_AUTHOR_PIN = (10806, "a6684a4d168b18ae3a6cbc0db8ed9105b27bbc21ff867e852a03d8dac067cb16")
FRONT_AUTHOR_PIN = (10522, "5ccee1a0062f7d508d0c5da4e06f95100f1ced4bd7a9c59c94adf4291e51a412")
PREPARE_PIN = (13178, "b710a9be15ade1bc5647ef6a991d576ab160e6a4c52e82d390a59e7cae6f3ace")
BUNDLE_PIN = (306400, "75136eddc4984f63914586081a548d8fabff77b8d4637be0eff04ac013dc63dd")
AUTHORITY_PIN = (114318, "9e1a977e7efb9f4513b056b652243ce3de0f07951ee96eed96aea48ebcdb0098")
CURRENT_BUNDLE = original.BOOT + "cold_front_inline/cold_bundle_recipe.hiadat"
FRONT_ROWS = ((57, "inline_read_assembly", 53, "assembly", 52),
              (58, "inline_read_projector", 54, "projector", 52))
EXTRA_SOURCES = tuple(sorted((CURRENT_BUNDLE, *(
    original.BOOT + front.selected_role(role) + ".hepta"
    for role, spec in front.PARENTS.items() if spec["calls"]))))

def require(ok, why):
    if not ok:
        raise ValueError(why)

def pin(raw):
    return len(raw), sha256(raw).hexdigest()

def authors():
    reference.author_bytes()
    require(pin(Path(reference.__file__).read_bytes()) == REFERENCE_AUTHOR_PIN,
            "complete prior guarded reference author changed")
    require(pin(Path(front.__file__).read_bytes()) == FRONT_AUTHOR_PIN,
            "complete qualified frontend author changed")

def checked_parent_recipe(raw):
    require(pin(raw) == BUNDLE_PIN, "complete prior 57-root recipe differs")
    require(reference.compose_recipe(reference.inverse_recipe(raw)) == raw,
            "complete prior guarded reference recipe inverse differs")
    return bytes(raw)

def inverse_recipe(raw):
    require(len(raw) >= 256 and raw[:8] == b"HIAQBT01", "frontend caller bundle header")
    roots, phases, bindings = struct.unpack_from("<3Q", raw, 16)
    if roots == 57:
        return checked_parent_recipe(raw)
    require((roots, phases, bindings) == (59, 60, 907), "frontend caller root/phase/binding inventory")
    require(len(raw) == 256 + (59 + 60) * 384 + 907 * 288, "frontend caller complete extent")
    require(struct.unpack_from("<2Q", raw, 96) == (len(raw), len(raw)), "frontend caller repeated extent")
    for index, name, *_ in FRONT_ROWS:
        require(raw[256 + index * 384:256 + (index + 1) * 384] == original.qualification_helper_row(index, name),
                "frontend caller appended root differs")
    end = 256 + 57 * 384
    restored = bytearray(raw[:end] + raw[end + 768:])
    struct.pack_into("<Q", restored, 16, 57)
    struct.pack_into("<2Q", restored, 96, len(restored), len(restored))
    start = 256 + (57 + 60) * 384
    counts = {row[3]:0 for row in FRONT_ROWS}
    for i in range(907):
        at = start + i * 288
        kind, role = struct.unpack_from("<2Q", restored, at)
        length = struct.unpack_from("<Q", restored, at + 24)[0]
        require(length <= 128, "frontend caller binding alias extent")
        alias = bytes(restored[at + 160:at + 160 + length])
        for added, _, prior, label, _ in FRONT_ROWS:
            if kind == 0 and role == added:
                require(alias == label.encode(), "frontend caller added root used under another alias")
                struct.pack_into("<Q", restored, at + 8, prior)
                counts[label] += 1
    require(counts == {row[3]:row[4] for row in FRONT_ROWS}, "frontend caller exact replacement counts")
    return checked_parent_recipe(bytes(restored))

def compose_recipe(raw):
    parent = inverse_recipe(raw)
    end = 256 + 57 * 384
    added = b"".join(original.qualification_helper_row(index, name) for index, name, *_ in FRONT_ROWS)
    result = bytearray(parent[:end] + added + parent[end:])
    struct.pack_into("<Q", result, 16, 59)
    struct.pack_into("<2Q", result, 96, len(result), len(result))
    start = 256 + (59 + 60) * 384
    counts = {row[3]:0 for row in FRONT_ROWS}
    for i in range(907):
        at = start + i * 288
        kind, role = struct.unpack_from("<2Q", result, at)
        length = struct.unpack_from("<Q", result, at + 24)[0]
        alias = bytes(result[at + 160:at + 160 + length])
        for added, _, prior, label, _ in FRONT_ROWS:
            if kind == 0 and role == prior and alias == label.encode():
                struct.pack_into("<Q", result, at + 8, added)
                counts[label] += 1
    require(counts == {row[3]:row[4] for row in FRONT_ROWS}, "prior frontend binding inventory changed")
    result = bytes(result)
    require(inverse_recipe(result) == parent, "complete prior recipe inverse differs")
    return result

def inverse_authority(raw):
    value = json.loads(raw)
    require(isinstance(value, dict) and set(value) == {"schema", "paths"}, "frontend source authority shape")
    paths = value["paths"]
    require(isinstance(paths, list) and paths == sorted(set(paths)), "frontend source authority order")
    require(raw == (json.dumps(value, indent=2) + "\n").encode(), "frontend source authority canonical bytes")
    if not set(EXTRA_SOURCES).intersection(paths):
        require(pin(raw) == AUTHORITY_PIN, "complete prior source authority differs")
        reference.inverse_authority(raw)
        return bytes(raw)
    require(set(EXTRA_SOURCES) <= set(paths), "partial frontend source authority extension")
    prior = dict(value, paths=[path for path in paths if path not in EXTRA_SOURCES])
    restored = (json.dumps(prior, indent=2) + "\n").encode()
    require(pin(restored) == AUTHORITY_PIN, "complete prior source authority inverse differs")
    reference.inverse_authority(restored)
    return restored

def compose_authority(raw):
    parent = inverse_authority(raw)
    value = json.loads(parent)
    value["paths"] = sorted([*value["paths"], *EXTRA_SOURCES])
    result = (json.dumps(value, indent=2) + "\n").encode()
    require(inverse_authority(result) == parent, "complete prior authority inverse differs")
    require(len(value["paths"]) == 1910, "frontend authority requires precisely nine additional inputs")
    return result

def source_profiles(root):
    result = {}
    for role, spec in front.PARENTS.items():
        parent = (root / (original.BOOT + role + ".hepta")).read_bytes()
        require(pin(parent) == (spec["bytes"], spec["sha256"]), "complete prior frontend source differs")
        selected = front.selected_role(role)
        raw = (root / (original.BOOT + selected + ".hepta")).read_bytes()
        require(raw == front.rendered(role, root=root), "frontend input is not complete author output")
        result[role] = {"source": original.BOOT + selected + ".hepta", "bytes":len(raw), "sha256":sha256(raw).hexdigest()}
    return result

def append_frontends(stage):
    """Build ten complete selected modules after all prior work in stage index three."""
    require(stage.name == "complete-vms", "frontend additions require the existing stage index three")
    p = stage.p
    roles = [front.selected_role(role) for role in front.PARENTS]
    require(len(roles) == 10 and not set(roles).intersection(stage.flats), "frontend modules require fresh stage emissions")
    parts = [stage.flat(role, "cold-bulk-word") for role in roles]
    offsets = []
    for i in range(6):
        prefix = p.concat(*parts[3:3+i]) if i else p.literal(b"")
        length = p.length(prefix)
        offsets.append(p.number(length, 48, maximum=64 << 20))
        p.drop(prefix, length)
    inner = p.concat(*offsets, *parts[3:9])
    assembly = stage.framed(stage.tool("seed_backend_assembly_packer", "v1"), b"HIASBA01",
                            [*parts[:3], inner], "derive-inline-read-qualification-assembly")
    stage.publish_root(assembly, 57, "inline_read_assembly")
    projector = stage.framed(stage.tool("evaluate_reference_wire_filter_packer", "v1"), b"HIAEPF01",
                             [parts[9]], "derive-inline-read-qualification-projector")
    stage.publish_root(projector, 58, "inline_read_projector")
    p.drop(*offsets, inner, *parts)

class CurrentStage(reference.CurrentStage):
    def source(self, path):
        if self.name == "descriptor-and-entries" and path == original.BUNDLE_RECIPE:
            self.build.front_bundle_uses += 1
            return original.Stage.source(self, CURRENT_BUNDLE)
        return super().source(path)

class CurrentBuild(reference.CurrentBuild):
    def __init__(self, root):
        super().__init__(root)
        self.front_bundle_uses = 0
    def stage(self, name):
        stage = CurrentStage(self, len(self.stages), name)
        self.stages.append(stage)
        return stage

def graph(root, *, entry=True, current=True):
    authors()
    root = Path(root)
    if not current:
        return reference.graph(root, entry=entry, current=True)
    parent = checked_parent_recipe((root / reference.CURRENT_BUNDLE).read_bytes())
    require((root / CURRENT_BUNDLE).read_bytes() == compose_recipe(parent), "frontend bundle is not complete author output")
    reference.source_profiles(root)
    source_profiles(root)
    build = CurrentBuild(root)
    original.stage_semantic(build)
    original.stage_orchestration(build, entry=entry)
    original.stage_tools(build)
    original.stage_vms(build)
    reference.appended_vm_author()(build.stages[-1])
    append_frontends(build.stages[-1])
    original.stage_inventories(build, original.phase_sources(reference.inverse_recipe(parent)))
    original.stage_binding(build, entry=entry)
    require(len(build.stages) == 7 and build.front_bundle_uses == 1 and build.reference_bundle_uses == 0,
            "frontend caller keeps seven stages and one explicit bundle selection")
    require(all(len(stage.bindings) <= 64 for stage in build.stages), "original stage import bound")
    return build

def generate(root=original.ROOT, entry=True):
    root = Path(root)
    authors()
    prepare = (root / "tools/hia_native_cold_prepare.py").read_bytes()
    require(pin(prepare) == PREPARE_PIN, "complete prior preparation caller changed")
    reference.inverse_prepare(prepare)
    authority = (root / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes()
    require(authority == compose_authority(authority), "frontend authority requires explicit current selection")
    build = graph(root, entry=entry)
    result = build.finish(root / original.PLANS)
    require(set(EXTRA_SOURCES) <= set(result["source_paths"]), "current construction omitted frontend inputs")
    result.update(reference_vm_profile=reference.PROFILE, frontend_profile=PROFILE,
                  prior_roots_retained=57, current_frontend_roots=[row[0] for row in FRONT_ROWS])
    return result
