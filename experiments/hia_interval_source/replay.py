"""Offline, exact order-cell proof for the two frozen wsp_terminal_interval sources.

Only this straight-line compare/boolean/select Core is admitted. A comparison
must have a constant truth value on the entire cell or the proof stops.
"""
import argparse
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
import itertools
import json
import os
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
RUNTIME = "560308443a2e274e591177b2a98c0eec9b8e2003"
ORIGINAL = "a21e9f6bfeb7f84c87303ce949474ac900e61a8c220442221673db79f44ac81a"
CANONICAL = "10401d7b61d6707e4a54703cf944ba95cbbc29468e22bd5ce08a68b95be52c74"
EDGE = "da9ec09db19082653d95e6ec28c45e0bdeea2a2ef06927ea3fc18eab58ce7b48"
N = 1 << 64
SIGN = 1 << 63
HALF = 0x3fe0000000000000
ONE = 0x3ff0000000000000
PARAMS = ("parent_action", "lower_bits", "upper_bits")
NAME = "wsp_terminal_interval"


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def pinned(name, expected):
    raw = (HERE / name).read_bytes()
    require(digest(raw) == expected, "wrong input: " + name)
    return json.loads(raw)


def ops(doc):
    return doc["functions"][0]["blocks"][0]["ops"]


def rewrite(doc):
    # The input digest fixes the complete outer structure, constants, term
    # and original slices. Only two four-operation runs are replaced.
    require(digest(encode(doc)) == CANONICAL, "original canonical identity")
    changed = deepcopy(doc)
    rows = ops(changed)
    for i, p in ((14, "upper"), (10, "lower")):
        raw_test, minus_zero, valid, normalized = rows[i:i + 4]
        names = [r["out"][0]["name"] for r in rows[i:i + 4]]
        require(names == [p + suffix for suffix in
                          ("_nonnegative", "_minus_zero", "_valid", "_normalized")],
                "unexpected source slice")
        require(raw_test["op"] == "compare.le" and valid["op"] == "bool.or",
                "unexpected original operators")
        valid["op"] = "compare.le"
        valid["args"] = [p + "_normalized", "one_bits"]
        rows[i:i + 4] = [minus_zero, normalized, valid]
    require(len(rows) == 27 and len(ops(doc)) == 29, "rewrite sizes")
    return changed


def render(doc):
    lines = ["hia-asm.v2 hepta.hia.program.v8 " + NAME, "exports(" + NAME + ")",
             "fn " + NAME + "(" + ",".join(p + ":u64" for p in PARAMS)
             + ") -> (u64) effects() entry(entry)", "block entry(*)"]
    for row in ops(doc):
        out, = row["out"]
        suffix = " " + encode(row["attrs"]).decode() if row["attrs"] else ""
        lines.append("  {}:{} = {}({}){}".format(
            out["name"], out["type"], row["op"], ",".join(row["args"]), suffix))
    return ("\n".join(lines + ["  ret(result)", "end", ""])).encode("ascii")


def admit(doc, api):
    n = len(ops(doc))
    name = "interval%d.hepta" % n
    raw = (HERE / name).read_bytes()
    require(raw == render(doc), "source differs from deterministic v2: " + name)
    binary = encode(doc)
    record = {"source": name, "source_sha256": digest(raw), "source_bytes": len(raw),
              "core_sha256": digest(binary), "core_bytes": len(binary), "ops": n}
    if api is None:
        return record, None
    program = api.assemble_program(raw, source_name=name)
    identity = api.canonicalize_assembly(raw, source_name=name, include_provenance=True)
    canonical = api.assemble_program(identity["source"])
    require(program.canonical_bytes == binary == canonical.canonical_bytes and
            identity["core_sha256"] == program.sha256 == digest(binary) and
            identity["source_sha256"] == digest(raw), "official Core round trip")
    locations = identity["normalization_provenance"]
    require(locations["complete"] and locations["core_sha256"] == digest(binary),
            "provenance incomplete")
    indexed = {r["path"]: r for r in locations["nodes"]}
    lines = {}
    for i, row in enumerate(ops(doc)):
        path = "/functions/0/blocks/0/ops/%d" % i
        line = indexed[path]["source"]["line"]
        require(line == i + 5, "source location")
        lines[row["out"][0]["name"]] = line
    record.update(v1_sha256=identity["canonical_source_sha256"],
                  positions_sha256=digest(encode(locations)), lines=lines)
    return record, locations


@dataclass(frozen=True)
class Word:
    tag: str
    lo: int
    hi: int

    def __post_init__(self):
        require(type(self.lo) is int and type(self.hi) is int and
                0 <= self.lo <= self.hi < N, "word outside u64")

    @property
    def width(self):
        return self.hi - self.lo + 1


def constant(n):
    return Word("const", n, n)


def order(x, y, lu):
    """Compare arbitrary inhabitants, never just chosen representatives."""
    require(type(x) is Word and type(y) is Word, "comparison operands")
    if x.hi < y.lo:
        return -1
    if x.lo > y.hi:
        return 1
    if x == y or x.lo == x.hi == y.lo == y.hi:
        return 0
    if x.lo == y.lo and x.hi == y.hi and {x.tag, y.tag} == {"L", "U"}:
        require(lu in (-1, 0, 1), "endpoint relation")
        return lu if x.tag == "L" else -lu
    raise ValueError("unresolved comparison on a non-singleton cell")


def evaluate(doc, words, lu):
    env = dict(zip(PARAMS, words, strict=True))
    for row in ops(doc):
        op = row["op"]
        dst, = row["out"]
        args = [env[name] for name in row["args"]]
        require(dst["name"] not in env, "non-SSA assignment")
        require(op == "const" or row["attrs"] == {}, "extra attributes")
        if op == "const":
            require(not args and set(row["attrs"]) == {"value"}, "constant form")
            value = constant(row["attrs"]["value"])
        elif op in ("compare.le", "compare.lt", "compare.ge", "compare.gt", "compare.eq"):
            x, y = args
            r = order(x, y, lu)
            value = {"compare.le": r <= 0, "compare.lt": r < 0, "compare.ge": r >= 0,
                     "compare.gt": r > 0, "compare.eq": r == 0}[op]
        elif op in ("bool.and", "bool.or"):
            x, y = args
            require(type(x) is bool and type(y) is bool, "boolean operands")
            value = (x and y) if op == "bool.and" else (x or y)
        elif op == "select":
            c, x, y = args
            require(type(c) is bool and type(x) is Word and type(y) is Word,
                    "select operands")
            value = x if c else y
        else:
            raise ValueError("outside the finite proof language: " + op)
        require({"u64": Word, "bool": bool}[dst["type"]] is type(value), "SSA type")
        env[dst["name"]] = value
    term = doc["functions"][0]["blocks"][0]["term"]
    require(term == {"op": "ret", "values": ["result"]}, "wrong terminator")
    result = env["result"]
    require(type(result) is Word and result.width == 1, "nonconstant return")
    return result.lo, env


def partition(tag, cuts):
    bounds = list(cuts)
    require(bounds[0] == 0 and bounds[-1] == N, "incomplete distribution")
    return [Word(tag, left, right - 1) for left, right in zip(bounds, bounds[1:])]


@dataclass(frozen=True)
class Cell:
    words: tuple
    lu: int
    weight: int

    def example(self):
        a, l, u = self.words
        x, y = l.lo, u.lo
        if l.lo == u.lo:
            x += int(self.lu == 1)
            y += int(self.lu == -1)
        require(x <= l.hi and y <= u.hi and (x > y) - (x < y) == self.lu,
                "invalid cell witness")
        return a.lo, x, y


def cells():
    bounds = [0, 1, HALF, HALF + 1, ONE, ONE + 1, SIGN, SIGN + 1, N]
    parents = partition("A", [0, 1, 2, 3, 4, 5, 6, N])
    for a, l, u in itertools.product(parents, partition("L", bounds), partition("U", bounds)):
        if l.lo != u.lo:
            yield Cell((a, l, u), order(l, u, None), a.width * l.width * u.width)
        else:
            m = l.width
            yield Cell((a, l, u), 0, a.width * m)
            if m > 1:
                for lu in (-1, 1):
                    yield Cell((a, l, u), lu, a.width * (m * (m - 1) // 2))


def specification(cell):
    # Class labels describe the IEEE contract. Finite nonnegative binary64
    # encodings below or at ONE are numerically ordered by unsigned bits.
    # Only SIGN encodes the other valid zero.
    a, l, u = cell.words
    if a.lo > 5:
        return 7
    require(a.width == 1, "ambiguous action")
    lower, upper = (constant(0) if w.lo == w.hi == SIGN else w for w in (l, u))
    for w in (lower, upper):
        require(w.hi <= ONE or w.lo > ONE, "validity split")
        if w.lo > ONE:
            return 6
        require(w.hi < HALF or w.lo > HALF or w.lo == w.hi == HALF, "half split")
    if order(lower, upper, cell.lu) > 0:
        return 8
    if a.lo == 4 and lower.lo > HALF:
        return 5
    if a.lo == 5 and upper.hi < HALF:
        return 4
    return a.lo


def ieee(triple):
    # Independent concrete oracle only, outside the universal argument.
    a, l, u = triple
    l, u = struct.unpack("<dd", struct.pack("<QQ", l, u))
    if a > 5:
        return 7
    if not (0 <= l <= 1 and 0 <= u <= 1):
        return 6
    if l > u:
        return 8
    if a < 4:
        return a
    if l > 0.5:
        return 5
    if u < 0.5:
        return 4
    return a


def concrete(doc, triple):
    return evaluate(doc, tuple(constant(x) for x in triple), None)[0]


def analytic_counts():
    def ordered_with_two_zeros(v):
        return (v * v + v + 2) // 2

    v = ONE + 2
    ordered = ordered_with_two_zeros(v)
    below = ordered_with_two_zeros(HALF + 1)
    g = ONE - HALF
    above = g * (g + 1) // 2
    return [ordered] * 4 + [
        ordered - above + below,
        ordered - below + above,
        6 * (N * N - v * v),
        (N - 6) * N * N,
        6 * (v * v - ordered),
    ]


def prove(original, candidate, domain):
    histogram = [0] * 9
    normalized = [0] * 3
    rows = []
    for c in domain:
        baseline, old = evaluate(original, c.words, c.lu)
        proposed, new = evaluate(candidate, c.words, c.lu)
        expected = specification(c)
        require(baseline == proposed == expected, "cell output mismatch")
        # Check the intermediate rewrite even under masked rejection paths.
        for key in new:
            if type(new[key]) is Word:
                require(order(old[key], new[key], c.lu) == 0, "changed value: " + key)
            else:
                require(old[key] is new[key], "changed predicate: " + key)
        relation = order(new["lower_normalized"], new["upper_normalized"], c.lu)
        normalized[relation + 1] += c.weight
        histogram[expected] += c.weight
        witness = c.example()
        require(ieee(witness) == expected and c.weight > 0, "cell witness")
        rows.append({"ranges_inclusive_hex": [["%016x" % w.lo, "%016x" % w.hi]
                                             for w in c.words],
                     "raw_order": c.lu, "normalized_order": relation,
                     "weight": str(c.weight), "result": expected,
                     "witness_hex": ["%016x" % w for w in witness]})
    strict = N * ((N * N - N - 2) // 2)
    require(len(rows) == 504 and sum(histogram) == N ** 3, "coverage count")
    require(normalized == [strict, N * (N + 2), strict], "normalized order count")
    require(histogram == analytic_counts(), "independent output count")
    return histogram, normalized, rows


def edges(original, candidate):
    edge = pinned("EDGE_DOMAIN.json", EDGE)
    actions = [int(x, 16) for x in edge["actions_hex"]]
    endpoints = [int(x, 16) for x in edge["endpoint_words_hex"]]
    hist = [0] * 9
    for triple in itertools.product(actions, endpoints, endpoints):
        expected = ieee(triple)
        require(concrete(original, triple) == concrete(candidate, triple) == expected,
                "public edge disagreement")
        hist[expected] += 1
    require(hist == [67, 67, 67, 67, 90, 44, 1920, 1764, 324], "public counts")
    return hist


MUTATIONS = (
    ("wrong_zero", "lower_normalized", {"args": ["lower_minus_zero", "four", "lower_bits"]}),
    ("reject_negative_zero", "upper_valid", {"args": ["upper_bits", "one_bits"]}),
    ("strict_order", "ordered", {"op": "compare.lt"}),
    ("reverse_order", "ordered", {"args": ["upper_normalized", "lower_normalized"]}),
    ("half_lower", "lower_above_half", {"op": "compare.ge"}),
    ("half_upper", "upper_below_half", {"op": "compare.ge"}),
    ("drop_action", "result", {"args": ["action_valid", "bounds_checked", "bounds_checked"]}),
    ("drop_endpoint", "bounds_checked", {"args": ["bounds_valid", "order_checked", "order_checked"]}),
    ("skip_nonterminal", "selected", {"args": ["terminal", "terminal_choice", "terminal_choice"]}),
    ("tie_to_four", "below_or_parent", {"args": ["upper_below_half", "four", "four"]}),
    ("one_rejected", "upper_valid", {"op": "compare.lt"}),
    ("accept_six", "action_valid", {"args": ["parent_action", "bad_probability"]}),
)


def controls(candidate, domain):
    # Each semantic control needs a concrete, independently observable mismatch.
    examples = {}
    for label, name, patch in MUTATIONS:
        variant = deepcopy(candidate)
        row, = [op for op in ops(variant) if op["out"][0]["name"] == name]
        row.update(patch)
        for c in domain:
            # The proof domain belongs to the two pinned programs. A mutant may
            # introduce a new cut inside an existing cell (e.g. replacing zero
            # with four). Only a concrete counterexample is needed here.
            witness = c.example()
            want = ieee(witness)
            got = concrete(variant, witness)
            if got == want:
                continue
            require(specification(c) == want != got, "bad counterexample")
            examples[label] = {"args_hex": ["%016x" % x for x in witness],
                               "expected": want, "observed": got}
            break
        else:
            raise ValueError("undetected mutation: " + label)

    # Fail closed if the cell cannot decide a comparison, or a new op occurs.
    outside = deepcopy(candidate)
    ops(outside)[-1].update(op="int.add.wrap", args=["four", "five"])
    for label, operation, message in [
        ("unresolved", lambda: order(Word("L", 1, HALF - 1), constant(4), 0),
         "unresolved comparison"),
        ("arithmetic", lambda: evaluate(outside, domain[0].words, domain[0].lu),
         "outside the finite proof language"),
    ]:
        try:
            operation()
        except ValueError as exc:
            require(str(exc).startswith(message), "wrong rejection")
        else:
            raise ValueError("expected a refusal: " + label)
    return examples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--cells", action="store_true", help="include 504 weighted classes")
    output.add_argument("--positions", action="store_true", help="include complete v2/v1 spans")
    output.add_argument("--core", choices=("29", "27"), help="write exact canonical bytes")
    output.add_argument("--source", choices=("29", "27"), help="write deterministic v2")
    parser.add_argument("--hepta", type=Path, help="trusted checkout root if run separately")
    parser.add_argument("--model-only", action="store_true",
                        help="separate standard-library calculation without HIA admission")
    args = parser.parse_args()
    api = None
    if args.model_only:
        require(not (args.positions or args.core or args.source or args.hepta),
                "official assembly required for positions/source/Core output")
    else:
        require(not any(k.startswith(("HIA_", "HEPTA_")) for k in os.environ),
                "clear environment selectors before official assembly")
        root = args.hepta.resolve(strict=True) if args.hepta else HERE.parents[1]
        sys.path.insert(0, str(root))
        from hepta import hia_agent_assembly as api
        require(Path(api.__file__).resolve() == root / "hepta/hia_agent_assembly.py",
                "wrong assembly package")

    original = pinned("INTERVAL_SELECTOR.core.json", ORIGINAL)
    candidate = rewrite(original)
    docs = {"29": original, "27": candidate}
    programs, positions = {}, {}
    for key, doc in docs.items():
        programs[key], positions[key] = admit(doc, api)
    domain = list(cells())
    outputs, relations, rows = prove(original, candidate, domain)
    edge_hist = edges(original, candidate)
    examples = controls(candidate, domain)
    report = {
        "schema": "hia.interval-source.order-cells.v1",
        "runtime": RUNTIME, "input_sha256": ORIGINAL, "edge_sha256": EDGE,
        "programs": programs, "official_assembly": api is not None,
        "machine_code_checked": False, "native_calls": 0,
        "cell_count": len(rows), "cell_table_sha256": digest(encode(rows)),
        "universe": str(N ** 3), "counts_by_result_0_to_8": list(map(str, outputs)),
        "normalized_order_lt_eq_gt": list(map(str, relations)),
        "tested_edge_triples": sum(edge_hist), "edges_by_result_0_to_8": edge_hist,
        "mutation_witnesses": examples, "unsupported_refusals": ["unresolved", "arithmetic"],
    }
    frozen = json.loads((HERE / "counts.json").read_bytes())
    require(set(frozen) == {"cell_count", "counts_by_result_0_to_8",
                            "edges_by_result_0_to_8", "native_calls"} and
            all(report[k] == v for k, v in frozen.items()), "independent fixture")
    if args.cells:
        report["cells"] = rows
    if args.positions:
        report["positions"] = positions
    if args.core:
        sys.stdout.buffer.write(encode(docs[args.core]))
    elif args.source:
        sys.stdout.buffer.write(render(docs[args.source]))
    else:
        print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
