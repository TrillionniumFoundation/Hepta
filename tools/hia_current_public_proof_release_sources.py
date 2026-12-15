"""Author an explicit current public-proof release source profile.

Only typed identities and two kit-prefix slice extents change in the retained
proof DAG. Native operations and comparisons remain. This is a development
author; native release execution and qualification remain separate gates.
"""
from __future__ import annotations

import argparse
from difflib import SequenceMatcher
from hashlib import sha256
import json
from pathlib import Path
import struct

PROFILE = "current-public-proof-composition-v1"
PROFILE_PATH = "docs/HIA_CURRENT_PUBLIC_PROOF_RELEASE_SOURCES_V1.json"
PROFILE_SHA256 = "ed6cf092f167b70e684a28d89e66079becd38f62f12eb0104c57deb4eb64d919"
ROOT = Path(__file__).resolve().parents[1]
BOOT = "examples/hia_bootstrap/"
GRAPH = BOOT + "release_stage_proof.hiastd"
CONSUMER = BOOT + "release_stage_background_rank.hiastd"
PROOF_CATALOG = BOOT + "background_rank_proof_depot_catalog.hepta"
CONSTRUCTOR_CATALOG = BOOT + "native_runtime_depot_resource_catalog.hepta"
METADATA = "docs/HIA_CURRENT_CONSTRUCTOR_CONSUMERS_V1.json"
PATHS = (GRAPH, CONSUMER, PROOF_CATALOG, CONSTRUCTOR_CATALOG, METADATA)
EVIDENCE = "docs/hia_current_public_proof_release_evidence/"
CONSTRUCTION = EVIDENCE + "construction-readback.json"
CALLS = EVIDENCE + "native-calls.json"
CONSUMERS = EVIDENCE + "consumer-readback.json"
EVIDENCE_PINS = {
    CONSTRUCTION: {"bytes": 37377, "sha256": "e262f82557f05e163bbff72cc1f0209d5e298caa7e8099edfaf9d43ff2ee26a2"},
    CALLS: {"bytes": 77149, "sha256": "3f341ff1cb7eab12c7e975f08f2c09c79c0895fdf12fcb582727e7a9fda6c9ab"},
    CONSUMERS: {"bytes": 11975, "sha256": "9294789d824598bbbdf32acf6be518c504672f617cdeed8fe57e42141d6cb1be"},
}
PREVIOUS = {
    GRAPH: {"bytes": 54202, "sha256": "1b2f65e795156819c33ef3073c1dbc67f4d85c26971d3a4b6e381e6fb24d3d21"},
    CONSUMER: {"bytes": 54179, "sha256": "075e8abaddd37e943fccc6d34505ebc4f602b3b257a697024ea7d1a57189bae6"},
    PROOF_CATALOG: {"bytes":6705,"sha256":"4bd9a3196b46943b89779fecf24d7977da642be2f450f1352e754f6d595f24f1"},
    CONSTRUCTOR_CATALOG: {"bytes":16317,"sha256":"d90dd781b79c2e6eb0b2dfcedf9b5f62e106c625ac39df96a0f228f89358f47b"},
    METADATA: {"bytes": 3638, "sha256": "3e67b022392291e7d81beb11d27eee670b5769c9da744310374f09f2be570134"},
}
CHANGED_MODULES = {BOOT + name + ".hepta" for name in ("core_admission", "json_canonical", "selfhost")}
PROOF_LITERAL_NODES = (241, 244, 355, 358, 361, 364, 403, 406, 409, 412,
                       643, 646, 649, 652, 816, 820, 823, 826, 830, 833,
                       893, 896, 902, 905, 909, 912, 918, 921, 937, 940)
FALSE_CLAIMS = (
    "historical_qualification_transferred", "historical_twenty_semantic_groups_rerun",
    "current_full_release_graph_executed", "whole_cold_qualified", "installed_release_qualified",
    "worker_qualified", "whole_native_release_qualified", "whole_language_soundness_proved",
    "core_to_machine_refinement_proved", "execution_authority", "production_activated",
)


def require(ok, message):
    if not ok:
        raise ValueError("current public-proof release source: " + message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def document(raw):
    def pairs(rows):
        result = {}
        for key, value in rows:
            require(key not in result, "duplicate JSON key")
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def parse_graph(raw):
    require(24 <= len(raw) <= 1048576 and raw[:8] == b"HIASTD01", "complete HIASTD01 frame required")
    count, published = struct.unpack_from("<2Q", raw, 8)
    require(0 < count <= 8192 and 0 < published <= 128, "graph domain exceeds original bounds")
    at, nodes = 24, []
    for _ in range(count):
        require(len(raw) - at >= 32, "truncated graph node")
        op, handle, nargs, size = struct.unpack_from("<4Q", raw, at)
        at += 32
        require(1 <= op <= 19 and handle <= 2048 and nargs <= 128
                and nargs * 8 + size <= len(raw) - at, "invalid typed graph fields")
        args = struct.unpack_from("<" + "Q" * nargs, raw, at)
        at += 8 * nargs
        nodes.append((op, handle, args, raw[at:at + size]))
        at += size
    require(at == len(raw) and sum(row[0] == 7 for row in nodes) == published,
            "complete graph extent or publication count differs")
    return published, nodes


def encode_graph(published, nodes):
    raw = bytearray(struct.pack("<8s2Q", b"HIASTD01", len(nodes), published))
    for op, handle, args, payload in nodes:
        raw += struct.pack("<4Q", op, handle, len(args), len(payload))
        raw += struct.pack("<" + "Q" * len(args), *args) + payload
    return bytes(raw)


def capture_names(raw):
    require(len(raw) >= 8, "named capture header missing")
    count, = struct.unpack_from("<Q", raw)
    at, rows = 8, []
    require(0 < count <= 96, "named capture count differs")
    for _ in range(count):
        require(len(raw) - at >= 16, "named capture record truncated")
        left, right = struct.unpack_from("<2Q", raw, at)
        at += 16
        require(0 < left <= 4096 and 0 < right <= 4096 and left + right <= len(raw) - at,
                "named capture path extent differs")
        alias = raw[at:at + left].decode("ascii")
        path = raw[at + left:at + left + right].decode("ascii")
        at += left + right
        rows.append((alias, path))
    require(at == len(raw) and len({a for a, _ in rows}) == count, "named capture domain differs")
    return rows


def checked_evidence(read):
    evidence = {}
    for path, expected in EVIDENCE_PINS.items():
        raw = read(path)
        require(pin(raw) == expected, "complete original evidence differs: " + path)
        evidence[path] = document(raw)
    construction, calls, consumers = (evidence[path] for path in (CONSTRUCTION, CALLS, CONSUMERS))
    require(construction["passed"] is True and construction["native_executed"] is False
            and construction["original_run"] == 49445199045
            and construction["original_native_calls"] == 110
            and construction["four_complete_original_frames_equal"] is True
            and construction["complete_product_bytes_equal"] is True,
            "current independent construction provenance differs")
    require(len(calls) == 110 and [row["ordinal"] for row in calls] == list(range(110))
            and all(row["status"] == "returned" and row["returncode"] == 0
                    and row["stderr"]["bytes"] == 0 for row in calls), "original native call inventory differs")
    for left, right in zip(calls[:55], calls[55:], strict=True):
        require(all(left[key] == right[key] for key in ("program", "input", "stdout", "stderr", "operation")),
                "two complete construction call domains differ")
    modules = construction["proof_modules"]
    require(len(modules) == 37
            and {p for p, row in modules.items() if row["source"] != row["previous_source"]} == CHANGED_MODULES
            and {p for p, row in modules.items() if row["image"] != row["previous_image"]} == CHANGED_MODULES,
            "complete changed proof module domain differs")
    products = {name: {key: row[key] for key in ("bytes", "sha256")}
                for name, row in construction["actual_products"].items()}
    require(set(products) == {"hia-native-scalar-proof", "hia-native-call-proof",
                              "hia-nominal-constructor", "hia-rank-public-proof.bin"}
            and consumers["passed"] is True and consumers["original_run"] == 49449236690
            and consumers["cases_passed"] == len(consumers["receipts"]) == 6
            and consumers["original_products"] == products
            and consumers["native_executed"] is False and consumers["consumers_reexecuted"] is False,
            "six current native consumers or complete product identities differ")
    require(calls[38]["stdout"] == products["hia-nominal-constructor"]
            and calls[49]["stdout"] == calls[50]["stdout"] == products["hia-native-scalar-proof"]
            and calls[51]["stdout"] == calls[52]["stdout"] == products["hia-native-call-proof"]
            and calls[53]["stdout"] == calls[54]["stdout"] == products["hia-rank-public-proof.bin"],
            "current product identity does not match both original native calls")
    require(calls[41]["stdout"]["bytes"] == calls[43]["program"]["bytes"] + 64
            and calls[42]["stdout"]["bytes"] == calls[46]["program"]["bytes"] + 64,
            "current kit trailer or prefix extent differs")
    for path in EVIDENCE_PINS:
        require(pin(read(path)) == EVIDENCE_PINS[path], "original evidence changed during reading")
    return construction, calls, consumers, products


def metadata(previous, construction, consumers, products):
    old = document(previous)
    require(old["profile"] == "constructor-dispatch-v99", "explicit complete metadata predecessor required")
    value = {
        "schema": "hepta.hia.current-public-proof-consumers.v1", "profile": PROFILE,
        "qualification_scope": "Two current native component constructions and six finite current semantic consumers. The complete release DAG, installed owner, Worker and whole-language proof remain separate gates.",
        "previous_metadata": {"path": METADATA, **pin(previous)},
        "observed_source": {"commit": "71c50a952343a709ffb2aab74631488ebd627a77",
                            "tree": "0e5e6126a885b6e8ff78e613e77e134f2af76e09"},
        "current_products": products,
        "construction": {"run": 49445199045, "job": 152204439280,
                         "independent_builds": 2, "native_calls": 110,
                         "phase_seconds": [row["seconds"] for row in construction["construction_phases"]],
                         "data_readback_run": 49448060152,
                         "public_evidence_commit": "5c8a89d183a5133be0daf9e580a1083749306df1",
                         "readback": {"path": CONSTRUCTION, **EVIDENCE_PINS[CONSTRUCTION]},
                         "native_call_records": {"path": CALLS, **EVIDENCE_PINS[CALLS]}},
        "semantic_consumers": {"run": 49449236690, "job": 152218243354,
                               "passed": 6, "cases": consumers["receipts"],
                               "seconds": consumers["original_seconds"],
                               "native_seconds": consumers["original_native_seconds"],
                               "data_readback_run": 49450994202,
                               "public_evidence_commit": "c1e72fc77708491dc27bb437f081939b3b353974",
                               "readback": {"path": CONSUMERS, **EVIDENCE_PINS[CONSUMERS]}},
        "changed_proof_modules": sorted(CHANGED_MODULES),
        "native_component_construction_observed": True,
        "six_finite_current_consumers_observed": True,
        "native_source_authority_paths_added": [],
        "proof_facade_limit_bytes": 16777216,
        "original_component_limit_seconds": 180,
        "original_per_call_limit_seconds": 120,
        **{name: False for name in FALSE_CLAIMS},
    }
    return canonical(value)


def graph_roles(nodes):
    captures, compiled, roles = {}, {}, {}
    for op, handle, args, payload in nodes:
        if op == 1:
            captures[handle] = capture_names(payload)
        elif op == 2:
            compiled[handle] = captures[args[0]]
        elif op == 3:
            compiled[handle] = captures[args[0]]
            named = dict(captures[args[0]])
            require(named.get("selfhost.hepta") == BOOT + "selfhost.hepta", "kit source domain differs")
            packer = named.get("source_build_packer.hepta")
            role = {BOOT + "native_filter_packer.hepta": "small",
                    BOOT + "native_controller_filter_packer.hepta": "wide"}.get(packer)
            require(role is not None, "unknown kit packer")
            roles[handle] = "kit:" + role
        elif op == 4:
            parent, ordinal, image = args
            named = compiled.get(parent) if image else captures.get(parent)
            require(named is not None and ordinal < len(named), "typed capture selection differs")
            roles[handle] = ("image:" if image else "source:") + named[ordinal][1]
        elif op == 11:
            roles[handle] = "import:" + payload.decode("ascii")
        elif op == 15:
            require(args[0] in roles and roles[args[0]].startswith("kit:") and args[1] == 0,
                    "unexpected kit-prefix slice")
            roles[handle] = "kitprefix:" + roles[args[0]].split(":")[1]
    for index, handle, product in ((891, 558, "hia-native-scalar-proof"),
                                    (900, 565, "hia-native-call-proof"),
                                    (916, 577, "hia-rank-public-proof.bin")):
        require(nodes[index][:2] == (6, handle), "complete named product run differs")
        roles[handle] = "product:" + product
    return roles


def proof_graph(raw, previous_metadata, current_metadata, construction, calls, products):
    require(pin(raw) == PREVIOUS[GRAPH], "complete predecessor proof graph differs")
    published, nodes = parse_graph(raw)
    require(published == 4 and len(nodes) == 943 and sum(n[0] == 8 for n in nodes) == 346,
            "retained native proof operation domain differs")
    roles = graph_roles(nodes)
    identities = {}
    for path, row in construction["proof_modules"].items():
        for kind in ("source", "image"):
            identities[kind + ":" + path] = (row["previous_" + kind], row[kind])
    old_products = document(previous_metadata)["current_products"]
    identities.update({
        "import:hia-source-build": (
            {"bytes": 819827, "sha256": "a269d454dbad5ec5ed9b7ab2e2fa6c43b34ff58f0324ae2e234d84a6bc4071fb"}, calls[39]["program"]),
        "import:hia-nominal-constructor": (old_products["hia-nominal-constructor"], products["hia-nominal-constructor"]),
        "source:" + METADATA: (pin(previous_metadata), pin(current_metadata)),
        "kit:small": ({"bytes": 704029}, {"bytes": calls[41]["stdout"]["bytes"]}),
        "kit:wide": ({"bytes": 702287}, {"bytes": calls[42]["stdout"]["bytes"]}),
        "kitprefix:small": (
            {"bytes": 703965, "sha256": "c45139191c460d7da37288bc9b0b405886aa441240a7b47dbe927fd12cc1135b"}, calls[43]["program"]),
        "kitprefix:wide": (
            {"bytes": 702223, "sha256": "6d898ad7ebba955a004608748279871770cf7ce225924dbbf7db85323029daa5"}, calls[46]["program"]),
    })
    identities.update({"product:" + name: (old_products[name], products[name])
                       for name in ("hia-native-scalar-proof", "hia-native-call-proof", "hia-rank-public-proof.bin")})
    definitions = {handle: (index, op, args, payload)
                   for index, (op, handle, args, payload) in enumerate(nodes) if handle}
    changes, literal_roles = {}, {}
    for op, _, args, _ in nodes:
        if op != 8:
            continue
        require(len(args) == 2, "retained comparison arity differs")
        for literal_handle, value_handle in (args, args[::-1]):
            literal, value = definitions.get(literal_handle), definitions.get(value_handle)
            if not literal or not value or literal[1] != 12 or value[1] not in (13, 17) or len(value[2]) != 1:
                continue
            role = roles.get(value[2][0])
            if role not in identities:
                continue
            field = "sha256" if value[1] == 13 else "bytes"
            before, after = identities[role]
            require(field in before and field in after, "typed identity field absent")
            encode = bytes.fromhex if field == "sha256" else lambda value: struct.pack("<Q", value)
            old, new = encode(before[field]), encode(after[field])
            require(literal[2] == () and literal[3] == old, "typed predecessor identity differs: " + role)
            require(literal_roles.setdefault(literal_handle, (role, field)) == (role, field),
                    "one literal aliases different identity roles")
            if old != new:
                changes[literal[0]] = (12, literal_handle, (), new)
    require(tuple(sorted(changes)) == PROOF_LITERAL_NODES, "changed typed identity domain differs")
    for index, old, new in ((818, 703965, calls[43]["program"]["bytes"]),
                            (828, 702223, calls[46]["program"]["bytes"])):
        op, handle, args, payload = nodes[index]
        require(op == 15 and args[1:] == (0, old) and payload == b"", "complete kit slice differs")
        changes[index] = (op, handle, (args[0], 0, new), payload)
    changed_handles = {nodes[index][1] for index in PROOF_LITERAL_NODES}
    for op, _, args, _ in nodes:
        if op in (1, 11, 12):
            refs = ()
        elif op in (2, 3, 4, 13, 15, 17):
            refs = args[:1]
        elif op == 6:
            refs = (args[0], args[2])
        elif op in (7, 8, 16):
            refs = args
        else:
            raise ValueError("unexpected operation in complete frozen graph")
        require(not changed_handles.intersection(refs) or op in (7, 8),
                "identity literal has a non-identity consumer")
    result = [changes.get(index, node) for index, node in enumerate(nodes)]
    for index, (old, new) in enumerate(zip(nodes, result, strict=True)):
        require(old[:2] == new[:2] and (old[2] == new[2] or index in (818, 828)),
                "retained operation, handle or unrelated operand changed")
    encoded = encode_graph(published, result)
    require(len(encoded) == len(raw), "retained graph extent changed")
    return encoded


def consumer_graph(raw, old_product, product):
    require(pin(raw) == PREVIOUS[CONSUMER], "complete rank-consumer predecessor differs")
    published, nodes = parse_graph(raw)
    require(published == 2 and len(nodes) == 954
            and nodes[937] == (11, 576, (), b"hia-rank-public-proof.bin")
            and nodes[938] == (17, 577, (576,), b"")
            and nodes[940] == (8, 0, (577, 578), b"")
            and nodes[941] == (13, 579, (576,), b"")
            and nodes[943] == (8, 0, (579, 580), b""), "complete consumer import/comparison domain differs")
    result = list(nodes)
    for index, handle, field in ((939, 578, "bytes"), (942, 580, "sha256")):
        encode = bytes.fromhex if field == "sha256" else lambda value: struct.pack("<Q", value)
        require(nodes[index] == (12, handle, (), encode(old_product[field])), "old consumer identity differs")
        result[index] = (12, handle, (), encode(product[field]))
    return encode_graph(published, result)


def depot_catalog(raw, before, after, *, record_id=1):
    require(type(record_id) is int and record_id in (1, 2), "selected Q2 identity record required")
    marker = ("\nfn f" + str(record_id) + "(").encode()
    require(raw.count(marker) == 1, "one selected record emitter required")
    start = raw.index(marker) + 1
    end = raw.index(b"\nend\n", start) + len(b"\nend\n")
    body = original = raw[start:end]
    def words(value):
        return (value["bytes"], *struct.unpack("<4Q", bytes.fromhex(value["sha256"])))
    for variable, old, new in zip(("v12", "v26", "v30", "v34", "v38"), words(before), words(after), strict=True):
        prefix = ("  " + variable + ':u64 = const() {"value":').encode()
        old_line = prefix + str(old).encode() + b"}\n"
        new_line = prefix + str(new).encode() + b"}\n"
        require(body.count(old_line) == 1, "complete typed Q2 identity differs: " + variable)
        body = body.replace(old_line, new_line, 1)
    require(sum(a != b for a, b in zip(original.splitlines(), body.splitlines(), strict=True)) == 5,
            "Q2 record must change exactly five complete identity constants")
    return raw[:start] + body + raw[end:]


def project(raw, row, *, inverse=False):
    source, target = ("after", "before") if inverse else ("before", "after")
    require(pin(raw) == row[source], "complete source relation endpoint differs")
    old_offset, old_hex, new_hex = (("new_offset", "new_hex", "old_hex") if inverse
                                   else ("old_offset", "old_hex", "new_hex"))
    at, out = 0, bytearray()
    for edit in row["edits"]:
        offset = edit[old_offset]
        prior, current = bytes.fromhex(edit[old_hex]), bytes.fromhex(edit[new_hex])
        require(at <= offset <= len(raw) and raw[offset:offset + len(prior)] == prior,
                "complete source edit preimage differs")
        out += raw[at:offset] + current
        at = offset + len(prior)
    out += raw[at:]
    result = bytes(out)
    require(pin(result) == row[target], "complete source relation image differs")
    return result


def relation(before, after, *, graph=False, metadata_file=False):
    edits = []
    if graph:
        old_count, old_nodes = parse_graph(before)
        new_count, new_nodes = parse_graph(after)
        require(old_count == new_count and len(old_nodes) == len(new_nodes), "graph operation count changed")
        at = 24
        for old, new in zip(old_nodes, new_nodes, strict=True):
            require(old[:2] == new[:2] and len(old[2]) == len(new[2]) and len(old[3]) == len(new[3]),
                    "retained graph operation shape changed")
            if old[2] != new[2]:
                require(old[0] == 15, "only declared kit-prefix slice operands may change")
                edits.append({"old_offset": at + 32, "new_offset": at + 32,
                              "old_hex": struct.pack("<" + "Q" * len(old[2]), *old[2]).hex(),
                              "new_hex": struct.pack("<" + "Q" * len(new[2]), *new[2]).hex()})
            payload_at = at + 32 + 8 * len(old[2])
            if old[3] != new[3]:
                require(old[0] == 12, "only declared typed identity literal payloads may change")
                edits.append({"old_offset": payload_at, "new_offset": payload_at,
                              "old_hex": old[3].hex(), "new_hex": new[3].hex()})
            at = payload_at + len(old[3])
    elif metadata_file:
        edits = [{"old_offset": 0, "new_offset": 0, "old_hex": before.hex(), "new_hex": after.hex()}]
    else:
        old, new = before.splitlines(keepends=True), after.splitlines(keepends=True)
        old_offsets, new_offsets = [0], [0]
        for line in old:
            old_offsets.append(old_offsets[-1] + len(line))
        for line in new:
            new_offsets.append(new_offsets[-1] + len(line))
        for kind, a, b, c, d in SequenceMatcher(a=old, b=new, autojunk=False).get_opcodes():
            if kind != "equal":
                edits.append({"old_offset": old_offsets[a], "new_offset": new_offsets[c],
                              "old_hex": b"".join(old[a:b]).hex(), "new_hex": b"".join(new[c:d]).hex()})
    row = {"before": pin(before), "after": pin(after), "edits": edits}
    require(edits and project(before, row) == after and project(after, row, inverse=True) == before,
            "complete forward and inverse source relation differ")
    return row


def generate(previous, read):
    require(type(previous) is dict and set(previous) == set(PATHS), "complete five-source predecessor required")
    for path, raw in previous.items():
        require(pin(raw) == PREVIOUS[path], "complete predecessor identity differs: " + path)
    construction, calls, consumers, products = checked_evidence(read)
    old_products = document(previous[METADATA])["current_products"]
    current_metadata = metadata(previous[METADATA], construction, consumers, products)
    result = {METADATA: current_metadata,
              GRAPH: proof_graph(previous[GRAPH], previous[METADATA], current_metadata, construction, calls, products),
              CONSUMER: consumer_graph(previous[CONSUMER], old_products["hia-rank-public-proof.bin"], products["hia-rank-public-proof.bin"])}
    for path, product in ((PROOF_CATALOG, "hia-rank-public-proof.bin"),
                          (CONSTRUCTOR_CATALOG, "hia-nominal-constructor")):
        result[path] = depot_catalog(previous[path], old_products[product], products[product])
    result[CONSTRUCTOR_CATALOG] = depot_catalog(
        result[CONSTRUCTOR_CATALOG], old_products["hia-native-scalar-proof"],
        products["hia-native-scalar-proof"], record_id=2)
    relations = {path: relation(previous[path], result[path], graph=path.endswith(".hiastd"),
                               metadata_file=path == METADATA) for path in PATHS}
    value = {"schema": "hepta.hia.current-public-proof-release-sources.v1", "profile": PROFILE,
             "public_predecessor": "257f9665bbd2eb1db3ea2ad0680ced891455d351",
             "public_predecessor_tree": "88b45aef53a65fbd0461f136ad5e4996b7e9d09b",
             "relations": relations, "evidence": EVIDENCE_PINS,
             "proof_graph": {"nodes": 943, "comparisons": 346, "publications": 4,
                             "changed_literal_nodes": list(PROOF_LITERAL_NODES),
                             "changed_kit_slice_nodes": [818, 828],
                             "operation_and_handle_inventory_unchanged": True,
                             "all_other_operands_unchanged": True},
             "rank_consumer_graph": {"nodes": 954, "publications": 2,
                                     "changed_literal_nodes": [939, 942],
                                     "operation_and_operand_inventory_unchanged": True},
             "q2_changed_records": {
                 PROOF_CATALOG: {"record_ids": [1], "identity_constants": 5},
                 CONSTRUCTOR_CATALOG: {"record_ids": [1, 2], "identity_constants": 10}},
             "complete_source_inverse_and_forward_verified": True,
             "native_operations_removed": False, "native_comparisons_removed": False,
             "native_limits_changed": False, "native_source_authority_paths_added": [],
             **{name: False for name in FALSE_CLAIMS}}
    return result, canonical(value)


def predecessors(read):
    raw = read(PROFILE_PATH)
    require(sha256(raw).hexdigest() == PROFILE_SHA256, "complete explicit source profile differs")
    profile = document(raw)
    require(profile["schema"] == "hepta.hia.current-public-proof-release-sources.v1"
            and profile["profile"] == PROFILE and set(profile["relations"]) == set(PATHS),
            "explicit current source profile domain differs")
    current = {path: read(path) for path in PATHS}
    previous = {path: project(current[path], profile["relations"][path], inverse=True) for path in PATHS}
    generated, regenerated_profile = generate(previous, read)
    require(generated == current and regenerated_profile == raw, "complete current author replay differs")
    for path, data in current.items():
        require(read(path) == data, "actual current source changed during selection: " + path)
    require(read(PROFILE_PATH) == raw, "complete source profile changed during selection")
    return previous, profile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    read = lambda name: (root / name).read_bytes()
    if args.check:
        _, profile = predecessors(read)
    else:
        previous = {path: read(path) for path in PATHS}
        generated, raw = generate(previous, read)
        require(sha256(raw).hexdigest() == PROFILE_SHA256, "author output differs from fixed reviewed profile")
        for path, data in {**generated, PROFILE_PATH: raw}.items():
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            require(target.read_bytes() == data, "complete author write readback differs")
        _, profile = predecessors(read)
    print(json.dumps({"profile": PROFILE, "source_relations": len(profile["relations"]),
                      "native_release_graph_executed": False, "whole_native_release_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
