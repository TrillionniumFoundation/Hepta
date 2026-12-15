"""Reproduce cold phases whose expectations depend on the compiler source.

These are development authors for complete HIAQPL01 plans, not a runtime oracle.
All original native calls, comparisons, diagnostics and publications remain in
the existing family composers.  The native plan computes the source length.
"""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import argparse
import json
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools.generate_hia_cold_qualification_plan import Plan
from tools.hia_cold_qualification_chain_plan import append_chain
from tools.hia_cold_qualification_names_plan import reference_names
from tools.hia_cold_qualification_reference_plan import reference_core
from tools.hia_cold_qualification_plan_parts import call, mutation_frame
from tools.generate_hia_cold_observer_plan import qualify_observer_builds
from tools.generate_hia_cold_exports_plan import (
    word_bundle_layout, publish_reference_bundle, qualify_exports_from_bundle)

PLANS = "examples/hia_bootstrap/cold_plans/"
CATALOG = "docs/HIA_COLD_PLAN_CATALOG.json"
METADATA = "docs/HIA_NATIVE_SELFHOST_METADATA.json"
CORE_INPUTS = "docs/HIA_COLD_CORE_CLI_REFERENCE_CASES.json"
CORE_INPUTS_PIN = (2696265, "792cbbdf92f6c18ab9e7c94c6ca03467367507cb2292d9e56990c04293ef6516")
COMPILER_SOURCE = "examples/hia_bootstrap/selfhost.hepta"
EXPORT_INPUTS = "examples/hia_bootstrap/cold_exports_cases.json"
EXPORT_INPUTS_PIN = (248613, "6f0ef4d90bb6183e550b8f004e431707a1cd0ce3de2cc45aa609acdb1a330df9")

SOURCE_FRAME_PREDECESSORS = {
    "reference-names": (4, 1184703, 8220,
        "0d9a2dce8365a026cec0c6c492174d95882e70b87995e292619915e6b138cf13"),
    "base": (21, 1340550, 3394,
        "c4bf8874508ff2e8a6d9da90275912c133693102f6c2fbda7cf7adf76ef9645c"),
}
SOURCE_FRAME_PREDECESSOR_BYTES = 474960


def _source_frame_records(raw):
    """Read complete plan bytes for a development graph relation only."""
    if (type(raw) is not bytes or not 32 <= len(raw) <= 64 << 20
            or raw[:8] != b"HIAQPL01"
            or struct.unpack_from("<2Q", raw, 16) != (0, 0)):
        raise ValueError("source-frame plan header")
    count = struct.unpack_from("<Q", raw, 8)[0]
    if not 1 <= count <= 65536:
        raise ValueError("source-frame plan node count")
    records = []
    cursor = 32
    for _ in range(count):
        if len(raw) - cursor < 32:
            raise ValueError("source-frame node header")
        op, identifier, argc, size = struct.unpack_from("<4Q", raw, cursor)
        if (not 1 <= op <= 17 or identifier > 4096 or argc > 128
                or size > 1 << 20 or 32 + argc * 8 + size > len(raw) - cursor):
            raise ValueError("source-frame node extent")
        args = struct.unpack_from("<" + "Q" * argc, raw, cursor + 32)
        start = cursor + 32 + argc * 8
        records.append((op, identifier, args, raw[start:start + size]))
        cursor = start + size
    if cursor != len(raw):
        raise ValueError("source-frame plan trailing bytes")
    return records


def _source_frame_references(op, args):
    if op in (4, 11):
        return set(range(len(args)))
    if op == 5:
        if len(args) < 5:
            raise ValueError("source-frame run arguments")
        return {0, 1, *range(5, len(args)), *({3} if args[3] else set())}
    if op == 6:
        return {0, 1}
    if op in (3, 7, 8, 9, 10, 12, 13, 14, 15, 16, 17):
        return {0}
    return set()


def _source_frame_emit(plan, live, row):
    op, identifier, args, payload = row
    references = _source_frame_references(op, args)
    if any(i >= len(args) or args[i] not in live for i in references):
        raise ValueError("source-frame missing live input")
    actual = tuple(live[value] if i in references else value
                   for i, value in enumerate(args))
    if op == 11:
        if identifier or payload or len(args) != len(set(args)):
            raise ValueError("source-frame drop shape")
        plan.drop(*actual)
        for value in args:
            del live[value]
    else:
        if identifier and identifier in live:
            raise ValueError("source-frame live result overwritten")
        result = plan.op(op, actual, payload, output=bool(identifier))
        if identifier:
            live[identifier] = result


def _source_frame_pack(records):
    plan, live = Plan(), {}
    for row in records:
        _source_frame_emit(plan, live, row)
    return plan.pack()


def _source_frame_start(records):
    starts = [i for i, row in enumerate(records)
              if row[0] == 2 and row[3].startswith(b"HIAQMU01")]
    if len(starts) != 1:
        raise ValueError("one complete mutation frame is required")
    return starts[0]


def _source_frame_expand(previous):
    """Rebuild the exact new graph; no source size is supplied to its native call."""
    rows = _source_frame_records(previous)
    start = _source_frame_start(rows)
    old = rows[start]
    data = old[3]
    if (old[2] or not old[1] or len(data) < 25
            or struct.unpack_from("<Q", data, 16)[0] != SOURCE_FRAME_PREDECESSOR_BYTES
            or struct.unpack_from("<Q", data, 8)[0] != len(data) - 24
            or not 1 <= len(data) - 24 <= 128):
        raise ValueError("retained mutation frame differs")
    cursor = start + 1
    imported = None
    if cursor < len(rows) and rows[cursor][0] == 1:
        imported = rows[cursor]
        if imported[2] or imported[3] != b"source":
            raise ValueError("retained mutation source import differs")
        cursor += 1
    if (cursor >= len(rows) or rows[cursor][0] != 4 or rows[cursor][3]
            or len(rows[cursor][2]) != 2 or rows[cursor][2][0] != old[1]):
        raise ValueError("retained mutation request differs")
    source_id = rows[cursor][2][1]
    plan, live = Plan(), {}
    for row in rows[:start]:
        _source_frame_emit(plan, live, row)
    prefix = plan.literal(data[:16])
    if imported is not None:
        _source_frame_emit(plan, live, imported)
    if source_id not in live or old[1] in live:
        raise ValueError("retained mutation source is not live")
    size = plan.length(live[source_id])
    name = plan.literal(data[24:])
    head = plan.concat(prefix, size, name)
    plan.drop(prefix, size, name)
    live[old[1]] = head
    for row in rows[cursor:]:
        _source_frame_emit(plan, live, row)
    return plan.pack()


def source_frame_predecessor(raw, name):
    """Invert just the four added framing nodes and check every retained byte."""
    if name not in SOURCE_FRAME_PREDECESSORS:
        raise ValueError("unknown source-frame phase")
    _, expected_bytes, expected_nodes, expected_sha = SOURCE_FRAME_PREDECESSORS[name]
    rows = _source_frame_records(raw)
    if len(rows) != expected_nodes + 4:
        raise ValueError("source-frame phase count differs")
    start = _source_frame_start(rows)
    prefix = rows[start]
    if prefix[2] or not prefix[1] or len(prefix[3]) != 16:
        raise ValueError("source-frame prefix differs")
    cursor = start + 1
    imported = []
    if cursor < len(rows) and rows[cursor][0] == 1:
        if rows[cursor][2] or rows[cursor][3] != b"source":
            raise ValueError("source-frame captured source differs")
        imported.append(rows[cursor])
        cursor += 1
    if cursor + 5 > len(rows):
        raise ValueError("source-frame expression missing")
    size, wrapper, head, drop, request = rows[cursor:cursor + 5]
    if (size[0] != 10 or len(size[2]) != 1 or size[3]
            or wrapper[0] != 2 or wrapper[2] or not 1 <= len(wrapper[3]) <= 128
            or head[0] != 4 or head[2] != (prefix[1], size[1], wrapper[1]) or head[3]
            or drop != (11, 0, head[2], b"")
            or request[0] != 4 or request[2] != (head[1], size[2][0]) or request[3]
            or not all(row[1] for row in (size, wrapper, head, request))
            or struct.unpack_from("<Q", prefix[3], 8)[0] != len(wrapper[3])):
        raise ValueError("source-frame full length expression differs")
    replacement = (2, head[1], (), prefix[3]
                   + struct.pack("<Q", SOURCE_FRAME_PREDECESSOR_BYTES) + wrapper[3])
    previous = _source_frame_pack([*rows[:start], replacement, *imported,
                                   *rows[cursor + 4:]])
    if (len(previous) != expected_bytes
            or sha256(previous).hexdigest() != expected_sha
            or _source_frame_expand(previous) != raw):
        raise ValueError("complete source-frame predecessor or forward replay differs")
    return previous


def source_frame_recipe_predecessor(raw):
    """Keep the complete original recipe pin, including all unrelated fields."""
    from tools.generate_hia_cold_toolchain_build import original_qualification_recipe

    if (type(raw) is not bytes or len(raw) < 256 or raw[:8] != b"HIAQBT01"
            or struct.unpack_from("<Q", raw, 16)[0] not in (53, 55)):
        raise ValueError("source-frame recipe header")
    roots = struct.unpack_from("<Q", raw, 16)[0]
    if (struct.unpack_from("<2Q", raw, 24) != (60, 907)
            or len(raw) != 256 + (roots + 60) * 384 + 907 * 288):
        raise ValueError("source-frame complete recipe extent")
    positions = [(256 + (roots + row[0]) * 384 + 104, row[2])
                 for row in SOURCE_FRAME_PREDECESSORS.values()]
    observed = tuple(struct.unpack_from("<Q", raw, at)[0] for at, _ in positions)
    old = tuple(count for _, count in positions)
    if observed not in (old, tuple(count + 4 for count in old)):
        raise ValueError("source-frame recipe is neither complete closed profile")
    previous = bytearray(raw)
    for at, count in positions:
        struct.pack_into("<Q", previous, at, count)
    original_qualification_recipe(bytes(previous))
    return bytes(previous)


def source_frame_recipe(root, raw, *, profile, qualification_factory_profile=None):
    """Bind a named two-field successor to all sixty actual source plans."""
    from tools.generate_hia_cold_toolchain_build import (
        SOURCE_FRAME_PROFILE, BUNDLE_RECIPE, phase_sources, qualification_helper_recipe,
        QUALIFICATION_FACTORY_PROFILE, qualification_factory_predecessor,
        qualification_factory_recipe)
    from tools.generate_hia_cold_report_admit import validate_catalog
    from tools.hia_native_worker_source_authority import _object

    if profile != SOURCE_FRAME_PROFILE:
        raise ValueError("unknown source-frame recipe profile")
    physical_recipe = raw
    if qualification_factory_profile is not None:
        if qualification_factory_profile != QUALIFICATION_FACTORY_PROFILE:
            raise ValueError("unknown qualification factory profile")
        raw = qualification_factory_predecessor(raw)
    previous = source_frame_recipe_predecessor(raw)
    result = bytearray(qualification_helper_recipe(previous))
    root = Path(root)
    captured = {BUNDLE_RECIPE: physical_recipe}
    for path in (CATALOG, METADATA):
        captured[path] = (root / path).read_bytes()
    catalog = validate_catalog(json.loads(captured[CATALOG], object_pairs_hook=_object))
    metadata = json.loads(captured[METADATA], object_pairs_hook=_object)
    qualification = metadata["native_cold_qualification"]
    if (len(catalog) != 60 or qualification["phase_plan_catalog"] != catalog
            or qualification["qualification_wall_limit_seconds"] != 180
            or qualification["cleanup_wall_limit_seconds"] != 3):
        raise ValueError("source-frame complete catalog or original deadlines differ")
    by_name = {row["id"]: row for row in catalog}
    paths = phase_sources(bytes(result))
    if len(by_name) != 60 or {Path(path).stem for path in paths} != set(by_name):
        raise ValueError("source-frame recipe and complete catalog differ")
    roots = struct.unpack_from("<Q", result, 16)[0]
    for index, path in enumerate(paths):
        actual = (root / path).read_bytes()
        captured[path] = actual
        actual_pin = plan_pin(actual)
        name = Path(path).stem
        if actual_pin != {key: by_name[name][key] for key in actual_pin}:
            raise ValueError("source-frame actual plan is not catalog-bound: " + name)
        at = 256 + (roots + index) * 384 + 104
        expected = struct.unpack_from("<Q", result, at)[0]
        if name in SOURCE_FRAME_PREDECESSORS:
            phase, _, count, _ = SOURCE_FRAME_PREDECESSORS[name]
            if index != phase or expected != count or path != PLANS + name + ".hiacases":
                raise ValueError("source-frame phase identity differs")
            source_frame_predecessor(actual, name)
            expected += 4
            struct.pack_into("<Q", result, at, expected)
        if actual_pin["node_count"] != expected:
            raise ValueError("source-frame unrelated plan count differs: " + name)
    if source_frame_recipe_predecessor(bytes(result)) != qualification_helper_recipe(previous):
        raise ValueError("source-frame recipe inverse changed an unrelated byte")
    for path, actual in captured.items():
        if (root / path).read_bytes() != actual:
            raise ValueError("source-frame captured input changed: " + path)
    if qualification_factory_profile is not None:
        return qualification_factory_recipe(bytes(result), profile=qualification_factory_profile)
    return bytes(result)


class Imports(dict):
    """Preserve the original first-use import order and native handle lifetime."""
    def __init__(self, plan):
        super().__init__()
        self.plan = plan

    def __missing__(self, name):
        handle = self.plan.imported(name)
        self[name] = handle
        return handle


def names_inputs():
    from hepta.hia_agent_assembly import _parse_assembly_document, assemble_program
    from hepta.hia_program import HIAProgramRejected
    from tools import hia_selfhost_names as names
    from tools.generate_hia_selfhost import function_names

    cases = [*names.cases(), *names.value_cases(), *names.block_cases(),
             *names.entry_order_cases()]
    for row in cases:
        document = _parse_assembly_document(row["source"].encode())
        row["entry"] = document["functions"][0]["name"]
    refusals = [*names.refusals(), *names.value_refusals(), *names.block_refusals(),
                *names.entry_order_refusals()]
    for row in refusals:
        try:
            assemble_program(row["source"].encode())
        except HIAProgramRejected as error:
            if row["general_core_expected"] != "rejected":
                raise ValueError("valid Core profile exclusion changed: " + row["id"]) from error
            row["error_code"] = error.code
        else:
            if row["general_core_expected"] != "accepted":
                raise ValueError("invalid name reference was accepted: " + row["id"])
    return {"cases": cases, "refusals": refusals,
            "function_names": list(function_names())}


def compose_base(root):
    from tools.generate_hia_selfhost import function_names

    plan = Plan()
    handles = Imports(plan)
    sample = (Path(root) / "examples/hia_bootstrap/bytesum.hepta").read_bytes()
    wrapper = function_names()["wrapper"].encode("ascii")
    chain = append_chain(plan, handles, wrapper=wrapper, sample=sample)
    prior = handles["reference-modified-source"]
    plan.compare(chain["modified_source"], prior, label="base:same-pre-B0-causal-source")
    plan.drop(prior)
    qualify_observer_builds(plan, handles, chain["original"], label="original")
    return plan


def compose_names():
    from tools.generate_hia_selfhost import function_names

    plan = Plan()
    handles = Imports(plan)
    wrapper = function_names()["wrapper"].encode("ascii")
    head, request = mutation_frame(plan, handles, wrapper)
    changed = call(plan, handles["mutate"], request,
                   label="names-pre-B0:actual-causal-mutation")
    plan.compare(changed, handles["source"], different=True)
    plan.publish(changed, "modified-selfhost.hepta")
    plan.drop(head, request)
    handles["modified_source"] = changed
    reference_names(plan, handles, names_inputs())
    return plan


def core_reference_inputs(root):
    """Read the complete retained independent inputs before deriving a plan.

    The historical admission/VM cases and their structure expectations remain
    frozen.  Only a private copy receives the current checked source counts.
    """
    from tools.hia_native_worker_source_authority import _object

    raw = (Path(root) / CORE_INPUTS).read_bytes()
    if (len(raw), sha256(raw).hexdigest()) != CORE_INPUTS_PIN:
        raise ValueError("complete retained Core reference inputs changed")
    return json.loads(raw, object_pairs_hook=_object)["core"]


def compiler_structure(source):
    """Count the fully verified source using the original seed report rules.

    This invokes the general Core checker, never seed emission, a native image
    or a previous execution receipt.  No source or verification result is cached.
    The actual native structure child remains an independent cold assertion.
    """
    from hepta.hia_agent_assembly import assemble_program

    if type(source) is not bytes:
        raise ValueError("complete immutable compiler source bytes required")
    document = assemble_program(source).as_dict()
    functions = document["functions"]
    if (document["module"] != "selfhost"
            or [fn["name"] for fn in functions]
            != ["f" + str(index) for index in range(len(functions))]):
        raise ValueError("compiler source module or canonical function order differs")
    return {
        "functions": len(functions),
        "blocks": sum(len(fn["blocks"]) for fn in functions),
        "backward_direct_calls": sum(
            op["op"] == "call"
            and int(op["attrs"]["function"][1:]) < int(fn["name"][1:])
            for fn in functions for block in fn["blocks"] for op in block["ops"]),
        "direct_tail_self_calls": sum(
            bool(block["ops"]) and block["ops"][-1]["op"] == "call"
            and block["ops"][-1]["attrs"]["function"] == fn["name"]
            and len(block["ops"][-1]["out"]) == 1
            and block["term"] == {"op": "ret", "values": [block["ops"][-1]["out"][0]["name"]]}
            for fn in functions for block in fn["blocks"]),
    }


def compose_reference_core(root):
    inputs = core_reference_inputs(root)
    inputs["structure"] = compiler_structure((Path(root) / COMPILER_SOURCE).read_bytes())
    plan = Plan()
    reference_core(plan, Imports(plan), inputs)
    return plan


def exports_inputs(root):
    """Keep the complete four programs, 281 calls and 27 refusals unchanged."""
    from tools.hia_native_worker_source_authority import _object

    raw = (Path(root) / EXPORT_INPUTS).read_bytes()
    if (len(raw), sha256(raw).hexdigest()) != EXPORT_INPUTS_PIN:
        raise ValueError("complete retained exports inputs changed")
    return json.loads(raw, object_pairs_hook=_object)


def compose_exports(root):
    """Reproduce all three original exports graphs from one current source.

    Only static source extents and the resulting bundle offsets are authored
    here.  The retained composers still produce the complete independent VM
    references and exercise both actual compiler generations during cold replay.
    """
    root = Path(root)
    inputs = exports_inputs(root)
    source = (root / COMPILER_SOURCE).read_bytes()
    layout, total = word_bundle_layout(source)
    plan = Plan()
    handles = Imports(plan)
    publish_reference_bundle(plan, handles, inputs["programs"],
                             handles["actual_compiler_source"], layout)
    plans = {"reference-exports": plan}
    for label in ("modified", "original"):
        plan = Plan()
        handles = Imports(plan)
        compiler = handles["compiler"]
        source_handle = handles["actual_compiler_source"]
        qualify_exports_from_bundle(
            plan, handles, compiler, source_handle, inputs["programs"],
            inputs["refusals"], layout, total, label=label)
        plans[label + "-exports"] = plan
    return plans


def plan_pin(raw):
    if (len(raw) < 32 or raw[:8] != b"HIAQPL01"
            or struct.unpack_from("<2Q", raw, 16) != (0, 0)):
        raise ValueError("invalid cold qualification plan header")
    count = struct.unpack_from("<Q", raw, 8)[0]
    if not 1 <= count <= 65536:
        raise ValueError("invalid cold qualification node count")
    return {"plan_sha256": sha256(raw).hexdigest(), "node_count": count}


def source_outputs(root):
    """Validate the complete existing catalog before changing a source phase.

    Only the six named plans and their exact catalog/metadata entries are
    regenerated.  The remaining 54 source plans must retain their original
    hashes and node counts; the normal native admission checks are unchanged.
    """
    from tools.generate_hia_cold_report_admit import validate_catalog
    from tools.generate_hia_cold_toolchain_build import BUNDLE_RECIPE, phase_sources
    from tools.hia_native_worker_source_authority import _object

    root = Path(root)
    catalog = validate_catalog(json.loads((root / CATALOG).read_bytes(), object_pairs_hook=_object))
    if len(catalog) != 60:
        raise ValueError("the complete sixty-phase catalog is required")
    metadata = json.loads((root / METADATA).read_bytes(), object_pairs_hook=_object)
    qualification = metadata["native_cold_qualification"]
    if qualification["phase_plan_catalog"] != catalog:
        raise ValueError("native metadata and phase catalog disagree")
    if (qualification["qualification_wall_limit_seconds"] != 180
            or qualification["cleanup_wall_limit_seconds"] != 3):
        raise ValueError("the original native cold deadlines must be retained")
    paths = phase_sources((root / BUNDLE_RECIPE).read_bytes())
    by_name = {Path(path).stem: path for path in paths}
    if len(by_name) != 60 or set(by_name) != {row["id"] for row in catalog}:
        raise ValueError("bundle recipe and complete phase catalog differ")
    for row in catalog:
        actual = plan_pin((root / by_name[row["id"]]).read_bytes())
        if actual != {key: row[key] for key in actual}:
            raise ValueError("existing phase is not bound by the catalog: " + row["id"])

    plans = {"base": compose_base(root), "reference-names": compose_names(),
             "reference-core": compose_reference_core(root)}
    plans.update(compose_exports(root))
    outputs = {}
    updated = deepcopy(catalog)
    for name, plan in plans.items():
        path = PLANS + name + ".hiacases"
        if by_name[name] != path:
            raise ValueError("source phase path differs from its declared composer")
        raw = plan.pack()
        outputs[path] = raw
        outputs[PLANS + name + ".json"] = (
            json.dumps(plan.describe(), separators=(",", ":")) + "\n").encode()
        row = next(row for row in updated if row["id"] == name)
        row.update(plan_pin(raw))
    validate_catalog(updated)
    qualification["phase_plan_catalog"] = updated
    outputs[CATALOG] = (json.dumps(updated, indent=2) + "\n").encode()
    outputs[METADATA] = (json.dumps(metadata, indent=2, sort_keys=True) + "\n").encode()
    return outputs


def generate(root=ROOT, *, check=False):
    root = Path(root)
    outputs = source_outputs(root)
    changed = [name for name, raw in outputs.items()
               if not (root / name).is_file() or (root / name).read_bytes() != raw]
    if check and changed:
        raise ValueError("source phase regeneration required: " + ", ".join(changed))
    if not check:
        for name, raw in outputs.items():
            (root / name).write_bytes(raw)
    return {"mode": "checked" if check else "written", "phase_count": 60,
            "qualification_wall_limit_seconds": 180, "cleanup_wall_limit_seconds": 3,
            "plans": {name: plan_pin(raw) for name, raw in outputs.items()
                      if name.endswith(".hiacases")}, "changed": changed,
            "whole_cold_qualified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    source = args.source.resolve(strict=True)
    if source != ROOT:
        raise ValueError("phase authors must run from the selected source directory")
    print(json.dumps(generate(source, check=args.check), sort_keys=True))


if __name__ == "__main__":
    main()
