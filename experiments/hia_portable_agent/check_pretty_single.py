"""Reject late format errors at the first error in one optional grammar pass."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import nullcontext
from hashlib import sha256
import json
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_pretty_intake as check
import pretty_intake_single as single
from check_pretty_intake import agent, earlier, session, ctl, plan, p, need, wire, digest

SCHEMA = "hepta.hia.pretty-single.qualification.v1"
PREVIOUS = "e18f304f87de6105ece69e328466b7d93df33b9dcd3f4e45adefb2ab07828a93"
PINS = {"check_pretty_intake.py": "9f426f929ee53ef4847b73f43a1812d046c22f17",
        "pretty_intake_single.py": "45e17de71ffc2c70028e608ceff3598555e44a95",
        "time_pretty_intake.py": "55123bb26edd7a4c5c33764f0a09ef8094ae30c3"}
# Append each independently constructed suffix immediately before the final brace.
# All have the same apparent object boundaries and reach the previous compact route.
ERRORS = {"duplicate": b',"schema":0', "colon": b',"tail"0', "separator": b',"tail":[1 2]',
          "array": b',"tail":[1,]', "string": b',"tail":"open', "number": b',"tail":00',
          "missing": b',"tail":', "extra": b'}', "nested": b',"tail":{"x":1,}',
          "depth": b',"tail":'+b"["*65+b"0"+b"]"*65}
ORDINARY = ("medium", "large")
AUX = ("late", "escaped", "framed", "cut", "pretty", "assembly")
GROUPS = (*ORDINARY, *AUX, *ERRORS)


def identity():
    for k, pin in PINS.items():
        need(p.oid((HERE/k).read_bytes()) == pin, k)
    check.identity()
    return dict(schema=SCHEMA, script=digest(Path(__file__).read_bytes()), pins=PINS, prior=PREVIOUS,
                errors={k: v.hex() for k, v in ERRORS.items()}, groups=list(GROUPS),
                scope="Fixed observations and decisions. ASCII preflight inside the declared profile "
                      "performs one grammar traversal. Unsupported inputs use the original scanner once. "
                      "All subsequent checks are unchanged.")


def diagnostic_rows():
    yield from check.earlier.examples()
    for margins in ("", " ", "\t", "\r", "\n", " \r\n\t"):
        for token in ("", "{", "}", "[", "]", "1", "1.", "01", "false", "null", "-999", '"a"',
                      '"\\t"', '"\\""', '"\\"', '"\\', '"\\x"', '"\\u"', '"\\u1z00"', '"\\u000d"',
                      '"\\ud801"', '"\\ud801\\udffd"', '"\\ud801\\u1010"', '"\\udc00"',
                      '"\\ud800\\uZYXK"', '"a\tb"', '"\\u0000"', '"\\u005c\\\\"', '"\\u0061"',
                      '"\\u00e7"', '"\\u007F"', '"x'*3, "[]", "{}", "[[]]", "{,}", "[,]"):
            for left, right in (('{"x":', '}'), ('{"x":0,', ':1}'), ('{"a":0,', ' 0}'),
                                ('{"a":', ',}'), ('{"x":[', ']}'), ('', '')):
                for nodes, depth in ((1, 0), (2, 1), (32, 8)):
                    yield margins+left+margins+token+margins+right+margins, nodes, depth
    rng = random.Random(721957)
    corpus = ('[]{}":,012x\\- fnt', '["]a\tt\r\nu\\A10{}:', '"\\u0123abcdefXX89', 'ttruefalsenull00-1')
    for i in range(8192):
        fragment = "".join(rng.choices(corpus[i % 4], k=rng.randrange(1, 20)))
        yield '{"real":[null,{"k":1}],"end":'+fragment+'}', 32, 8
        yield '{"a":null,"'+fragment+'":0}', 32, 8
        yield '{"a":null,"z":"'+fragment+'"}', 32, 8


def observe(fn, text, nodes=262144, depth=64):
    try:
        status = fn(text, max_nodes=nodes, max_depth=depth)
    except (OverflowError, ValueError) as exc:
        return [type(exc).__name__, str(exc)]
    need(status is None, "return")
    return ["ok"]


def differential(reference):
    calls = 0
    def fallback(*args, **kwargs):
        nonlocal calls
        calls += 1
        return reference(*args, **kwargs)
    candidate = single.accelerated(fallback)
    ledger = Counter()
    report = sha256()
    for text, nodes, depth in diagnostic_rows():
        original = observe(reference, text, nodes, depth)
        before = calls
        observed = observe(candidate, text, nodes, depth)
        require_fallback = not single.eligible(text, nodes, depth)
        need(observed == original and calls == before+int(require_fallback), "exact error order")
        ledger[original[0]] += 1
        report.update(wire([text, nodes, depth, original, require_fallback])+b"\n")
    return dict(outcomes=ledger, original_calls=calls, sha256=report.hexdigest())


def fixtures(opts, host, work, proof):
    from hepta.hia_json_preflight import _preflight_hia_json_reference as reference
    from hepta.hia_program import HIAProgramRejected
    raw = (HERE/"pretty-intake-qualified.json").read_bytes()
    conf = json.loads(raw)
    need(digest(raw) == PREVIOUS and all(wire(conf[k]) == wire(v) for k, v in check.identity().items()),
         "previous identities")
    known, info, selected = check.examples(opts.repo, host, work, proof)
    need(selected == conf["selection"] and digest(wire(info)) == conf["input_sha256"], "previous inputs")
    folder = work/"late-cases"
    folder.mkdir()
    cases, meta = {}, {}
    def never(*args, **kwargs):
        raise AssertionError("unexpected second traversal")
    verify = single.accelerated(never)
    for group in GROUPS:
        cases[group], meta[group] = {}, {}
        source = known[group] if group in AUX else known["main"]
        for key, (path, action, expected, refusal) in source.items():
            if group in ORDINARY and not key.startswith(group+"_"):
                continue
            payload = path.read_bytes()
            if group in ERRORS:
                need(payload.endswith(b"}"), "object end")
                payload = payload[:-1]+ERRORS[group]+b"}"
                path = folder/(group+"-"+key)
                with path.open("xb") as out:
                    out.write(payload)
                expected = None
                try:
                    p.admit(host, action, path)
                except HIAProgramRejected as exc:
                    refusal = session.rejection(exc)
                need(refusal is not None, "fresh rejection "+group)
            decision = agent.choose(agent.observe(action, payload))
            diag = None
            if decision.try_compact:
                text = payload.decode()
                need(single.eligible(text, 262144, 64), "declared domain")
                diag = observe(reference, text)
                need(observe(verify, text) == diag, "direct scanner outcome and cause")
            if group in ERRORS or group == "late":
                need(diag is not None and diag[0] != "ok", "preflight must reject")
            with single.installed() if decision.try_compact else nullcontext():
                try:
                    item = p.admit(host, action, path)
                except HIAProgramRejected as exc:
                    need(session.rejection(exc) == refusal, "exact structured rejection")
                else:
                    need(refusal is None and p.reference(item.as_dict()) == expected and
                         p.actual_cli(host, action, path) == expected, "unchanged output")
            cases[group][key] = path, action, expected, refusal
            meta[group][key] = dict(payload=digest(payload), attempt=decision.try_compact,
                                    reason=decision.reason, diagnostic=diag, refusal=refusal,
                                    output=None if expected is None else digest(expected))
    return cases, meta


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source-root", type=Path, required=True)
    cli.add_argument("--repo", type=Path, required=True)
    cli.add_argument("--replay", type=Path)
    opts = cli.parse_args()
    host = earlier.profile.host_for(opts.source_root.resolve(strict=True))
    from hepta.hia_json_preflight import _preflight_hia_json_reference as reference
    raw = (HERE/"pretty-vector-qualified.json").read_bytes()
    need(digest(raw) == plan.QUALIFIED, "frozen products")
    report = identity()
    report["grammar"] = differential(reference)
    with TemporaryDirectory(prefix="single-qualification-") as directory:
        _, meta = fixtures(opts, host, Path(directory), json.loads(raw))
    report["input_sha256"] = digest(wire(meta))
    report["observations"] = {g: dict(Counter(str(x["diagnostic"]) for x in items.values()))
                              for g, items in meta.items()}
    raw = wire(report)+b"\n"
    if opts.replay:
        need(raw == opts.replay.read_bytes(), "fixed checks")
    sys.stdout.buffer.write(raw)


if __name__ == "__main__":
    main()
