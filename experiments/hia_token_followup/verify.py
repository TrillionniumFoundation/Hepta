"""Recheck the revised Core block contracts using the original bit-vector semantics."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "hia_token_optimized")]
import check_steps as old
from check_steps import C, N, P, READ, X, run, z
import candidate


def contracts():
    ref = old.contracts()
    cur = (READ, P, C)
    eight = z.UGE(N-P, 8)
    j, _ = old.first_stop(old.name)
    k, _ = old.first_stop(old.digit)
    q, _ = old.first_stop(old.plain)
    # On every predecessor, the first-stop scalar expression q lies in
    # [0,7]. Quantify over that entire range when checking the retry block.
    consumed = z.ZeroExt(61, z.BitVec("quoted_bytes_consumed", 3))
    next_pos = z.If(X[0] == 32, P+1, P)
    ref["name_byte"] = ref["name"]
    ref["name"] = (cur, 1, True, eight, ("extend", *cur), ("name_byte", *cur))
    ref["extend"] = (cur, 8, True, j == 7, ("name", READ, P+j, C), ("step", READ, P+j, C))
    previous = ref["symbol"]
    ref["symbol"] = (*previous[:4], ("skip", *previous[4][1:]), previous[5])
    ref["skip"] = (cur, 1, True, z.ULT(next_pos, N), ("step", READ, next_pos, C), ("done", C))
    ref["short_number"] = ref["number_next"]
    ref["number_next"] = (cur, 0, True, eight, ("digit_span", *cur), ("short_number", *cur))
    ref["digit_span"] = (cur, 8, True, z.ULT(k, 7),
                         ("step", READ, P+k, C), ("number_next", READ, P+k, C))
    ref["string_span"] = (*ref["string_span"][:5], ("quote_retry", *cur, q))
    ref["quote_retry"] = ((*cur, consumed), 8, True, consumed == 7,
                          ("string", READ, P+consumed, C), ("string_read", READ, P+consumed, C))
    return ref


def check(program):
    function, = program.as_dict()["functions"]
    ref = contracts()
    blocks = function["blocks"]
    run.require(function["entry"] == "entry" and {b["id"] for b in blocks} == set(ref), "new block")
    rank = ("entry", "finish_name", "symbol", "skip", "rare", "classify", "alnum", "number",
            "number_next", "digit_span", "short_number", "number_look", "check_name", "name",
            "extend", "name_byte", "content", "escaped", "read_escape", "string", "short_string",
            "string_span", "quote_retry", "string_read", "resume", "step", "wide")
    run.require(set(rank) | {"done", "bad"} == set(ref) and len(rank) == len(ref)-2, "wrong rank")
    # The old checker uses a module-local rank for this exact candidate.
    previous = old.RANK
    try:
        old.RANK = rank
        return [old.verify(block, ref) for block in blocks]
    finally:
        old.RANK = previous


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results", type=Path, default=HERE / "results")
    args = p.parse_args()
    report = json.loads((args.results / "measurements.json").read_bytes())
    run.require(report["revision"] == run.REV, "unexpected source revision")
    measured = report["build"]["variants"]
    raw = candidate.source()
    with tempfile.TemporaryDirectory(dir=HERE) as scratch:
        tree, _ = run.snapshot(Path(scratch))
        sys.path.insert(0, str(tree))
        from hepta.hia_agent_assembly import assemble_program
        for variant in ("extended", "combined"):
            label = measured[variant]["entry"]
            text = candidate.replace(raw, "fn extended_tokens(", "fn " + label + "(")
            program = assemble_program(text)
            run.require(measured[variant]["core_sha256"] == program.sha256 and
                        measured[variant]["source_sha256"] == run.digest(text.encode()), "different candidate")
            if variant == "extended":
                reference_body, = program.as_dict()["functions"]
                rows = check(program)
            else:
                body, = program.as_dict()["functions"]
                run.require(body == dict(reference_body, name=label), "different function body")
        print(json.dumps({"solver": z.get_version_string(), "revision": run.REV,
                          "checker_sha256": run.digest(Path(__file__).read_bytes()),
                          "base_checker_sha256": run.digest(Path(old.__file__).read_bytes()),
                          "scope": "Core block predicates, taken edges, bounds and cursor progress",
                          "checked_sources": {key: measured[key]["core_sha256"]
                                              for key in ("extended","combined")},
                          "whole_program_equivalence": False, "machine_code_refinement": False,
                          "blocks": rows}, indent=2))


if __name__ == "__main__":
    main()
