# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Select verified swaps only if each pinned whole product of a module gets strictly shorter."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import resource
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from commute import IMAGE, RULE_FILE, RULES, certify
from commute_corpus import candidates
from payload_wide import compile_bytes
from rename import COMPILER, digest, pinned, require, wire
from rename_corpus import BASE, INDEX, inventory


def plans(doc):
    # Keep the earlier coverage-oriented proposal. Also try a size-oriented
    # proposal, placing the last computed scalar before its other operand.
    first, _ = candidates(doc)
    if not first:
        return []
    result = [("first", first)]
    recent = []
    for fn in doc["functions"]:
        for block in fn["blocks"]:
            last = None
            for op in block["ops"]:
                if op["op"] == "const":
                    continue
                if op["op"] in RULES and op["args"][1] == last and op["args"][0] != last:
                    recent.append(dict(function=fn["name"], block=block["id"], output=op["out"][0]["name"]))
                last = op["out"][0]["name"] if len(op["out"]) == 1 else None
                if len(recent) == 16:
                    break
            if len(recent) == 16:
                break
        if len(recent) == 16:
            break
    if recent and sorted(map(wire, recent)) != sorted(map(wire, first)):
        result.append(("right", recent))
    return result


def decide(before, after):
    require(len(after) == len(before) > 0 and
            all(type(n) is int and n > 0 for n in [*before, *after]), "product lengths")
    deltas = [new - old for old,new in zip(before, after, strict=True)]
    if max(deltas) < 0:
        return "smaller"
    if min(deltas) == max(deltas) == 0:
        return "tie"
    if min(deltas) > 0:
        return "larger"
    return "mixed"


def winner(before, choices):
    # A new incumbent must strictly improve every product over the last one.
    current, selected = before, "original"
    for key, trial in choices:
        if decide(current, trial) == "smaller":
            selected, current = key, trial
    return selected, current


def process(task):
    root, inputs, checker, compiler, entry, show = task
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program
    path, pin, profile, status, route, products = entry
    raw = pinned(inputs/path, pin)
    program = assemble_program(raw)
    counters = Counter()
    result = dict(path=path, original_sha256=pin, surface=profile, route=route, tries=[])
    def emit(source):
        outputs = []
        def compile_packet(data):
            code, image = compile_bytes(compiler, data)
            counters.update(compiler_calls=1, compiler_input_bytes=len(data), compiler_output_bytes=len(image))
            return code, image
        if status:
            require(compile_packet(source) == (status, b""), "unwrapped refusal " + path)
            counters["raw_refusals"] += 1
        for prefix, expected, *suffix in products:
            code, image = compile_packet(prefix.encode()+source+"".join(suffix).encode())
            require(code == 0, "unavailable product " + path)
            actual = digest(image)
            require(source != raw or actual == expected, "changed original " + path)
            outputs.append(dict(bytes=len(image), sha256=actual))
        return outputs
    result["products"] = emit(raw)
    before = [p["bytes"] for p in result["products"]]
    choices = []
    texts = {"original":raw}
    for key,sites in plans(program.as_dict()):
        source, evidence = certify(checker, raw, pin, sites)
        require(evidence["exact_source_inverse"] and evidence["all_other_core_fields_unchanged"]
                and evidence["core_sha256"] == program.sha256 and evidence["candidate_sha256"] == digest(source),
                "semantic check " + path)
        counters.update(core_swap_checks=1, swap_sites=len(sites), native_swap_calls=2,
                        native_input_bytes=2*(8+40*len(sites)+len(raw)), native_output_bytes=2*len(raw))
        outputs = emit(source)
        after = [p["bytes"] for p in outputs]
        result["tries"].append(dict(key=key, sites=sites, verdict=decide(before, after), products=outputs,
                                    proof_sha256=digest(wire(evidence)), source_sha256=digest(source)))
        choices.append((key, after))
        texts[key] = source
    selected, sizes = winner(before, choices)
    result.update(chosen=selected, selected_sha256=digest(texts[selected]), cost=counters,
                  savings=[x-y for x,y in zip(before,sizes,strict=True)])
    if show:
        result["selected_source"] = texts[selected].decode()
    return result


def report(rows):
    require(len(rows) == 555 and sum(len(r["products"]) for r in rows) == 564, "coverage")
    original = sum(p["bytes"] for r in rows for p in r["products"])
    cost = sum((r["cost"] for r in rows), Counter())
    records = {}
    methods = {}
    for key in ("first", "right"):
        judged = [(r,t) for r in rows for t in r["tries"] if t["key"] == key]
        differences = [new["bytes"]-old["bytes"] for r,t in judged
                       for old,new in zip(r["products"],t["products"],strict=True)]
        methods[key] = dict(attempted=len(judged), compared_products=len(differences),
                            verdicts=Counter(t["verdict"] for r,t in judged),
                            product_deltas=Counter(str(d) for d in differences),
                            unconditional_delta=sum(differences))
    total, smaller, accepted = 0, 0, 0
    for r in rows:
        if r["chosen"] == "original":
            require(not any(r["savings"]), "original changed")
            continue
        selected, = (t for t in r["tries"] if t["key"] == r["chosen"])
        require(min(r["savings"]) > 0 and selected["verdict"] == "smaller" and
                r["selected_sha256"] == selected["source_sha256"], "selection " + r["path"])
        total += sum(r["savings"])
        smaller += len(r["products"])
        accepted += len(selected["sites"])
        records[r["path"]] = [selected["key"],len(selected["sites"]),
                             sum(p["bytes"] for p in r["products"]),r["savings"]]
    return dict(schema="hepta.experimental.hia.commute-size.v1", revision=BASE, pinned_matrix=INDEX,
                compiler=COMPILER, checker=IMAGE, rules=RULE_FILE, sources=len(rows), original_products=564,
                original_bytes=original, selected_bytes=original-total, saved_bytes=total,
                selected_sources=len(records), strictly_smaller_products=smaller, selected_sites=accepted,
                kept_original=len(rows)-len(records), no_sites=sum(not r["tries"] for r in rows),
                selected_by_method=Counter(r["chosen"] for r in rows),
                selected_by_surface=Counter(r["surface"] for r in rows if r["path"] in records),
                selected_by_route=Counter(r["route"] for r in rows if r["path"] in records),
                attempts=methods, checked_but_not_selected=cost["core_swap_checks"]-len(records),
                cost=cost, ordered_checks=digest(wire(rows)),
                improved_fields=["method","swap_count","combined_original_bytes","savings_by_product"],
                improved=records, inputs_executed=False, products_loaded=False, writes_sources=False,
                machine_equivalence_proved=False, speedup_claimed=False,
                drivers={name:digest((HERE/name).read_bytes()) for name in
                         ("commute_size.py","commute_corpus.py","commute.py","commute_rules.py","commute.hepta",
                          "commute.smt2","rename.py","rename_corpus.py","payload_wide.py","bridge.py")})


def run(root, inputs, refs, checker, compiler, jobs, path=None):
    pinned(checker, IMAGE)
    pinned(compiler, COMPILER)
    records = inventory(refs)
    if path is not None:
        records = [r for r in records if r[0] == path]
        require(len(records) == 1, "unknown source")
    tasks = [(root, inputs, checker, compiler, row, path is not None) for row in records]
    rows = []
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for r in pool.map(process, tasks):
            rows.append(r)
            if len(rows) % 25 == 0:
                print(len(rows), r["path"], r["chosen"], sum(r["savings"]), file=sys.stderr, flush=True)
    pinned(checker, IMAGE)
    pinned(compiler, COMPILER)
    require([r["path"] for r in rows] == [r[0] for r in records], "source order")
    return rows[0] if path is not None else report(rows)


if __name__ == "__main__":
    start = time.perf_counter()
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root","checker","compiler"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--inputs", type=Path)
    cli.add_argument("--references", type=Path, default=HERE.parent / "hia_agent_audit")
    cli.add_argument("--jobs", type=int, choices=range(1,5), default=2)
    cli.add_argument("--one", help="print all candidate checks and selected assembly for a single inventory path")
    arg = cli.parse_args()
    paths = arg.root, arg.inputs or arg.root, arg.references, arg.checker, arg.compiler
    outcome = run(*(p.resolve(strict=True) for p in paths), arg.jobs, arg.one)
    print(json.dumps(outcome, sort_keys=True, separators=(",", ":"), ensure_ascii=False), flush=True)
    used = [resource.getrusage(key) for key in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN)]
    print(json.dumps(dict(jobs=arg.jobs, wall_seconds=time.perf_counter()-start,
                          user_seconds=sum(r.ru_utime for r in used),
                          system_seconds=sum(r.ru_stime for r in used))), file=sys.stderr)
