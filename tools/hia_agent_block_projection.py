"""Explicit agent-side proposal and independent structural check for HIA Core.

The assembler never invokes this tool. A proposal can drop only non-entry
scalar block parameters and the corresponding incoming argument positions.
Every other instruction, effect, block, branch and interface is retained.
"""
from __future__ import annotations

import argparse
from collections import defaultdict, deque
from hashlib import sha256
import json
from pathlib import Path
import sys

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hepta.hia_opcodes import SCALARS
from hepta.hia_program import PRIMITIVE_SCHEMAS, VerifiedProgram, _decode, verify_program


class ProjectionRejected(ValueError):
    pass


def checked(raw):
    # Reject nominal inputs before invoking any nominal owner. Check the
    # same immutable snapshot that passed the bounded decoding step.
    if isinstance(raw,VerifiedProgram) and raw.structured_bytes is not None:
        raise ProjectionRejected("select primitive Core explicitly")
    data, snapshot = _decode(raw)
    if (type(data) is not dict or type(data.get("schema")) is not str
            or data["schema"] not in PRIMITIVE_SCHEMAS):
        raise ProjectionRejected("select primitive Core explicitly")
    return verify_program(snapshot)


def _outgoing(t):
    if t["op"]=="branch":
        return (t["then"],t["else"])
    if t["op"]=="jump":
        return (t,)
    return ()


def propose(raw):
    """Compute a least fixed point of demanded scalar edge positions."""
    candidate = checked(raw).as_dict()
    for f in candidate["functions"]:
        blocks = {b["id"]:b for b in f["blocks"]}
        pending = deque()
        consumers = defaultdict(list)
        for b in f["blocks"]:
            name = b["id"]
            term = b["term"]
            needed = {v for op in b["ops"] for v in op["args"]}
            if term["op"]=="branch":
                needed.add(term["cond"])
            if term["op"]=="ret":
                needed.update(term["values"])
            params = {p["name"]:i for i,p in enumerate(b["params"])}
            for i,p in enumerate(b["params"]):
                if name==f["entry"] or p["type"] not in SCALARS or p["name"] in needed:
                    pending.append((name,i))
            for edge in _outgoing(term):
                for slot,arg in enumerate(edge["args"]):
                    if arg in params:
                        consumers[edge["target"],slot].append((name,params[arg]))
        live = set()
        while pending:
            target = pending.popleft()
            if target not in live:
                live.add(target)
                pending.extend(consumers.get(target,()))
        for name,b in blocks.items():
            b["params"] = [p for i,p in enumerate(b["params"]) if (name,i) in live]
            for edge in _outgoing(b["term"]):
                edge["args"] = [a for i,a in enumerate(edge["args"]) if (edge["target"],i) in live]
    return checked(candidate)


def verify_projection(original, edited):
    """Recover order-preserving projections from two independently verified inputs.

    No proposal, liveness set or caller-supplied position map is trusted.
    Equality of a replay from the original rejects all additional edits.
    """
    before, after = checked(original), checked(edited)
    replay = before.as_dict()
    actual = after.as_dict()
    removed = edges = reduced = maximum = total = 0
    try:
        for source, dest in zip(replay["functions"],actual["functions"],strict=True):
            selections = {}
            for b,candidate in zip(source["blocks"],dest["blocks"],strict=True):
                params, kept = b["params"], candidate["params"]
                indices = []
                for index, declaration in enumerate(params):
                    if len(indices)<len(kept) and kept[len(indices)]==declaration:
                        indices.append(index)
                    elif b["id"]==source["entry"] or declaration["type"] not in SCALARS:
                        raise ProjectionRejected("entry or resource slot deleted")
                if len(indices)!=len(kept):
                    raise ProjectionRejected("parameter insertion, rename, reorder or type change")
                removed += len(params)-len(indices)
                total += len(params)
                maximum = max(maximum,len(params))
                reduced = max(reduced,len(indices))
                selections[b["id"]] = indices
                b["params"] = [params[i] for i in indices]
            # This pass is independent of the proposal's dataflow algorithm.
            for b in source["blocks"]:
                term = b["term"]
                if term["op"] in ("ret","trap"):
                    continue
                for name in (("then","else") if term["op"]=="branch" else (None,)):
                    edge = term[name] if name else term
                    prior = edge["args"]
                    edge["args"] = [prior[index] for index in selections[edge["target"]]]
                    edges += len(prior)-len(edge["args"])
    except ValueError as exc:
        raise ProjectionRejected("invalid block or function projection") from exc
    # A separately checked candidate has no use of any removed formal.
    # Compare canonical bytes to distinguish even boolean and integer literals.
    if checked(replay).canonical_bytes!=after.canonical_bytes:
        raise ProjectionRejected("edit outside projected parameter and argument positions")
    return {"schema":"hepta.hia.block-parameter-projection.v1", "source":before.sha256,
            "candidate":after.sha256, "original_parameters":total, "removed_parameters":removed,
            "removed_edge_arguments":edges, "max_before":maximum, "max_after":reduced,
            "same_operations_and_control_flow":True, "all_resource_slots_preserved":True,
            "checker":sha256(Path(__file__).read_bytes()).hexdigest(),
            "machine_code_equivalence_proved":False}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cmds = cli.add_subparsers(dest="mode",required=True)
    cmds.add_parser("propose").add_argument("base",type=Path)
    command = cmds.add_parser("check")
    command.add_argument("base",type=Path)
    command.add_argument("candidate",type=Path)
    args = cli.parse_args()
    raw = args.base.read_bytes()
    if args.mode=="propose":
        candidate = propose(raw)
        verify_projection(raw,candidate.canonical_bytes)
        sys.stdout.buffer.write(candidate.canonical_bytes)
    else:
        print(json.dumps(verify_projection(raw,args.candidate.read_bytes()),sort_keys=True))


if __name__=="__main__":
    main()
