# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check up to sixteen distinct operand swaps per source against Core and optional frozen product routes."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from commute import IMAGE, RULE_FILE, RULES, certify
from payload_wide import compile_bytes
from rename import COMPILER, digest, pinned, require, wire
from rename_corpus import BASE, INDEX, inventory


def candidates(doc):
    first, later = {}, []
    counts = Counter()
    for fn in doc["functions"]:
        for block in fn["blocks"]:
            for op in block["ops"]:
                name = op["op"]
                if name in RULES and op["args"][0] != op["args"][1]:
                    counts[name] += 1
                    item = dict(function=fn["name"], block=block["id"], output=op["out"][0]["name"])
                    if name not in first:
                        first[name] = item
                    elif len(later) < 16:
                        later.append(item)
    return (list(first.values())+later)[:16], counts


def process(task):
    root, inputs, checker, compiler, entry = task
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program
    path, pin, profile, status, route, products = entry
    raw = pinned(inputs/path, pin)
    program = assemble_program(raw)
    sites, counts = candidates(program.as_dict())
    record = dict(path=path, version=profile, occurrences=counts, changed=len(sites), route=route)
    if not sites:
        return record
    candidate, evidence = certify(checker, raw, pin, sites)
    require(evidence["exact_source_inverse"] and evidence["all_other_core_fields_unchanged"] and
            evidence["core_sha256"] == program.sha256, "source claim")
    record.update(proof_sha256=digest(wire(evidence)), candidate_sha256=digest(candidate),
                  operations=Counter(r["opcode"] for r in evidence["sites"]),
                  types=Counter(r["arg_type"] for r in evidence["sites"]),
                  obligations=Counter(r["rule"] for r in evidence["sites"]))
    if compiler:
        record["products"] = []
        if status:
            require(compile_bytes(compiler, candidate) == (status, b""), "unwrapped refusal " + path)
        for prefix, expected, *suffix in products:
            def emit(text):
                request = prefix.encode()+text+"".join(suffix).encode()
                code, image = compile_bytes(compiler, request)
                require(code == 0, "unavailable product " + path)
                return image
            before, after = emit(raw), emit(candidate)
            require(digest(before) == expected, "original " + path)
            record["products"].append(dict(original=expected, candidate=digest(after), bytes=len(before),
                                           delta=len(after)-len(before), changed=before != after))
    return record


def run(root, inputs, refs, checker, jobs, compiler):
    pinned(checker, IMAGE)
    if compiler:
        pinned(compiler, COMPILER)
    records = inventory(refs)
    tasks = [(root, inputs, checker, compiler, row) for row in records]
    result = []
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for row in pool.map(process, tasks):
            result.append(row)
            if not row["changed"] or len(result) % 25 == 0:
                print(len(result), row["path"], row["changed"], file=sys.stderr, flush=True)
    require(len(result) == 555 and [r["path"] for r in result] == [r[0] for r in records], "coverage")
    pinned(checker, IMAGE)
    changed = [r for r in result if r["changed"]]
    data = dict(schema="hepta.experimental.hia.commute-corpus.v1", revision=BASE, pinned_matrix=INDEX,
                checker=IMAGE, rules=RULE_FILE, sources=len(result),
                exact_changed_modules=len(changed), sites_checked=sum(r["changed"] for r in result),
                matched_versions=Counter(r["version"] for r in changed),
                unchanged=[r["path"] for r in result if not r["changed"]],
                eligible_occurrences=sum((r["occurrences"] for r in result), Counter()),
                checked_operations=sum((r["operations"] for r in changed), Counter()),
                checked_types=sum((r["types"] for r in changed), Counter()),
                checked_laws=sum((r["obligations"] for r in changed), Counter()),
                ordered_source_checks=digest(wire([{k:v for k,v in r.items() if k != "products"} for r in result])),
                inputs_executed=False, writes_sources=False, products_loaded=False,
                machine_equivalence_proved=False, speedup_claimed=False,
                drivers={n:digest((HERE/n).read_bytes()) for n in
                         ("commute.py", "commute.hepta", "commute.sh", "commute_rules.py", "commute_corpus.py",
                          "commute.smt2", "payload_wide.py", "rename.py", "rename_corpus.py", "bridge.py")})
    if compiler:
        pinned(compiler, COMPILER)
        pairs = [p for r in changed for p in r["products"]]
        data.update(compiler=COMPILER, compared_products=len(pairs),
                    original_products_by_route=Counter(r["route"] for r in changed for _ in r["products"]),
                    product_bytes_changed=sum(pair["changed"] for pair in pairs),
                    whole_product_byte_deltas=Counter(str(pair["delta"]) for pair in pairs),
                    unwrapped_refusals=sum(r["route"] != "plain" for r in changed),
                    ordered_product_checks=digest(wire(result)))
    return data


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("checker", type=Path)
    cli.add_argument("--compiler", type=Path, help="also compare the original and changed products")
    cli.add_argument("--inputs", type=Path)
    cli.add_argument("--references", type=Path, default=HERE.parent / "hia_agent_audit")
    cli.add_argument("--jobs", type=int, choices=range(1, 5), default=2)
    arg = cli.parse_args()
    paths = (arg.root, arg.inputs or arg.root, arg.references, arg.checker)
    compiler = arg.compiler.resolve(strict=True) if arg.compiler else None
    outcome = run(*(p.resolve(strict=True) for p in paths), arg.jobs, compiler)
    print(json.dumps(outcome, indent=2, sort_keys=True))
