# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check selected operand swaps in original assembly and the complete primitive Core module."""
import argparse
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from bridge import decode
from commute_rules import RULES, checks, law
from rename import LIMIT, digest, invoke, pinned, require, wire

IMAGE = "22850fc9957ec9652fc0b7003eae221cc4f2f0a42217d3748b912725d83909d5"
RULE_FILE = "150d97bf090483ddff13e47ab576d2b12c6439c4a4868dc6ad5805c42f5a094d"


def obligations():
    document = json.loads(pinned(HERE/"commute-laws.json", RULE_FILE))
    script, table = checks()
    require(document["driver_sha256"] == digest((HERE/"commute_rules.py").read_bytes()) and
            document["script_sha256"] == digest(script) == digest((HERE/"commute.smt2").read_bytes()) and
            document["checks"] == dict(table) and wire(document["operations"]) == wire(RULES),
            "law receipt")
    return document["checks"]


def select_sites(doc, selections):
    require(type(selections) is list and 1 <= len(selections) <= 16, "site_count")
    desired = {}
    for i, item in enumerate(selections):
        require(type(item) is dict and set(item) == {"function", "block", "output"} and
                all(type(v) is str for v in item.values()), "site_fields")
        key = item["function"], item["block"], item["output"]
        require(key not in desired, "repeated_site")
        desired[key] = i
    candidates = []
    for fi, fn in enumerate(doc["functions"]):
        for bi, block in enumerate(fn["blocks"]):
            types = {p["name"]:p["type"] for p in block["params"]}
            for oi, ins in enumerate(block["ops"]):
                for result in ins["out"]:
                    key = fn["name"], block["id"], result["name"]
                    if key not in desired:
                        continue
                    require(ins["op"] in RULES and not ins["attrs"] and
                            len(ins["out"]) == 1 and len(ins["args"]) == 2, "unsupported_operation")
                    a, b = ins["args"]
                    require(a != b and types[a] == types[b], "distinct_operands")
                    rule = law(doc["schema"], ins["op"], types[a], result["type"])
                    candidates.append(dict(site=desired[key], function=key[0], block=key[1], output=key[2],
                                           arg_type=types[a], result_type=result["type"], rule=rule, opcode=ins["op"],
                                           before=[a,b], after=[b,a], index=[fi,bi,oi],
                                           path=f"/functions/{fi}/blocks/{bi}/ops/{oi}"))
                types.update((p["name"],p["type"]) for p in ins["out"])
    require(len(candidates) == len(desired), "unknown_result")
    return candidates


def argument_spans(raw, locations, details):
    from hepta import hia_agent_assembly as asm
    paths = {node["path"]:node for node in locations["nodes"]}
    rows = []
    for site in details:
        path = site["path"]
        ins = paths[path]
        left, right = paths[path+"/args/0"], paths[path+"/args/1"]
        line = raw[ins["byte_start"]:ins["byte_end"]].decode()
        match = asm._INSTRUCTION.fullmatch(line)
        require(match and match[2] == site["opcode"] and
                left["line"] == right["line"] == ins["line"], "instruction spelling")
        pos = ins["byte_start"] + len(line[:match.start(2)].encode())
        a,b,c,d = left["byte_start"],left["byte_end"],right["byte_start"],right["byte_end"]
        require(pos < a < b < c < d <= ins["byte_end"] and
                [raw[a:b].decode(),raw[c:d].decode()] == site["before"], "operand spelling")
        rows.append((pos,a,b,c,d))
    return rows


def swap(tool, raw, spans):
    pinned(tool, IMAGE)
    packet = struct.pack("<Q", len(spans)) + b"".join(struct.pack("<5Q", *r) for r in spans) + raw
    require(len(packet) <= LIMIT, "packet_bytes")
    reference = bytearray(raw)
    prior = 0
    for pos, a,b,c,d in spans:
        require(prior <= pos, "ordered_sites")
        reference[a:d] = raw[c:d] + raw[b:c] + raw[a:b]
        prior = d
    try:
        candidate = invoke(tool, packet)
    except ValueError as exc:
        raise ValueError("native_source_refusal") from exc
    require(reference == candidate and candidate != raw and len(candidate) == len(raw), "native_swap")
    return candidate


def flip(program, records):
    from hepta.hia_program import verify_program
    # Mutating a fresh document leaves every field except the selected
    # argument pairs in that same original snapshot.
    doc = program.as_dict()
    for site in records:
        fi, bi, oi = site["index"]
        op = doc["functions"][fi]["blocks"][bi]["ops"][oi]
        op["args"] = op["args"][::-1]
    return verify_program(doc)


def certify(tool, raw, source_pin, sites, candidate=None):
    from hepta.hia_agent_assembly import assemble_program_with_map
    require(digest(raw) == source_pin, "stale_source")
    checked = obligations()
    before, locations = assemble_program_with_map(raw)
    records = select_sites(before.as_dict(), sites)
    require(all(checked[site["rule"]] == "unsat" for site in records), "missing_law")
    original_positions = argument_spans(raw, locations, records)
    native = swap(tool, raw, original_positions)
    if candidate is None:
        candidate = native
    after, revised_locations = assemble_program_with_map(candidate)
    require(flip(before, records).canonical_bytes == after.canonical_bytes and
            flip(after, records).canonical_bytes == before.canonical_bytes, "other_core_changes")
    require(native == candidate, "other_source_changes")
    inverse = select_sites(after.as_dict(), sites)
    revised_positions = argument_spans(candidate, revised_locations, inverse)
    require(swap(tool, candidate, revised_positions) == raw, "source_inverse")
    pinned(tool, IMAGE)
    for site, rev, old, new in zip(records, inverse, original_positions, revised_positions, strict=True):
        require(site["index"] == rev["index"] and site["rule"] == rev["rule"] and
                site["after"] == rev["before"], "changed_site")
        site.update(original_ranges=[list(old[1:3]),list(old[3:5])],
                    candidate_ranges=[list(new[1:3]),list(new[3:5])])
    proof = dict(schema="hepta.experimental.hia.commutative-swaps.v1",
                 source_sha256=source_pin, candidate_sha256=digest(candidate),
                 core_sha256=before.sha256, candidate_core_sha256=after.sha256,
                 native_checker=IMAGE, rules_sha256=RULE_FILE, sites=records,
                 exact_source_inverse=True, all_other_core_fields_unchanged=True,
                 result_identity="Same typed scalar at each changed operation, for identical input values.",
                 semantics="Primitive Core with fixed-width integers and Booleans",
                 uses_saved_solver_receipt=True, backend_equivalence_proved=False,
                 timing_claimed=False, inputs_executed=False)
    return candidate, proof


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "checker", "sites"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--candidate", type=Path, help="exact proposed source to check, otherwise preview")
    cli.add_argument("--source-sha256")
    arg = cli.parse_args()
    sys.path.insert(0, str(arg.root.resolve(strict=True)))
    data = sys.stdin.buffer.read(LIMIT+1)
    try:
        source, report = certify(arg.checker.resolve(strict=True), data,
                                 digest(data) if arg.source_sha256 is None else arg.source_sha256,
                                 decode(arg.sites.read_bytes()),
                                 arg.candidate.read_bytes() if arg.candidate is not None else None)
        print(json.dumps(dict(source=source.decode(), proof=report), sort_keys=True, indent=2, ensure_ascii=False))
    except ValueError as exc:
        raise SystemExit(str(exc))
