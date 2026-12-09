"""Exact generation composite successor for the borrowed-u64 compiler.

The native component observer reconstructs the retained products, then discovers
the finite relation and replays all four complete candidate graphs using the
actual native source builder and packers. This author changes nineteen
digest/extent literals and catalog ids 2
and 5 only. It is a development source author, not a release executor. Its
component evidence grants no whole-cold, whole-release or installed qualification.
Every original graph operation, comparison, publication and budget is retained.
"""
from __future__ import annotations

from copy import deepcopy
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import struct

from tools.hia_native_toolchain_binding import encode_graph, parse_graph
from tools import generate_hia_generation_identity_catalog as catalog_author

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_generation_composite_successor.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = "docs/HIA_GENERATION_BORROWED_COMPOSITE_SUCCESSOR_V1.json"
PROFILE_SHA256 = "f3a0a414715509b88a171a4d7474229cfa7b673d8b9ac3cefcf15747e6e8df62"
EVIDENCE = "docs/hia_generation_borrowed_composite_evidence/native-construction.json.gz"
OBSERVER = "docs/hia_generation_borrowed_composite_evidence/observer.py.txt"
PROBE = "docs/hia_generation_borrowed_composite_evidence/code-packet-probe.json"
PROBE_OBSERVER = "docs/hia_generation_borrowed_composite_evidence/code-packet-probe.py.txt"
STAGES = ("generation_sidecar", "generation_root")
TARGETS = {
    "generation_sidecar": {"code_packet": 687, "code_image": 692,
        "sidecar_packet": 831, "sidecar_object": 836, "sidecar_image": 841},
    "generation_root": {"sidecar_import": 310, "catalog_source": 10,
        "catalog_flat": 22, "catalog_json": 867, "root_packet": 1255,
        "root_object": 1260, "root_image": 1272},
}
CATALOG = "docs/HIA_GENERATION_IDENTITY_COMPONENT_CATALOG.json"
CATALOG_SOURCE = "examples/hia_bootstrap/generation_component_identity_catalog.hepta"
FALSE_CLAIMS = ("whole_cold_qualified", "whole_release_qualified",
    "same_installation_qualified", "native_recipe_qualification_claimed",
    "native_operations_changed", "comparisons_removed", "publication_names_changed",
    "budgets_changed")


def require(condition, message):
    if not condition:
        raise ValueError("generation composite successor: " + message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable input bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def parse(raw):
    def pairs(items):
        value = {}
        for key, item in items:
            require(key not in value, "duplicate JSON key")
            value[key] = item
        return value
    def constant(value):
        raise ValueError("non-finite JSON constant: " + value)
    value = json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)
    require(canonical(value) == raw, "complete canonical JSON bytes required")
    return value


def _identity(value):
    require(type(value) is dict and set(value) == {"bytes", "sha256"}
            and type(value["bytes"]) is int and 0 <= value["bytes"] <= 64 << 20
            and type(value["sha256"]) is str
            and re.fullmatch(r"[0-9a-f]{64}", value["sha256"]) is not None,
            "exact integer extent and complete lowercase digest required")
    return value


def _checked_profile(profile):
    require(type(profile) is dict and sha256(canonical(profile)).hexdigest() == PROFILE_SHA256,
            "complete frozen successor profile differs")
    require(profile["schema"] == "hepta.hia.borrowed-u64-generation-composite-successor.v1"
            and set(profile["graphs"]) == set(STAGES)
            and all(profile[key] is False for key in FALSE_CLAIMS),
            "source relation claims exceed native component scope")
    return profile


def _operands(op, args):
    if op in (1, 11, 12):
        return ()
    if op in (2, 3, 4, 13, 15, 17):
        return args[:1]
    if op == 6:
        require(len(args) == 3, "native call operand extent differs")
        return args[0], args[2]
    if op in (7, 8, 16):
        return args
    raise ValueError("generation composite successor: unreviewed graph operation")


def _node(index, node):
    op, handle, args, payload = node
    return {"node": index, "operation": op, "handle": handle,
            "args": list(args), "payload_hex": payload.hex()}


def _literal(identity, field):
    _identity(identity)
    return bytes.fromhex(identity[field]) if field == "sha256" else struct.pack("<Q", identity[field])


def rewrite(raw, stage, record, *, inverse=False):
    """Change only registered comparison literals in a complete graph structure.

    This pure relation checks producers, typed users and every selected view.
    Public entry points additionally require both complete endpoint hashes. The
    pure helper is exposed for structural refusal controls, not for admission.
    """
    require(type(raw) is bytes and stage in STAGES and type(inverse) is bool,
            "registered immutable graph and exact direction required")
    published, nodes = parse_graph(raw)
    require(encode_graph(published, nodes) == raw and published == record["published"] == 1
            and len(nodes) == record["nodes"], "complete graph shape differs")
    definitions, users = {}, {}
    for index, (op, handle, args, payload) in enumerate(nodes):
        if handle:
            require(handle not in definitions, "duplicate graph handle")
            definitions[handle] = index, (op, handle, args, payload)
        for parent in _operands(op, args):
            if parent:
                require(parent in definitions and definitions[parent][0] < index,
                        "undefined or forward graph operand")
                users.setdefault(parent, []).append(index)
    require(set(record["subjects"]) == set(TARGETS[stage])
            and [i for i, node in enumerate(nodes) if node[0] == 8] == record["comparison_nodes"]
            and [_node(i, node) for i, node in enumerate(nodes) if node[0] == 7] == record["publications"],
            "original subjects, comparisons or publications differ")
    for role, target in TARGETS[stage].items():
        subject = record["subjects"][role]
        require(subject["handle"] == target and target in definitions
                and _node(*definitions[target]) == subject["producer"],
                "complete subject producer or role differs")
        _identity(subject["previous"])
        _identity(subject["current"])
    require(len(record["bindings"]) == 2 * len(TARGETS[stage]), "complete identity view domain differs")
    result, edits, seen, changed = list(nodes), [], set(), set()
    for binding in record["bindings"]:
        role, field = binding["role"], binding["field"]
        require(role in TARGETS[stage] and field in ("sha256", "bytes")
                and (role, field) not in seen, "duplicate or unknown complete identity view")
        seen.add((role, field))
        target = TARGETS[stage][role]
        require(binding["subject"] == target, "identity view selects another subject")
        operation = 13 if field == "sha256" else 17
        views = [(i, h) for i, (op, h, args, payload) in enumerate(nodes)
                 if op == operation and args == (target,) and payload == b""]
        require(len(views) == 1, "one exact original identity view required")
        view_index, view = views[0]
        require(_node(view_index, nodes[view_index]) == binding["view"]
                and [_node(i, nodes[i]) for i in users.get(view, ())] == binding["view_consumers"],
                "identity view producer or complete consumer set differs")
        comparison_literals = []
        for index in users.get(view, ()):
            op, handle, args, payload = nodes[index]
            if op != 8:
                require((stage, role, field, index, op, handle) in (
                    ("generation_sidecar", "code_image", "bytes", 1216, 16, 831),
                    ("generation_root", "catalog_flat", "bytes", 1823, 16, 1255))
                    and payload == b"" and args.count(view) == 1,
                    "unexpected actual-length data consumer")
                continue
            require(handle == 0 and payload == b"" and len(args) == 2 and args.count(view) == 1,
                    "complete product comparison differs")
            comparison_literals.append(args[1 - args.index(view)])
        require(comparison_literals and len(set(comparison_literals)) == 1,
                "original identity comparisons select different literals")
        literal = comparison_literals[0]
        require(literal in definitions, "missing complete comparison literal")
        index, original = definitions[literal]
        op, handle, args, payload = original
        old = _literal(record["subjects"][role]["previous"], field)
        new = _literal(record["subjects"][role]["current"], field)
        require(binding["before_hex"] == old.hex() and binding["after_hex"] == new.hex()
                and len(old) == len(new), "complete native identity binding differs")
        expected = dict(binding["literal"], payload_hex=(new if inverse else old).hex())
        require(_node(index, original) == expected and op == 12 and args == ()
                and index not in changed and index < min(users[literal]),
                "complete original comparison literal differs")
        require([_node(i, nodes[i]) for i in users.get(literal, ())] == binding["literal_consumers"],
                "expected literal acquired an unreviewed consumer")
        for consumer in users.get(literal, ()):
            consumer_op, consumer_handle, consumer_args, consumer_payload = nodes[consumer]
            require((consumer_op == 8 and consumer_handle == 0 and consumer_payload == b""
                     and consumer_args in ((view, literal), (literal, view)))
                    or (consumer_op == 7 and consumer_handle == 0 and field == "sha256"
                        and consumer_args == (target, literal)),
                    "comparison literal used as construction data")
        if old != new:
            changed.add(index)
            before, after = (new, old) if inverse else (old, new)
            result[index] = op, handle, args, after
            edits.append({"node": index, "handle": handle, "subject": target,
                "role": role, "field": field, "view": view, "view_node": view_index,
                "consumers": users[literal], "before_hex": before.hex(), "after_hex": after.hex()})
    edits.sort(key=lambda row: row["node"])
    expected_edits = deepcopy(record["edits"])
    if inverse:
        for edit in expected_edits:
            edit["before_hex"], edit["after_hex"] = edit["after_hex"], edit["before_hex"]
    require(edits == expected_edits and len(changed) == len(edits), "finite literal edit domain differs")
    require(all(one[:3] == two[:3] and (index in changed or one == two)
                for index, (one, two) in enumerate(zip(nodes, result, strict=True))),
            "native operation or unrelated data was changed")
    encoded = encode_graph(published, result)
    require(len(encoded) == len(raw), "complete graph extent changed")
    return encoded, edits


def _render_catalog(value, baseline):
    """Keep the seven-role domain; only ids 2 and 5 have new actual identities."""
    require(type(value) is dict and type(baseline) is dict
            and set(value) == set(baseline) == {"schema", "components"}
            and type(value["components"]) is list and len(value["components"]) == 7
            and all(type(row) is dict for row in value["components"]), "complete catalog shape differs")
    restored = deepcopy(value)
    for index, identity in ((1, 2), (4, 5)):
        row = value["components"][index]
        require(type(row.get("id")) is int and row["id"] == identity,
                "catalog identity or order changed")
        _identity({key: row.get(key) for key in ("bytes", "sha256")})
        require(64 <= row["bytes"], "complete catalog component extent required")
        for key in ("bytes", "sha256"):
            restored["components"][index][key] = baseline["components"][index][key]
    require(canonical(restored) == canonical(baseline),
            "catalog changed a role, export, directory or unregistered identity")
    return catalog_author.render_assembly(catalog_author.document(
        catalog_author._source_program(value["components"]), "generation_component_identity_catalog")).encode()


def _catalog_endpoints(profile):
    record = profile["catalog"]
    before, current = record["previous_document"], record["current_document"]
    require(record["changed_ids"] == [2, 5], "complete catalog changed-id domain differs")
    old = {CATALOG: canonical(before), CATALOG_SOURCE: _render_catalog(before, before)}
    new = {CATALOG: canonical(current), CATALOG_SOURCE: _render_catalog(current, before)}
    require(pin(old[CATALOG]) == record["previous_json"]
            and pin(old[CATALOG_SOURCE]) == record["previous_source"]
            and pin(new[CATALOG]) == record["current_json"]
            and pin(new[CATALOG_SOURCE]) == record["current_source"],
            "complete catalog author reproduction differs")
    return old, new


def _check_evidence(evidence, profile):
    _checked_profile(profile)
    require(evidence["schema"] == "hepta.hia.borrowed-u64-generation-native-construction.v1"
            and evidence["passed"] is True and evidence["source_modified"] is False
            and evidence["all_captured_inputs_unchanged"] is True
            and evidence["candidate_all_original_comparisons_passed"] is True
            and evidence["all_seven_catalog_components_match_actual_native_products"] is True
            and all(evidence[key] is False for key in ("whole_cold_qualified", "whole_release_qualified",
                                                       "same_installation_qualified"))
            and evidence["budget_seconds"] == 1830 and type(evidence["budget_seconds"]) is int
            and evidence["per_native_call_seconds"] == 120 and type(evidence["per_native_call_seconds"]) is int
            and evidence["capabilities"] == profile["capabilities"]
            and evidence["actual_source_pins"] == profile["actual_native_inputs"]
            and len(evidence["actual_source_pins"]) == 181
            and evidence["retained_products"] == profile["retained_products"]
            and evidence["observer"] == profile["evidence_files"][OBSERVER],
            "actual native construction provenance or scope differs")
    require(type(evidence["native_calls"]) is list and len(evidence["native_calls"]) == 318,
            "complete actual native call inventory differs")
    for call in evidence["native_calls"]:
        require(type(call["returncode"]) is int and call["returncode"] == 0
                and call["sealed_memfd"] is True and call["environment"] == {"PATH": ""}
                and type(call["elapsed_seconds"]) in (float, int) and 0 <= call["elapsed_seconds"] <= 120,
                "actual native call failed or changed its original budget")
        for key in ("image", "stdin", "stdout", "stderr"):
            _identity(call[key])
        require(call["stderr"] == pin(b""), "native call produced unreviewed diagnostics")
    require(type(evidence["elapsed_seconds"]) in (float, int)
            and 0 <= evidence["elapsed_seconds"] <= 1830, "complete construction deadline differs")
    comparisons = publications = changes = 0
    require(set(evidence["discovery"]) == set(evidence["replay"]) == set(profile["stage_observations"]),
            "complete four-stage execution inventory differs")
    for stage, expected in profile["stage_observations"].items():
        discovery, replay = evidence["discovery"][stage], evidence["replay"][stage]
        require(discovery["graph"] == expected["previous"] and replay["graph"] == expected["current"]
                and evidence["candidate_graphs"][stage] == expected["current"]
                and discovery["nodes"] == replay["nodes"] == expected["nodes"]
                and discovery["original_publications"] == replay["original_publications"] == expected["published"]
                and discovery["publications"] == replay["publications"] == expected["products"]
                and discovery["subjects"] == replay["subjects"] == expected["subjects"]
                and discovery["native_recipe_qualification_claimed"] is False
                and replay["native_recipe_qualification_claimed"] is False
                and replay["literal_edits"] == []
                and len(discovery["literal_edits"]) == expected["changed_literals"]
                and [row["node"] for row in discovery["comparisons"]] == expected["comparison_nodes"]
                and [row["node"] for row in replay["comparisons"]] == expected["comparison_nodes"]
                and all(row["matched"] is True and row["left"] == row["right"]
                        for row in replay["comparisons"]),
                "candidate did not pass every complete original comparison and publication")
        if stage in STAGES:
            require(discovery["literal_edits"] == profile["graphs"][stage]["edits"],
                    "actual discovered finite edit relation differs")
        comparisons += len(replay["comparisons"])
        publications += replay["original_publications"]
        changes += len(discovery["literal_edits"])
    require((comparisons, publications, changes) == (1449, 4, 19),
            "complete original comparison, publication or edit count differs")


def load_profile(root=ROOT, *, read=None):
    """Capture fixed evidence and dependencies without demanding new graph bytes.

    The outer preparation selection retains physical descriptor custody. A read
    callback lets its existing capture operation cover every input used here.
    Both complete catalog endpoints are admitted; arbitrary intermediate data is
    refused. Graph endpoints are checked by the individual relation operations.
    """
    root = Path(root)
    take = read if read is not None else lambda name: (root / name).read_bytes()
    captured = {}
    def capture(name):
        raw = take(name)
        require(type(raw) is bytes and (name not in captured or captured[name] == raw),
                "complete captured input changed: " + name)
        captured[name] = raw
        return raw
    require(capture(SELF) == EXECUTED_SOURCE, "executing source author bytes differ")
    profile = _checked_profile(parse(capture(PROFILE)))
    for name, expected in profile["retained_inputs"].items():
        require(pin(capture(name)) == expected, "retained complete source or declaration differs: " + name)
    strict_profile = parse(captured["docs/HIA_NDU_BINDING_RELEASE_SUCCESSOR_V1.json"])
    strict_root = strict_profile["graphs"]["generation_root"]
    require(strict_root["previous"] == profile["strict_root_passthrough"]
            and strict_root["current"] == profile["graphs"]["generation_root"]["previous"],
            "unchanged strict root predecessor relation differs")
    changed = {row["path"] for row in profile["graphs"].values()} | {CATALOG, CATALOG_SOURCE}
    for name, expected in profile["actual_native_inputs"].items():
        if name not in changed:
            require(pin(capture(name)) == expected, "unchanged native construction input differs: " + name)
    old, current = _catalog_endpoints(profile)
    observed_catalog = {name: capture(name) for name in old}
    require(observed_catalog == old or observed_catalog == current,
            "catalog document and HIA source are not one complete registered endpoint")
    compressed = capture(EVIDENCE)
    require(profile["native_construction"]["compressed_path"] == EVIDENCE
            and pin(compressed) == profile["native_construction"]["compressed"],
            "complete compressed native construction evidence differs")
    evidence_raw = gzip.decompress(compressed)
    require(pin(evidence_raw) == profile["native_construction"]["uncompressed"],
            "complete expanded native construction evidence differs")
    for name, expected in profile["evidence_files"].items():
        require(pin(capture(name)) == expected, "complete native evidence input differs: " + name)
    _check_evidence(parse(evidence_raw), profile)
    probe = parse(captured[PROBE])
    require(probe["passed"] is True and probe["source_modified"] is False
            and probe["whole_release_qualified"] is False
            and probe["packet"]["first_failed_node"] == 1023
            and probe["packet"]["extent_failed_node"] == 1026
            and probe["packet"]["actual"] == profile["graphs"]["generation_sidecar"]["subjects"]["code_packet"]["current"]
            and probe["observer"] == pin(captured[PROBE_OBSERVER]),
            "actual first failing code-packet construction differs")
    require(all(take(name) == raw for name, raw in captured.items()),
            "complete source relation input changed before termination")
    return profile


def predecessor(raw, stage, *, profile):
    _checked_profile(profile)
    require(stage in STAGES and pin(raw) == profile["graphs"][stage]["current"],
            "complete current graph endpoint differs")
    record = profile["graphs"][stage]
    previous, _ = rewrite(raw, stage, record, inverse=True)
    require(pin(previous) == record["previous"], "complete graph inverse differs")
    replay, edits = rewrite(previous, stage, record)
    require(replay == raw and edits == record["edits"], "complete graph forward replay differs")
    return previous


def retained_graph(raw, stage, *, profile):
    _checked_profile(profile)
    if stage not in STAGES:
        return raw
    record = profile["graphs"][stage]
    if pin(raw) == record["current"]:
        return predecessor(raw, stage, profile=profile)
    if stage == "generation_root" and pin(raw) == profile["strict_root_passthrough"]:
        # The unchanged strict binder consumes this precise older input itself.
        # This branch cannot grant the new component binding or qualification.
        return raw
    require(pin(raw) == record["previous"], "unknown retained graph endpoint")
    return raw


def bind_graph(raw, stage, *, profile):
    _checked_profile(profile)
    if stage not in STAGES:
        return raw
    record = profile["graphs"][stage]
    if pin(raw) == record["current"]:
        predecessor(raw, stage, profile=profile)
        return raw
    require(pin(raw) == record["previous"], "complete graph before composite binding differs")
    current, edits = rewrite(raw, stage, record)
    require(pin(current) == record["current"] and edits == record["edits"]
            and predecessor(current, stage, profile=profile) == raw,
            "complete authored graph endpoint differs")
    return current


def predecessors(read):
    """Return exactly four complete predecessor buffers for unchanged controls."""
    require(callable(read), "complete source capture callback required")
    profile = load_profile(read=read)
    result, physical = {}, {}
    for stage, record in profile["graphs"].items():
        raw = read(record["path"])
        physical[record["path"]] = raw
        require(pin(raw) in (record["previous"], record["current"]),
                "historical control graph is not a complete registered endpoint")
        result[record["path"]] = retained_graph(raw, stage, profile=profile)
    old, current = _catalog_endpoints(profile)
    physical.update({name: read(name) for name in old})
    require({name: physical[name] for name in old} in (old, current),
            "historical control catalog pair differs")
    result.update(old)
    require(len(result) == 4 and all(read(name) == raw for name, raw in physical.items()),
            "complete physical source capture changed")
    return result
