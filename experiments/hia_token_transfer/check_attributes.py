"""Check corrected punctuation and context-specific edges on measured HIA Core."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import attribute
import check_vector as words
from check_vector import C, N, ONE, P, PRIOR, READ, X, ZERO, old, require, run, snapshot, verify, z

NEXT = [z.BitVec("next_byte_"+str(i), 8) for i in range(8)]


def matches(text):
    return z.And(*(actual == literal for actual, literal in zip(X+NEXT, text)))


def mixed_cases(_direct):
    active = (PRIOR & 128) != 0
    prefix_count = C
    prefix = z.BoolVal(True)
    cases = []
    for i, b in enumerate(X):
        repeat = z.And(active, old.name(b))
        blank = old.among(b, b" \n")
        accepted = z.Or(old.first(b), blank, old.among(b, b"(),-:=}"), repeat)
        after = P+i+1
        # The previous word checker demands the exact guard and exact
        # destination position, so attribute always sees at least 24 bytes.
        brace = z.And(b == ord("{"), z.UGE(N-after, 24))
        cases.append((f"stop{i}", z.And(prefix, z.Not(accepted)), {
            "attribute": (brace, (READ, after, prefix_count)),
            "symbol": (z.Not(brace), (READ, after, prefix_count, b)),
        }))
        prefix = z.And(prefix, accepted)
        prefix_count = prefix_count + z.If(z.Or(repeat, blank), ZERO, ONE)
        active = old.name(b)
    pos = P+8
    again = z.UGE(N-pos, 8)
    tail = z.And(z.Not(again), pos != N)
    cases.append(("complete", prefix, {
        "bulk": (again, (READ, pos, prefix_count, active)),
        "done": (pos == N, (prefix_count,)),
        "name": (z.And(tail, active), (READ, pos, prefix_count)),
        "tail": (z.And(tail, z.Not(active)), (READ, pos, prefix_count)),
    }))
    return cases


def references(special):
    refs = verify.contracts()
    j, b = old.first_stop(lambda x: z.Or(old.lower(x), old.digit(x)))
    stop = z.And(z.Or(old.space(b), old.among(b, b"(),:=->*")), z.ULT(P+j+1, N))
    refs["wide"] = (*refs["wide"][:3], stop, *refs["wide"][4:])
    cur = (READ, P, C)
    refs["tail"] = refs["step"]
    refs["step"] = (cur, 1, True, z.UGE(N-P, 8), ("bulk", *cur, ZERO), ("tail", *cur))
    k, end = old.first_stop(old.plain)
    after = P+k+1
    refs["string_span"] = (cur, 8, True, z.And(end == 34, z.UGE(N-after, 8)),
                           ("bulk", READ, after, C+1, ZERO), ("quote_retry", *cur, k))
    refs["bulk"] = ((*cur, PRIOR), 8, True)
    if special:
        word = z.Concat(*reversed(X))
        refs["attribute"] = (cur, 24, True, matches(b'"value":'),
                             ("decimal", READ, P+8, C+3), ("morekeys", READ, P, C+1, word))
        mode = matches(b'"mode":"')
        function = matches(b'"function":"')
        refs["morekeys"] = ((*cur, word), 24, True, z.Or(function, mode),
                            ("string_span", READ, z.If(mode, P+8, P+12), C+2), ("bulk", *cur, ZERO))
        k, _ = old.first_stop(old.digit)
        total = z.If(k == 0, C, C+1)
        refs["decimal"] = (cur, 16, True, z.ULT(k, 7),
                           ("bulk", READ, P+k, total, ZERO), ("number_next", READ, P+k, total))
    return refs


def check(program, special):
    fn, = program.as_dict()["functions"]
    blocks = {b["id"]: b for b in fn["blocks"]}
    extra = ("attribute", "morekeys", "decimal") if special else ()
    rank = ("entry", "finish_name", "symbol", "skip", "rare", "classify", "alnum", "number",
            "number_next", "digit_span", "short_number", "number_look", "check_name", "name",
            "extend", "name_byte", "content", "escaped", "read_escape", "string", "short_string",
            "string_span", "quote_retry", "string_read", "resume", "step", *extra, "bulk", "tail", "wide")
    previous = old.sign, old.expression, old.RANK, words.oracle

    def expression(op, args, attrs, typ, checks):
        if op == "buffer.load.u64.le" and z.eq(args[1], P+8):
            require(args[0] is READ, "changed read loan")
            checks.extend((z.ULE(P, N), z.UGE(N-P, 16)))
            return z.Concat(*reversed(NEXT))
        return previous[1](op, args, attrs, typ, checks)

    try:
        old.sign = lambda b: z.Or(previous[0](b), b == ord("*"))
        old.expression = expression
        old.RANK = rank
        if special:
            words.oracle = mixed_cases
        refs = references(special)
        require(fn["entry"] == "entry" and set(blocks) == set(refs) | words.BATCH, "wrong blocks")
        require(set(rank) | {"done", "bad"} == set(refs) and len(rank) == len(refs)-2, "wrong rank")
        rows = [old.verify(block, refs) for key, block in blocks.items() if key not in words.BATCH]
        return {"core_sha256": program.sha256, "blocks": rows, "word_blocks": sorted(words.BATCH),
                "word_cases": words.check_words(blocks, direct=True)}
    finally:
        old.sign, old.expression, old.RANK, words.oracle = previous


def negatives(assemble):
    tests = [
        ("missing_star", 'both:u64 = const() {"value":7205819881227298304}',
         'both:u64 = const() {"value":7205815483180787200}', "symbol"),
        ("short_attribute", 'pbwidth:usize = const() {"value":24}', 'pbwidth:usize = const() {"value":23}', "stop0"),
        ("wrong_value_total", "int.add.wrap(anum,ainc)", "int.add.wrap(abase,ainc)", "attribute"),
        ("short_function", 'fskip:usize = const() {"value":12}', 'fskip:usize = const() {"value":11}', "morekeys"),
        ("lost_decimal", "select(knosign,kdtotal,kplus)", "select(knosign,kplus,kdtotal)", "decimal"),
    ]
    result = []
    for name, before, after, case in tests:
        program = assemble(attribute.replace(attribute.source(), before, after))
        try:
            check(program, True)
        except ValueError as exc:
            if not str(exc).startswith(case+" sat "):
                raise
        else:
            raise ValueError("missed mutant "+name)
        result.append({"mutation": name, "case": case, "disagreement": "sat", "core_sha256": program.sha256})
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results", type=Path, default=HERE/"results")
    args = p.parse_args()
    identity = json.loads((args.results/"measurements.json").read_bytes())["identity"]
    require(identity["snapshot"] == run.REV, "wrong snapshot")
    with tempfile.TemporaryDirectory(dir=HERE) as scratch:
        tree, _ = snapshot(Path(scratch), core_only=True)
        sys.path.insert(0, str(tree))
        from hepta.hia_agent_assembly import assemble_program
        checked = {}
        for key in ("direct", "context"):
            source = attribute.source(key == "context")
            program = assemble_program(source)
            row = identity["build"]["variants"][key]
            require(row["core_sha256"] == program.sha256
                    and row["source_sha256"] == run.digest(source.encode()), "unmeasured program")
            checked[key] = check(program, key == "context")
        print(json.dumps({"solver": z.get_version_string(), "snapshot": run.REV,
                          "scope": "Core transitions, buffer bounds, checked shifts and cursor progress",
                          "whole_program_equivalence": False, "machine_code_refinement": False,
                          "checker_sha256": {p.name: run.digest(p.read_bytes()) for p in
                                          map(Path, (__file__, old.__file__, verify.__file__, words.__file__))},
                          "checked": checked, "negative_controls": negatives(assemble_program)}, indent=2))


if __name__ == "__main__":
    main()
