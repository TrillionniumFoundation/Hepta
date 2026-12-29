# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Exercise every admitted operand type, all nine operations and source/Core counterexamples."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from commute import IMAGE, RULE_FILE, argument_spans, certify, select_sites, swap
from commute_rules import INTEGER, EQUALITY, BOOL
from local_edit import IMAGE as EDITOR, preview
from order_compare import representations
from payload_wide import compile_bytes
from rename import COMPILER, digest, pinned, require, wire


def groups():
    from hepta.hia_opcodes import WIDTHS
    records = []
    for typ in (*WIDTHS, "bool"):
        ops = {**(BOOL if typ == "bool" else INTEGER), **EQUALITY}
        for name in ops:
            records.append((name, typ, "bool" if name in EQUALITY else typ))
    require(len(records) == 74, "type inventory")
    for i in range(0, len(records), 16):
        yield records[i:i+16]


def module(schema, cases):
    source = f"hia-asm.v2 hepta.hia.program.v{schema} proof\nexports(f0)\n"
    sites = []
    for i,(op,typ,out) in enumerate(cases):
        source += (f"fn f{i}(x:{typ},right2:{typ}) -> ({out}) effects() entry(entry)\n"
                   f"block entry(*)\n  result:{out} = {op}( x ,\tright2 ) # 左右\n  ret(result)\nend\n")
        sites.append(dict(function=f"f{i}", block="entry", output="result"))
    return source.encode(), sites[::-1]


def run(root, compiler, checker, editor):
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program, assemble_program_with_map, render_assembly
    pins = [(compiler, COMPILER), (checker, IMAGE), (editor, EDITOR)]
    for path,pin in pins:
        pinned(path,pin)
    reports, denied = [], []
    counts, types, rules = Counter(), Counter(), Counter()
    differences = Counter()
    changed_products = 0
    for schema in range(6,10):
        for group in groups():
            author, sites = module(schema, group)
            canonical = render_assembly(assemble_program(author)).encode()
            changes = [dict(site, changes={"args":["right2","x"]}) for site in sites]
            results = []
            for raw in (author,canonical):
                edit = preview(editor, raw, digest(raw), changes)
                candidate, proof = certify(checker, raw, digest(raw), sites, edit["source"].encode())
                require(proof["candidate_core_sha256"] == edit["core_sha256"] and
                        proof["all_other_core_fields_unchanged"], "checked editor comparison")
                counts.update(r["opcode"] for r in proof["sites"])
                types.update(r["arg_type"] for r in proof["sites"])
                rules.update(r["rule"] for r in proof["sites"])
                results.append((candidate, proof))
            require(results[0][1]["candidate_core_sha256"] == results[1][1]["candidate_core_sha256"],
                    "two-surface agreement")
            orders = []
            for text in (author, results[0][0]):
                forms = representations(text, assemble_program(text))
                outputs = [compile_bytes(compiler, packet) for packet in forms.values()]
                require(all(row == outputs[0] and row[0] == 0 for row in outputs),
                        f"assembly mismatch Core {schema}, {group[0]}")
                orders.append(outputs[0][1])
            changed_products += int(orders[0] != orders[1])
            differences[str(len(orders[1])-len(orders[0]))] += 1
            reports.append(dict(schema=schema, sites=len(group), proofs=[digest(wire(p)) for _,p in results],
                                products=[digest(p) for p in orders]))
    old = (HERE/"local-example.hia.inc").read_bytes()
    sites = json.loads((HERE/"commute-example.sites.json").read_bytes())
    after, proof = certify(checker, old, digest(old), sites)
    require(dict(source=after.decode(), proof=proof) == json.loads((HERE/"commute-example.json").read_bytes()),
            "example")
    # These variations all remain independently valid assembly. A semantic
    # identity for a pair of swaps cannot justify another change.
    for label, proposed, reason in (
            ("literal", after.replace(b"const 1 ", b"const 4 "), "other_core_changes"),
            ("module", after.replace(b" adjust\n", b" another\n"), "other_core_changes"),
            ("opcode", after.replace(b"int.add.wrap", b"int.sub.wrap",1), "other_core_changes"),
            ("one_site_only", after.replace(b"int.add.wrap(y,x)", b"int.add.wrap(x,y)"), "other_core_changes"),
            ("unrequested_call_change", after.replace(b"carry(total,y)",b"carry(y,total)"), "other_core_changes"),
            ("comment", after.replace(b"# carry", b"# deferred"), "other_source_changes"),
            ("indent", after.replace(b"  total:",b"    total:"), "other_source_changes"),
            ("line_ending", after.replace(b"\n",b"\r\n"), "other_source_changes")):
        assemble_program(proposed)
        try:
            certify(checker, old, digest(old), sites, proposed)
        except ValueError as exc:
            require(str(exc) == reason, label)
            denied.append([label,reason])
        else:
            raise ValueError(label)
    for name, changes, requested, reason in (
            ("same", [(b" x , one ",b" x , x ")], sites, "distinct_operands"),
            ("subtract", [(b"int.add.wrap",b"int.sub.wrap")], sites, "unsupported_operation"),
            ("duplicate", [], sites*2, "repeated_site"),
            ("wrong_function", [], [dict(sites[0],function="absent")], "unknown_result"),
            ("empty", [], [], "site_count"),
            ("too_many", [], sites*9, "site_count"),
            ("call", [], [dict(function="mix", block="start", output="result")], "unsupported_operation")):
        raw = old
        for a,b in changes:
            raw = raw.replace(a,b)
        assemble_program(raw)
        try:
            certify(checker, raw, digest(raw), requested)
        except ValueError as exc:
            require(str(exc) == reason, name)
            denied.append([name, reason])
        else:
            raise ValueError(name)
    # Confirm that the HIA source operator itself refuses unsupported
    # operations at correctly scoped offsets, independently of the host law.
    example, locations = assemble_program_with_map(old)
    rows = argument_spans(old, locations, select_sites(example.as_dict(), sites))
    for label, changed in (("subtraction", old.replace(b"int.add.wrap", b"int.sub.wrap")),
                           ("repeat_name", old.replace(b"(x,y)", b"(x,x)"))):
        assemble_program(changed)
        try:
            swap(checker, changed, rows)
        except ValueError as exc:
            require(str(exc) == "native_source_refusal", label)
            denied.append([label,str(exc)])
        else:
            raise ValueError(label)
    require(len(rules) == 32 and sum(counts.values()) == 592, "rule coverage")
    for path,pin in pins:
        pinned(path,pin)
    return dict(schema="hepta.experimental.hia.commute-controls.v1", native=IMAGE, rules_sha256=RULE_FILE,
                compiler=COMPILER, editor=EDITOR, checked_modules=2*len(reports), sites=sum(counts.values()),
                operations=counts, operand_types=types, checked_laws=rules, refusals=denied,
                product_pairs=len(reports), product_content_changed=changed_products,
                whole_product_deltas=differences, compiler_calls=6*len(reports),
                ordered_checks=digest(wire(reports)), inputs_executed=False, products_loaded=False,
                backend_equivalence_proved=False, performance_measured=False,
                drivers={n:digest((HERE/n).read_bytes()) for n in
                         ("commute.py", "commute_rules.py", "commute.hepta", "commute.sh", "commute.smt2",
                          "qualify_commute.py", "local_edit.py", "order_compare.py", "payload_wide.py",
                          "local-example.hia.inc", "commute-example.sites.json", "commute-example.json",
                          "rename.py", "bridge.py")})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root","compiler","checker","editor"):
        cli.add_argument(name, type=Path)
    arg = cli.parse_args()
    paths = (arg.root, arg.compiler, arg.checker, arg.editor)
    print(json.dumps(run(*(p.resolve(strict=True) for p in paths)), sort_keys=True, indent=2))
