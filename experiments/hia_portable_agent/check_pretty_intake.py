"""Freeze a new intake cohort and qualify seven existing renderer products without retuning."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import ExitStack, nullcontext
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_pretty_preflight as earlier
import pretty_intake_agent as agent
import time_pretty_preflight as session
from profile_pretty_admission import ctl, pd, plan, p, need, digest, wire

SCHEMA = "hepta.hia.pretty-intake.qualification.v1"
PINS = {"time_pretty_preflight.py": "cf2e106507baf436954a7e2cc0f3a2646d99c118",
        "check_pretty_preflight.py": "b2f6708fd3e38c075a256a856b59354a45100517",
        "pretty_intake_agent.py": "8fb2d84f95832b71b825291f4f3e0c48c64bca5e"}
NATIVE = ("hia", "gxx", "clangxx", "rustc", "gxx_simd", "clangxx_simd", "rustc_simd")
SCENARIOS = ("old_spaces", "old_cut", "spaces", "cut", "framed", "pretty", "late", "escaped", "small", "assembly")


def identity():
    for name, pin in PINS.items():
        need(p.oid((HERE/name).read_bytes()) == pin, name)
    session.identity(721801)
    return dict(schema=SCHEMA, script=digest(Path(__file__).read_bytes()), pins=PINS,
                prior=session.QUALIFIED, products=list(NATIVE), scenarios=list(SCENARIOS),
                tree=ctl.TREE, scope="Single-process opt-in admission strategy. Unchanged, previously "
                "qualified HIA, optimized C++/Rust, and hand-vectorized products.")


def grammar():
    from hepta.hia_json_preflight import _preflight_hia_json_reference as reference
    alternate = agent.accelerated(reference)
    def outcome(fn, text, nodes, depth):
        try:
            result = fn(text, max_nodes=nodes, max_depth=depth)
        except (ValueError, OverflowError) as exc:
            return type(exc).__name__, str(exc)
        need(result is None, "preflight result")
        return ("accepted",)
    checks = sha256()
    counts = Counter()
    def rows():
        yield from earlier.examples()
        for left in (0, 1, 2, 3, 62, 63, 64, 65):
            for right in (0, 1, 2, 3, 62, 63, 64, 65):
                for ch in (" ", "\n", "\r", "\t", "\v", "\f", "\u001c", "\u00a0"):
                    for obj in ('{}', '{"x":0}', '{"x":1,"x":1}', '{"k":', '{"x":1,}', '{"" : ""}'):
                        yield ch*left+obj+ch*right, 64, 8
    for text, nodes, depth in rows():
        expected = outcome(reference, text, nodes, depth)
        status = outcome(alternate, text, nodes, depth)
        compact = agent.confirms(text, nodes, depth)
        need(status == expected and (not compact or status == ("accepted",)), "grammar equivalence")
        counts[status[0]] += 1
        counts["compact" if compact else "ordinary"] += 1
        checks.update(wire([text, nodes, depth, status, compact])+b"\n")
    return dict(counts=counts, sha256=checks.hexdigest())


def object_inputs(root, host, work, proof):
    prior = json.loads((HERE/"pretty-preflight-qualified.json").read_bytes())
    need(digest(wire(prior)+b"\n") == session.QUALIFIED, "earlier selection")
    old, second, previous = earlier.inputs(root, host, work, proof)
    need(previous == prior["selection"], "earlier cohort")
    archived = {**old, **second}
    folder = work/"third"
    folder.mkdir()
    third, selection = ctl.select(root, host, folder, archived)
    all_items = [*archived.values(), *third.values()]
    need(len(all_items) == len({row["compact"] for _, _, row in all_items}) == 104 and
         len({path for files, _, _ in all_items for path in files.values()}) == 208, "disjoint cohorts")
    return second, third, selection


def altered(group, raw, expected):
    if group in ("old_spaces", "spaces"):
        return raw+b" "
    if group in ("old_cut", "cut"):
        return raw[:-1]
    if group == "framed":
        return b"\t\r\n "+raw+b" \n\t\r"
    if group == "pretty":
        return expected
    if group == "late":
        return raw[:-1]+b",}"
    if group == "escaped":
        edited = raw.replace(b'"schema":', b'"\\u0073chema":', 1)
        need(edited != raw, "escaped key")
        return edited
    return raw


def examples(root, host, work, proof):
    from hepta.hia_program import HIAProgramRejected
    second, third, selection = object_inputs(root, host, work, proof)
    paths, info = {}, {}
    folder = work/"variants"
    folder.mkdir()
    for group in ("main", *SCENARIOS):
        names = ((plan.NEW["medium"]+plan.NEW["large"]) if group == "main"
                 else plan.NEW["small"] if group == "small" else plan.NEW["medium"])
        paths[group], info[group] = {}, {}
        for name in names:
            files, expected, facts = (second["fresh_"+name] if group.startswith("old_") else third[name])
            action = "import-assembly" if group == "assembly" else "normalize"
            raw = altered(group, files[action].read_bytes(), expected)
            path = folder/(group+"-"+name)
            with path.open("xb") as stream:
                stream.write(raw)
            hint = agent.choose(agent.observe(action, raw))
            error = None
            if group in ("old_cut", "cut", "late"):
                try:
                    p.admit(host, action, path)
                except HIAProgramRejected as exc:
                    error = session.rejection(exc)
                need(error is not None, "expected input refusal")
                expected = None
            else:
                need(p.actual_cli(host, action, path) == expected, "unmodified display "+name)
            with agent.installed() if hint.try_compact else nullcontext():
                try:
                    item = p.admit(host, action, path)
                except HIAProgramRejected as exc:
                    need(session.rejection(exc) == error, "unchanged rejection")
                else:
                    need(error is None and digest(item.canonical_bytes) == facts["compact"], "unchanged Core")
            mode = "refused" if error else "python" if group == "small" else "child"
            paths[group][name] = path, action, expected, error
            info[group][name] = dict(blob=facts["blob"], raw=digest(raw), bytes=len(raw), route=mode,
                                     decision=hint.reason, attempt=hint.try_compact,
                                     confirmed=hint.try_compact and agent.confirms(raw.decode("utf-8"), 262144, 64),
                                     output=None if expected is None else digest(expected), refused=error)
    return paths, info, selection


def location(key, work):
    folder = work/("product-"+key)
    folder.mkdir()
    return folder


def build(key, compiler, bins, work, reference=None):
    folder = location(key, work)
    if key in ("gxx", "clangxx", "rustc"):
        return ctl.base.compile_image(key, None, bins, folder), {}
    return ctl.build(key.removesuffix("_simd"), bins, folder, compiler=compiler, reference=reference)


def images(proof):
    old = ctl.previous()
    return {k: (old["products"][k] if k in ("gxx", "clangxx", "rustc")
                else proof["products"][k.removesuffix("_simd")]) for k in NATIVE}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    ctl.configure(cli)
    opts = cli.parse_args()
    pd.require_cpu()
    host = earlier.profile.host_for(opts.source_root.resolve(strict=True))
    proof, bins = plan.receipt(opts)
    report = identity()
    report["grammar"] = grammar()
    report["images"] = images(proof)
    with TemporaryDirectory(prefix="intake-qualification-") as directory:
        work = Path(directory)
        cases, info, report["selection"] = examples(opts.repo, host, work, proof)
        report["input_sha256"] = digest(wire(info))
        report["routes"] = {g: dict(Counter(x["decision"] for x in items.values())) for g, items in info.items()}
        reference, _, _ = pd.reference_object(host, work)
        for key in NATIVE:
            image, _ = build(key, opts.compiler.resolve(strict=True) if opts.compiler else None,
                             bins, work, reference=reference if opts.replay else None)
            with ExitStack() as stack:
                invoke, _ = ctl.bind(image, work, stack, report["images"][key])
                for group in ("main", "small"):
                    for path, action, expected, error in cases[group].values():
                        need(not error and invoke(path.read_bytes()) == expected, "third cohort "+key)
    raw = wire(report)+b"\n"
    if opts.replay:
        need(raw == opts.replay.read_bytes(), "qualification replay")
    sys.stdout.buffer.write(raw)


if __name__ == "__main__":
    main()
