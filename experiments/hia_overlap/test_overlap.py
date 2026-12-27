"""Regressions on the real pages, including independently admissible changes."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import overlap as o


def refuses(call, expected):
    try:
        call()
    except o.Refused as exc:
        o.need(str(exc) == expected, "wrong identity error: " + str(exc))
        return expected
    raise AssertionError("unbound change accepted: " + expected)


def function(page, name):
    match, = [f for f in page["functions"] if f["name"] == name]
    return match


def call(fn, target):
    match, = [op for _, _, _, t, op in o.sites(fn) if t == target]
    return match


def main():
    args = o.options(argparse.ArgumentParser(description=__doc__)).parse_args()
    report, ledger, pages = o.run(args)
    raw, _, compose, _ = o.fixtures(args.fixtures.resolve(strict=True))
    core, _ = o.policy(args.hepta.resolve(strict=True))
    doc = compose.snapshot(raw)
    index, covers = o.topology(doc)
    o.need(report["whole"]["verify_program"] == {"dict": "E_HIA_LIMIT", "wire": "E_HIA_LIMIT"},
           "whole admission changed")
    o.need(not any(report[k] for k in ("whole_verified_program_issued", "execution_authority",
                                      "backend_invoked", "target_executed")), "scope changed")

    # Rebuild the two sets of actually co-resident endpoints from scratch.
    body_sets, call_sets = [], []
    for raw_page in pages:
        real = json.loads(raw_page)["functions"][:-1]
        present = {f["name"] for f in real}
        body_sets.append(present)
        call_sets.append({(index[f["name"]], j, label, k, index[t])
                          for f in real for j, label, k, t, _ in o.sites(f) if t in present})
    o.need(body_sets[0] | body_sets[1] == set(index) and len(body_sets[0] & body_sets[1]) == 51,
           "overlap bodies")
    o.need([len(c) for c in call_sets] == [1231, 2415] and
           len(call_sets[0] & call_sets[1]) == 269, "overlap calls")
    o.need(Counter(tuple(c[:5]) for c in ledger["calls"]) == Counter(set.union(*call_sets)),
           "site union")
    for record in ledger["calls"]:
        got = [binding[0] for binding in record[-1]]
        want = [i for i, calls in enumerate(call_sets) if tuple(record[:5]) in calls]
        o.need(got == want, "site page mismatch")

    identity, semantic = {}, {}

    def changed(label, i, page, why, *, official=False):
        data = o.wire(page)
        if official:
            o.need(core.verify_program(data).canonical_bytes == data,
                   "expected admissible alternate page")
        reason = refuses(lambda: o.bind_page(data, doc, index, covers[i], i), why)
        identity[label] = dict(reason=reason, separately_admitted=official)

    # All three alternate pages are formally admissible by themselves.
    p = json.loads(pages[1])
    op = function(p, "A_120")["blocks"][0]["ops"][3]
    o.need(op["attrs"] == {"value": 1}, "fixture constant")
    op["attrs"]["value"] = 2
    changed("shared_body", 1, p, "real body", official=True)

    p = json.loads(pages[0])
    args0 = call(function(p, o.ENTRY), "prepare_stage")["args"]
    args0[0], args0[1] = args0[1], args0[0]
    changed("read_argument_permutation", 0, p, "real body", official=True)

    p = json.loads(pages[1])
    p["functions"][-1]["return_loans"] = [None]
    changed("explicit_null_return_loan", 1, p, "witness interface", official=True)

    p = json.loads(pages[1])
    stub = p["functions"][-1]
    stub["params"][0]["name"] = stub["blocks"][0]["params"][0]["name"] = "other"
    changed("formal_name", 1, p, "witness interface")

    p = json.loads(pages[0])
    p["functions"][-1]["effects"].remove("write")
    changed("stub_effect", 0, p, "witness interface")

    p = json.loads(pages[0])
    p["functions"][-1]["blocks"][0]["term"]["code"] = "bounds"
    changed("stub_trap", 0, p, "witness body")

    p = json.loads(pages[0])
    p["functions"].pop(3)
    changed("missing_definition", 0, p, "page inventory")

    p = json.loads(pages[1])
    p["functions"][1:3] = p["functions"][1:3][::-1]
    changed("definition_order", 1, p, "real order")

    p = json.loads(pages[0])
    p["module"] = "not_full_handoff"
    changed("module", 0, p, "page envelope")

    identity["noncanonical"] = refuses(
        lambda: o.bind_page(pages[0] + b"\n", doc, index, covers[0], 0), "page envelope")
    identity["whole_pin"] = refuses(
        lambda: o.bind(raw + b"\n", pages, core, compose), "whole source identity")

    # The official API, independently of the fixed-source identity checks.
    p = json.loads(pages[0])
    call(function(p, o.ENTRY), "approve_stage")["args"].pop()
    semantic["bad_arity"] = o.rejection(core, o.wire(p), "E_HIA_CALL")

    p = json.loads(pages[1])
    function(p, "B_4")["effects"].remove("write")
    semantic["call_effect"] = o.rejection(core, o.wire(p), "E_HIA_EFFECT")

    p = json.loads(pages[1])
    recursive = call(function(p, "B_182"), "B_182")["args"]
    recursive[1] = recursive[0]
    semantic["aliased_exclusive"] = o.rejection(core, o.wire(p), "E_HIA_LOAN")

    print(json.dumps(dict(ledger_sha256=report["ledger_sha256"],
                          identity_refusals=identity, official_refusals=semantic,
                          checked_real_edges=len(ledger["calls"]), native_calls=0),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
