"""Read-only HIA context planning. Never emits, maps, or dispatches a candidate.

The caller supplies the surrounding reduction and memory contract. Operations
are derived from verified SSA. Candidate identities bind existing reference
products, not execution permission or a proof about the caller's memory.
"""
from __future__ import annotations

import argparse
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

if __name__ == "__main__" and not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import HIAProgramRejected

REQUEST = "hepta.hia.context-request.v1"
RESULT = "hepta.hia.context-plan.v1"
TARGET = "x86_64-unknown-linux-gnu"
ABI = "sysv-gnu"
DIRECTORY = Path(__file__).resolve().parents[1] / "experiments" / "hia_portable_agent"
REPORTS = {
    "check-loop.json": "5cd0a2a9dec02fac02acc79048838c6e411f91d6ff76494b70e06e035093d57d",
    "packed-static.json": "211d661aecea93869fd84bbac9065bc03fe4e738f08f635ac31a5e3740884616",
    "wide-static.json": "18e588a681537f9ef8a7bc732f32b4960e674313716f595ba4b599b66ac68e60",
    "sad-static.json": "1bdf2c7240ff869406084b5943aadbf281ced1f5ee09afb020c2f14c3e035c2c",
}
REQUIRED = {
    "serial": (), "split": (), "packed": ("sse2",),
    "avx2": ("avx2",), "avx512": ("avx2", "avx512f"),
    "sad_one": ("avx2", "avx512f", "avx512bw"),
    "sad_four": ("avx2", "avx512f", "avx512bw"),
}
SAFETY = dict(fallback="original", execution_authorized=False, replacement_enabled=False)


class ContextRejected(ValueError):
    """Unsupported or malformed input. No candidate may be used."""


def _need(ok, reason):
    if not ok:
        raise ContextRejected(reason)


def _hash(raw):
    return sha256(raw).hexdigest()


def _wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def _fields(obj, names):
    _need(type(obj) is dict and set(obj) == set(names.split()), "unexpected_fields")


def _int(n, low, high):
    return type(n) is int and low <= n <= high


def _text(s, limit):
    return type(s) is str and 0 < len(s) <= limit and s.isascii() and s.isprintable()


@lru_cache(maxsize=1)
def _catalog():
    # Each file must be the exact public experiment record. No user paths,
    # mutable operator definitions, environment variables or network access.
    def read(name):
        with (DIRECTORY / name).open("rb") as f:
            raw = f.read(1 << 20)
            _need(not f.read(1) and _hash(raw) == REPORTS[name], "unverified_reference")
        return json.loads(raw)

    scalar, packed, wide, sad = (read(name) for name in REPORTS)
    compiler = wide["compiler"]
    linker = scalar["identities"]["link"]["program"]
    _need(compiler == packed["compiler"] == sad["compiler"] and linker == sad["linker"],
          "tool_identity")
    index = {}

    def add(key, report, emitter, packet, artifacts):
        _need(key not in index, "duplicate_reference")
        # Only immutable strings are retained. Caller mutation of one result
        # must never bleed into a later plan or timing key.
        index[key] = _wire(dict(report=report, report_sha256=REPORTS[report], compiler=compiler,
                                emitter=emitter, linker=linker, packet=packet,
                                object_sha256=artifacts[0], image_sha256=artifacts[1],
                                text_sha256=artifacts[2]))

    def packet(plan, width, strategy):
        signs = plan[1::2].encode("ascii")
        head = bytes([width, 0, strategy, len(signs)+1])
        return (head + signs.ljust(5, b"\0") + b"fold_loop").hex()

    for p, w, mode, k, *values in scalar["records"]:
        if mode == 0:
            add((p, w, ("serial", "split")[k]), "check-loop.json",
                scalar["identities"]["emit"]["program"], packet(p, w, k), values)
    for p, w, *values in packed["checked"]["records"]:
        add((p, w, "packed"), "packed-static.json",
            packed["checked"]["identities"][0]["program"], packet(p, w, 2), values)
    for p, w, bits, msg, *values in wide["wide"]["products"]:
        _need(msg == packet(p, w, {256: 3, 512: 4}[bits]), "wide_packet")
        add((p, w, {256: "avx2", 512: "avx512"}[bits]), "wide-static.json",
            wide["wide_emitter"], msg, values)
    for r in sad["products"]:
        name = {1: "sad_one", 4: "sad_four"}[r["unroll"]]
        add(("sad", 64, name), "sad-static.json", sad["emitter"], r["packet"],
            (r["object"], r["image"], r["text"]))
    _need(len(index) == 598, "reference_coverage")
    return index, sad["pixel"]


def _source(term):
    source = term["source"]
    _need(type(source) is str and source.isascii() and 0 < len(source) <= 16384, "ascii_source")
    try:
        core = assemble_program(source)
    except HIAProgramRejected as exc:
        raise ContextRejected("invalid_assembly") from exc
    doc = core.as_dict()
    _need(doc["schema"] == "hepta.hia.program.v8" and doc.get("exports") == ["combine"]
          and len(doc["functions"]) == 1, "one_v8_combine")
    fn, = doc["functions"]
    _need(fn["name"] == "combine" and fn["effects"] == [] and len(fn["blocks"]) == 1,
          "pure_single_block")
    return core.sha256, _hash(source.encode("ascii")), fn


def _fold(fn):
    params = fn["params"]
    block, = fn["blocks"]
    ops = block["ops"]
    _need(fn["returns"] in (["u32"], ["u64"]) and 2 <= len(params) <= 6 and
          all(p["type"] == fn["returns"][0] for p in params) and
          block["id"] == fn["entry"] and block["params"] == params and
          len(ops) == len(params)-1, "typed_fold_signature")
    acc = params[0]["name"]
    signs = [1]
    for op, param in zip(ops, params[1:], strict=True):
        _need(op["op"] in ("int.add.wrap", "int.sub.wrap") and op["attrs"] == {} and
              op["args"] == [acc, param["name"]] and len(op["out"]) == 1 and
              op["out"][0]["type"] == fn["returns"][0], "ordered_fold_required")
        acc = op["out"][0]["name"]
        signs.append(1 if op["op"] == "int.add.wrap" else -1)
    _need(block["term"]["op"] == "ret" and block["term"]["values"] == [acc], "last_result")
    return int(fn["returns"][0][1:]), signs


def _records(terms):
    signs, cores, sources = [], [], []
    width = None
    for item in terms:
        _fields(item, "source offset sign")
        at, sign = item["offset"], item["sign"]
        _need(_int(at, 0, 4) and at == len(signs) and sign in ("+", "-") and
              (at != 0 or sign == "+"), "ordered_disjoint_terms")
        identity, source, fn = _source(item)
        w, local = _fold(fn)
        _need(width is None or w == width, "mixed_widths")
        width = w
        # Distribute each outer sign over its verified left fold. This is
        # valid in the unsigned residue ring and only for the final total.
        signs.extend(x if sign == "+" else -x for x in local)
        _need(len(signs) <= 6, "row_extent")
        cores.append(dict(core=identity, offset=at, sign=sign))
        sources.append(source)
    plan = "a" + "".join(("+" if s == 1 else "-") + c for s, c in zip(signs[1:], "bcdef"))
    return plan, width, cores, sources


def _contract(req, pixel):
    c = req["contract"]
    _fields(c, "layout reduction count bytes_readable immutable final_only")
    _need(c["immutable"] is True and c["final_only"] is True, "observable_or_mutable")
    spans, terms = c["bytes_readable"], req["terms"]
    _need(type(spans) is list and all(_int(x, 0, (1 << 63)-1) for x in spans), "input_spans")
    _need(type(terms) is list and 1 <= len(terms) <= 3, "term_count")
    if c["layout"] == "six_u64le_slots":
        _need(c["reduction"] == "stream_sum" and _int(c["count"], 32768, 32768) and
              len(spans) == 1 and spans[0] >= 48*32768, "record_contract")
        return _records(terms)
    _need(c["layout"] == "two_byte_spans" and c["reduction"] == "sum_u64" and
          _int(c["count"], 0, 1 << 24) and len(spans) == 2 and min(spans) >= c["count"]
          and len(terms) == 1, "image_contract")
    _fields(terms[0], "source")
    identity, source, _ = _source(terms[0])
    _need(identity == pixel, "exact_sad_core_required")
    return "sad", 64, [dict(core=identity)], [source]


def _target(req):
    target, work = req["target"], req["workload"]
    _fields(target, "target abi usable_features")
    _need(target["target"] == TARGET and target["abi"] == ABI, "unsupported_abi")
    flags = target["usable_features"]
    _need(type(flags) is list and len(flags) <= 256 and all(_text(s, 64) for s in flags)
          and len(set(flags)) == len(flags), "feature_declaration")
    _fields(work, "cpu calls mod64")
    _need(_text(work["cpu"], 128) and _int(work["calls"], 1, 1 << 40), "workload")
    return sorted(flags)


def _timing(evidence, candidates, calls):
    _fields(evidence, "timing_key pairs_ns setup_ns lookup_ns")
    chosen = [c for c in candidates if c["timing_key"] == evidence["timing_key"]]
    _need(len(chosen) == 1, "stale_timing_key")
    pairs, setup, lookup = (evidence[k] for k in ("pairs_ns", "setup_ns", "lookup_ns"))
    _need(_int(setup, 0, 1 << 62) and _int(lookup, 0, 1 << 62) and type(pairs) is list and
          16 <= len(pairs) <= 256 and all(type(p) is list and len(p) == 2 and
          all(_int(t, 1, 1 << 62) for t in p) for p in pairs), "paired_costs")
    savings = sorted(a-b-lookup for a, b in pairs)
    credit = savings[(len(savings)-1)//4]
    relative = median(Fraction(b+lookup, a) for a, b in pairs)
    use = relative < Fraction(9, 10) and credit > 0 and calls*credit > 2*setup
    return dict(considered=chosen[0]["name"], suggestion=chosen[0]["name"] if use else "original",
                forecast_saving_ns=calls*credit-setup, median_ratio=float(relative),
                measurements_sha256=_hash(_wire(evidence)), measurements_verified=False)


def _plan(req, evidence):
    _fields(req, "schema target contract terms workload")
    _need(req["schema"] == REQUEST, "request_version")
    features = _target(req)
    catalog, pixel = _catalog()
    plan, width, cores, sources = _contract(req, pixel)
    work = req["workload"]
    mods = work["mod64"]
    _need(type(mods) is list and len(mods) == len(req["contract"]["bytes_readable"]) and
          all(_int(x, 0, 63) and (plan == "sad" or x % 8 == 0) for x in mods), "alignment")
    semantic = dict(schema=RESULT, contract=req["contract"], cores=cores, plan=plan, width=width,
                    target=TARGET, abi=ABI)
    semantic_id = _hash(_wire(semantic))
    candidates = []
    for name, required in REQUIRED.items():
        product = catalog.get((plan, width, name))
        if product is None or not set(required).issubset(features):
            continue
        ref = json.loads(product)
        proof_key = _hash(_wire([semantic_id, name, required, ref]))
        timing_key = _hash(_wire([proof_key, features, work]))
        candidates.append(dict(name=name, requires=list(required), reference=ref,
                               proof_key=proof_key, timing_key=timing_key))
    _need(candidates, "unsupported_features")
    cost = dict(suggestion="original") if evidence is None else _timing(evidence, candidates, work["calls"])
    return dict(schema=RESULT, status="candidates", plan=plan, width=width, inputs=cores,
                source_sha256=sources, semantic_key=semantic_id, candidates=candidates, cost=cost,
                proof_scope="Published reference products. Verify the live contract and supplied products separately.",
                **SAFETY)


def plan_context(request, *, evidence=None):
    """Return serializable suggestions only. Unknown contexts retain the original."""
    try:
        return _plan(request, evidence)
    except ContextRejected as exc:
        reason = str(exc)
    except OSError:
        reason = "reference_unavailable"
    return dict(schema=RESULT, status="retain", reason=reason, candidates=[],
                cost=dict(suggestion="original"), **SAFETY)


def _unique(pairs):
    result = {}
    for k, v in pairs:
        _need(k not in result, "duplicate_key")
        result[k] = v
    return result


def read_request(raw):
    """Bounded JSON parser shared by the CLI and optional local clients."""
    _need(type(raw) is bytes and 0 < len(raw) <= 1 << 17, "request_size")
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=_unique,
                          parse_constant=lambda _: _need(False, "finite_numbers"))
    except (ValueError, RecursionError) as exc:
        raise ContextRejected("invalid_json") from exc


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("request", type=Path)
    cli.add_argument("--evidence", type=Path)
    args = cli.parse_args()
    def read(path):
        with path.open("rb") as f:
            return read_request(f.read((1 << 17)+1))
    try:
        plan = plan_context(read(args.request), evidence=read(args.evidence) if args.evidence else None)
    except (ContextRejected, OSError) as exc:
        cli.error(str(exc))
    sys.stdout.buffer.write(_wire(plan)+b"\n")
    return 0 if plan["status"] == "candidates" else 2


if __name__ == "__main__":
    raise SystemExit(main())
