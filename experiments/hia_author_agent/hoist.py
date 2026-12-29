# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check an explicit same-block SSA hoist against independently reconstructed Core."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rename import LIMIT, digest, invoke, pinned, require, wire

IMAGE = "aaef9e999a1f324a26b0ddf655eabcac59e4927b28355bcae0363c79281c1c23"
SOURCE = "b9fd29c50182e10ad0ed6a6f52d1f1e04147935b102248bba1d66e10ffdbf75d"
PURE = frozenset("""
    const int.add.wrap int.sub.wrap int.mul.wrap bit.and bit.or bit.xor bit.not
    compare.eq compare.ne compare.ge compare.gt compare.le compare.lt
    bool.and bool.or bool.not select
""".split())


class Refused(ValueError):
    """A well-formed module can still lie outside this local permutation rule."""


def permit(condition, reason):
    if not condition:
        raise Refused(reason)


def command(fn, moving, before, raw):
    packet = f"hoist {fn} {moving} {before}\n".encode("ascii") + raw
    permit(len(packet) <= LIMIT, "command_bytes")
    return packet


def allowed(op, schema):
    from hepta.hia_opcodes import SCALARS, opcode_spec
    if op["op"] not in PURE or len(op["out"]) != 1:
        return False
    rule = opcode_spec(op["op"], schema)
    return (not rule.traps and not rule.effects and not rule.guards and
            rule.resource_transition == "none" and op["out"][0]["type"] in SCALARS)


class Groups:
    """Associate complete physical lines with operations via the hosted source map."""

    def __init__(self, raw, locations):
        self.ranges = {}
        self.lines = {}
        lines = raw.split(b"\n")
        starts = [0]
        for row in lines[:-1]:
            starts.append(starts[-1]+len(row)+1)
        for node in locations["nodes"]:
            if node["kind"] != "instruction":
                continue
            idx = node["line"] - 1
            require(node["line"] == node["end_line"] and
                    starts[idx] <= node["byte_start"] < node["byte_end"] < starts[idx+1],
                    "instruction line")
            first = idx
            while first and lines[first-1].lstrip(b" \t").startswith(b"#"):
                first -= 1
            self.ranges[node["path"]] = starts[first], starts[idx+1]
            self.lines[node["path"]] = first + 1, idx + 1

    def group(self, fi, bi, oi):
        return self.ranges[f"/functions/{fi}/blocks/{bi}/ops/{oi}"]


def positions(doc, fn, moving, before):
    found = {}
    for fi, function in enumerate(doc["functions"]):
        if function["name"] != fn:
            continue
        for bi, block in enumerate(function["blocks"]):
            for oi, op in enumerate(block["ops"]):
                for out in op["out"]:
                    if out["name"] in (moving, before):
                        found[out["name"]] = fi, bi, oi
    permit(moving in found and before in found, "instruction_results")
    fi, bi, last = found[moving]
    _, block, first = found[before]
    permit(block == bi, "different_blocks")
    permit(first < last, "move_earlier")
    return fi, bi, first, last


def rotate(raw, dest, left, right):
    require(0 <= dest < left < right <= len(raw), "ordered ranges")
    return raw[:dest] + raw[left:right] + raw[dest:left] + raw[right:]


def inverse(candidate, dest, left, right):
    end = dest + right - left
    return candidate[:dest] + candidate[end:right] + candidate[dest:end] + candidate[right:]


def prepare(raw, program, locations, fn, moving, before):
    """Derive a candidate and evidence solely from admitted Core and hosted locations."""
    from hepta.hia_opcodes import SCALARS
    doc = program.as_dict()
    fi, bi, first, last = positions(doc, fn, moving, before)
    block = doc["functions"][fi]["blocks"][bi]
    ops = block["ops"]
    groups = Groups(raw, locations)
    available = {p["name"]: p["type"] for p in block["params"]}
    for op in ops[:first]:
        available.update((out["name"], out["type"]) for out in op["out"])
    dest, _ = groups.group(fi, bi, first)
    prior = dest
    interval = []
    for oi in range(first, last+1):
        op = ops[oi]
        permit(allowed(op, doc["schema"]), "instruction_barrier")
        permit(all(available.get(v) in SCALARS for v in op["args"]),
               "input_not_available" if oi == last else "non_scalar_input")
        left, right = groups.group(fi, bi, oi)
        permit(left == prior, "layout_barrier")
        prior = right
        out, = op["out"]
        interval.append((oi, out["name"], op["op"], left, right))
        if oi < last:
            available[out["name"]] = out["type"]
    # Check the moved instruction again at its requested position, excluding
    # all definitions it would overtake. The others keep their relative order.
    crossed = {row[1] for row in interval[:-1]}
    inputs = ops[last]["args"]
    permit(crossed.isdisjoint(inputs), "input_not_available")
    candidate = rotate(raw, dest, left, right)
    require(candidate != raw and inverse(candidate, dest, left, right) == raw,
            "source round trip")
    evidence = dict(function=fn, block=block["id"], moving=moving, before=before,
                    function_index=fi, block_index=bi, from_op=last, to_op=first,
                    source_span=[left, right], insert_at=dest,
                    candidate_span=[dest, dest+right-left], crossed=last-first,
                    moving_opcode=ops[last]["op"], operands=list(inputs),
                    original_lines=list(groups.lines[f"/functions/{fi}/blocks/{bi}/ops/{last}"]),
                    interval_sha256=digest(wire(interval)))
    return candidate, evidence


def verify_core(program, candidate_program, evidence):
    """Independently rotate the entire Core ops list, then undo it on the reassembly."""
    from hepta.hia_program import verify_program
    fi, bi = evidence["function_index"], evidence["block_index"]
    old, new = evidence["from_op"], evidence["to_op"]
    target = program.as_dict()
    ops = target["functions"][fi]["blocks"][bi]["ops"]
    ops.insert(new, ops.pop(old))
    expected = verify_program(target)
    require(candidate_program.canonical_bytes == expected.canonical_bytes and
            candidate_program.canonical_bytes != program.canonical_bytes, "Core permutation")
    undone = candidate_program.as_dict()
    ops = undone["functions"][fi]["blocks"][bi]["ops"]
    ops.insert(old, ops.pop(new))
    require(verify_program(undone).canonical_bytes == program.canonical_bytes, "inverse Core")


def checked(tool, raw, program, locations, fn, moving, before):
    """Native HIA receives only the exact source and three names."""
    from hepta.hia_agent_assembly import assemble_program
    packet = command(fn, moving, before, raw)
    expected, evidence = prepare(raw, program, locations, fn, moving, before)
    pinned(tool, IMAGE)
    candidate = invoke(tool, packet)
    require(expected == candidate, "native source permutation")
    result = assemble_program(candidate)
    verify_core(program, result, evidence)
    report = dict(schema="hepta.experimental.hia.hoist.v1", source_sha256=digest(candidate),
                  core_sha256=result.sha256, original_sha256=digest(raw),
                  original_core_sha256=program.sha256, evidence=evidence, native_sha256=IMAGE,
                  checked_order=True, exact_inverse=True, executes_input=False,
                  source_written=False, speedup_claimed=False, requires_review=True)
    return candidate, report


if __name__ == "__main__":
    import argparse
    import json
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("tool", type=Path)
    cli.add_argument("function")
    cli.add_argument("moving")
    cli.add_argument("before")
    args = cli.parse_args()
    sys.path.insert(0, str(args.root.resolve(strict=True)))
    from hepta.hia_agent_assembly import assemble_program_with_map
    raw = sys.stdin.buffer.read(LIMIT+1)
    try:
        text, report = checked(args.tool.resolve(strict=True), raw, *assemble_program_with_map(raw),
                               args.function, args.moving, args.before)
        print(json.dumps(dict(**report, source=text.decode()), sort_keys=True, indent=2))
    except Refused as error:
        raise SystemExit(str(error))
