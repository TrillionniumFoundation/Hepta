"""Differential checks and new fixture qualification for an offline JSON preflight experiment."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pretty_preflight as fast
import profile_pretty_admission as profile
from profile_pretty_admission import ctl, plan, p, need, digest, wire

SCHEMA = "hepta.hia.compact-intake.qualification.v1"
PINS = {"profile_pretty_admission.py": "056c95f60dbe3c828e525fa2b802fc125b36d5b9",
        "pretty_preflight.py": "d91e1516b22af17fd64691ee60b16c21bc131db9"}


def identity():
    for key, pin in PINS.items():
        need(p.oid((HERE/key).read_bytes()) == pin, key)
    profile.identity(721701)
    return dict(schema=SCHEMA, script=digest(Path(__file__).read_bytes()), previous=plan.QUALIFIED, sources=PINS,
                host=profile.HOST, tree=ctl.TREE, scope="Fixed compact ASCII subset, fallback to the original "
                "reference on any miss. No stored admission or changes to installations.")


def examples():
    for n in range(5):
        for symbols in product('[]{}":,a-0', repeat=n):
            yield "".join(symbols), 64, 8
    for levels in (0, 1, 2, 8, 63, 64, 65):
        for n in (0, 1, 2, 3, 63, 64, 65, 66, 262144):
            for depth in (0, 1, 2, 62, 63, 64, 65):
                for opening, closing in (("[", "]"), ('{"k":', "}")):
                    yield opening*levels+"0"+closing*levels, n, depth
    for end in (-1, 0, 1):
        yield '"'+("x"*(262142+end))+'"', 262144, 64
    for literal in ('0', '123', '-0', '-73', '00', '01', '+1', '1e3', '1.0', 'false', 'true', 'null',
                    '"é"', '"\\u0061"', '"\\ud800"', '"\\udc00"', '"\\ud800\\udc00"', '"\udfff"',
                    '"a b"', '"a\\nb"', '"\\\\"', '"\\""', '""', '[]', '{}', '{"a":0,"a":1}',
                    '{"a":1,"\\u0061":2}', '{"a":0,"A":1}', '{"":0,"":1}', 'NaN', 'Infinity', '0 0'):
        for a, b in (("", ""), ("[", "]"), ('{"x":', "}"), (" ", "\n")):
            yield a+literal+b, 256, 64
    for byte in range(128):
        q = '"'+chr(byte)+'"'
        yield q, 1, 0
        yield "{"+q+":0}", 2, 1
    rng = random.Random(721719)
    for i in range(4096):
        value = {"k"+str(i): [rng.randint(-10**8, 10**8), None, True, False, {"": "{}[]:,"}],
                 "t": {"k": "a b", "z": [{}, []]}}
        text = json.dumps(value, sort_keys=True, separators=(",", ":"))
        yield text, 32, 8
        j = rng.randrange(len(text))
        yield text[:j]+rng.choice('[]{}:,_"\\a13 -\n')+text[j+1:], 32, 8
        yield text[:j]+text[j+1:], 32, 8


def differential():
    from hepta.hia_json_preflight import _preflight_hia_json_reference as original
    optimized = fast.accelerated(original)
    def observe(fn, text, n, depth):
        try:
            result = fn(text, max_nodes=n, max_depth=depth)
        except (ValueError, OverflowError) as exc:
            return type(exc).__name__, str(exc)
        need(result is None, "preflight return")
        return ("accepted",)
    checks = sha256()
    counts = Counter()
    for text, n, d in examples():
        before = observe(original, text, n, d)
        after = observe(optimized, text, n, d)
        eligible = fast.confirms(text, n, d)
        need(before == after and (not eligible or before == ("accepted",)), "reference mismatch")
        counts[before[0]] += 1
        counts["compact" if eligible else "reference"] += 1
        checks.update(json.dumps([text, n, d, before, eligible], separators=(",", ":")).encode()+b"\n")
    return dict(counts=counts, sha256=checks.hexdigest())


def inputs(root, host, work, proof):
    old_dir, fresh_dir = work/"original", work/"new"
    old_dir.mkdir()
    fresh_dir.mkdir()
    old = ctl.timing_inputs(root, host, old_dir, proof)
    slots, selection = ctl.select(root, host, fresh_dir, old)
    fresh = {"fresh_"+k: v for k, v in slots.items()}
    need(len(old) == 44 and len(fresh) == 30 and not old.keys() & fresh.keys(), "sample identities")
    need(len({path for group in (old, fresh) for files, _, _ in group.values()
              for path in files.values()}) == 148, "distinct file locations")
    need({row["compact"] for _, _, row in old.values()}.isdisjoint(
         row["compact"] for _, _, row in fresh.values()), "distinct compact sets")
    need(len({row["compact"] for _, _, row in {**old, **fresh}.values()}) == 74,
         "fresh and existing samples disjoint")
    return old, fresh, selection


def verify_cases(host, cases):
    from hepta.hia_program import HIAProgramRejected
    def check_wire(raw):
        try:
            item = host[0]._admit_program_input(raw)
            return ("ok", digest(item.canonical_bytes),
                    digest(item.structured_bytes) if item.structured_bytes is not None else None)
        except HIAProgramRejected as exc:
            return ("refused", type(exc).__name__, str(exc), exc.code, exc.location, exc.related_values)

    checks = sha256()
    counts = Counter()
    compact = []
    for name in sorted(cases):
        files, expected, info = cases[name]
        raw = files["normalize"].read_bytes()
        if fast.confirms(raw.decode("utf-8"), 262144, 64):
            compact.append(name)
        for action, path in files.items():
            with fast.installed():
                need(p.actual_cli(host, action, path) == expected, "same actual CLI")
            counts["stdout"] += 1
        wrong = json.loads(raw)
        wrong["schema"] = "unsupported"
        duplicate = b'{"schema":"duplicate",'+raw[1:]
        for i, item in enumerate((raw, raw+b"\n", raw[:-1], duplicate, wire(wrong))):
            before = check_wire(item)
            with fast.installed():
                after = check_wire(item)
            need(before == after and (before[0] == "ok") == (i < 2), "wire and error "+name)
            if i == 0:
                need(before[1] == info["compact"], "exact canonical")
            counts[before[0]] += 1
            checks.update(wire([name, i, before])+b"\n")
    return dict(counts=counts, compact=compact, sha256=checks.hexdigest())


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source-root", type=Path, required=True)
    cli.add_argument("--repo", type=Path, required=True)
    cli.add_argument("--replay", type=Path)
    opts = cli.parse_args()
    host = profile.host_for(opts.source_root.resolve(strict=True))
    report = identity()
    raw = (HERE/"pretty-vector-qualified.json").read_bytes()
    need(digest(raw) == plan.QUALIFIED, "prior receipt")
    report["grammar"] = differential()
    with TemporaryDirectory(prefix="pretty-intake-") as directory:
        old, fresh, report["selection"] = inputs(opts.repo, host, Path(directory), json.loads(raw))
        report["established"] = verify_cases(host, old)
        report["fresh"] = verify_cases(host, fresh)
    raw = wire(report)+b"\n"
    if opts.replay:
        need(opts.replay.read_bytes() == raw, "grammar and fresh fixtures")
    sys.stdout.buffer.write(raw)


if __name__ == "__main__":
    main()
