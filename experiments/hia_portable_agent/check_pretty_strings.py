"""A fifth held-out cohort for token decoding, including surrogate and malformed string cases."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_pretty_single as old
from check_pretty_single import agent, check, earlier, session, single, ctl, plan, p, need, wire, digest
import pretty_intake_strings as tokens

SCHEMA = "hepta.hia.pretty-strings.qualification.v1"
PINS = {"check_pretty_single.py": "d22116a0a16c7392eaf6e3bfea422630e93c8863",
        "pretty_intake_strings.py": "9f33797f4041d9c8599a0beb8cc98161a48b505e"}
PRIOR = {"single": "4c74c6d8a66a08cea6924ef4f857c19c7410f8ddf9c16c37723389fbacc45996",
         "offer": "4fea8b09366bb7065c1bd7a2000956c19c017922cc8055784add21f857fcdc63",
         "intake": old.PREVIOUS, "vector": plan.QUALIFIED}
ORDINARY = ("medium", "large")
ERRORS = ("late", "unpaired", "duplicate", "open", "long_open")
GROUPS = (*ORDINARY, "escaped", *ERRORS)


def identity():
    for path, value in PINS.items():
        need(p.oid((HERE/path).read_bytes()) == value, "input "+path)
    old.identity()
    need(sys.implementation.name == "cpython" and tokens.scanstring.__module__ == "_json", "C string scanner")
    return dict(schema=SCHEMA, script=digest(Path(__file__).read_bytes()), pins=PINS, prior=PRIOR,
                groups=list(GROUPS), python=list(sys.version_info), engine=tokens.scanstring.__module__,
                scope="Single grammar pass with CPython stdlib string-token decoding. Revisit only "
                      "the malformed string for grammar diagnostics. No new object-tree decoder.")


def related(name):
    data = (HERE/("pretty-"+name+"-qualified.json")).read_bytes()
    need(digest(data) == PRIOR[name], name)
    return json.loads(data)


def escaped_units():
    # Each possible escaped 16-bit code unit. The same input appears in both key and value roles.
    for unit in range(65536):
        literal = '"\\u%04x"' % unit
        yield "{"+literal+":"+literal+"}", 2, 1
    for unit in range(0xd800, 0xe000):
        literal = "\\u%04x" % unit
        # Observe valid pairs, lone units and an earlier Unicode error competing with a later escape.
        for end in ("", "\\udc00", "\\udfff", "\\uD800", "\\u0000", "\\u?", "\\q", "\r"):
            yield '{"x":"'+literal+end+'"}', 2, 1
            yield '{"x":0,"'+literal+end+'":0}', 1, 0
    for code in range(128):
        for pos in range(4):
            unit = "0"*pos+chr(code)+"1"*(3-pos)
            yield '{"a":0,"\\u'+unit+'":1}', 4, 1
    for tail in ("\\", "\\u", "\\ud800", "\\udc00", "\\u0080", "\\u0000", '\\uD800\\uDFFF'):
        for prefix in ("", "a"*131071):
            yield '{"k":"'+prefix+tail+'"}', 2, 1
            yield '{"'+prefix+tail+'":0}', 2, 1


def compare(reference, rows):
    calls = 0
    def fallback(*args, **kwargs):
        nonlocal calls
        calls += 1
        return reference(*args, **kwargs)
    candidate = tokens.accelerated(fallback)
    ledger = Counter()
    report = sha256()
    for text, nodes, depth in rows:
        original = old.observe(reference, text, nodes, depth)
        before = calls
        result = old.observe(candidate, text, nodes, depth)
        outside = not single.eligible(text, nodes, depth)
        need(result == original and calls == before+int(outside), "exact exception ordering")
        ledger[original[0]] += 1
        report.update(wire([text, nodes, depth, original, outside])+b"\n")
    return dict(outcomes=ledger, original_calls=calls, sha256=report.hexdigest())


def inputs(opts, host, work):
    first, second, _ = earlier.inputs(opts.repo, host, work, related("vector"))
    unique = {row["compact"]: (None, None, row) for _, _, row in [*first.values(), *second.values()]}
    for previous in ("intake", "offer"):
        for row in related(previous)["selection"]["fixtures"].values():
            unique[row["compact"]] = None, None, row
    need(len(unique) == 134, "prior cohorts")
    folder = work/"fifth"
    folder.mkdir()
    current, roster = ctl.select(opts.repo, host, folder, unique)
    need(len({v[2]["compact"] for v in [*unique.values(), *current.values()]}) == 164, "distinct Core digests")
    return current, roster


def altered(group, raw):
    if group in ORDINARY:
        return raw
    if group == "escaped":
        edited = raw.replace(b'"schema":', b'"\\u0073chema":', 1)
        need(edited != raw, "key changed")
        return edited
    if group == "late":
        tail = b","
    elif group == "unpaired":
        tail = b',"tail":"\\ud800\\q"'
    elif group == "duplicate":
        tail = b',"\\u0073chema":0'
    else:
        need(group in ("long_open", "open"), "declared error")
        tail = b',"tail":"' + b"a"*(98304 if group == "long_open" else 10)
    return raw[:-1]+tail+b"}"


def fixtures(opts, host, work):
    from hepta.hia_json_preflight import _preflight_hia_json_reference as reference
    from hepta.hia_program import HIAProgramRejected
    def never(*args, **kwargs):
        raise AssertionError("document restart")
    verify = tokens.accelerated(never)
    items, roster = inputs(opts, host, work)
    folder = work/"requests"
    folder.mkdir()
    cases, info = {}, {}
    for group in GROUPS:
        cases[group], info[group] = {}, {}
        names = plan.NEW[group] if group in ORDINARY else plan.NEW["medium"]+plan.NEW["large"]
        for name in names:
            files, answer, _ = items[name]
            raw = altered(group, files["normalize"].read_bytes())
            path = folder/(group+"-"+name)
            with path.open("xb") as stream:
                stream.write(raw)
            hint = agent.choose(agent.observe("normalize", raw))
            text = raw.decode()
            need(hint.try_compact and single.eligible(text, 262144, 64), "direct path")
            diag = old.observe(reference, text)
            need(old.observe(verify, text) == diag and (diag[0] != "ok") == (group in ERRORS), "diagnostic")
            refusal = None
            try:
                item = p.admit(host, "normalize", path)
            except HIAProgramRejected as exc:
                refusal = session.rejection(exc)
                answer = None
            else:
                need(p.reference(item.as_dict()) == answer, "reference display")
            need((refusal is not None) == (group in ERRORS), "syntax refusals")
            with tokens.installed():
                try:
                    item = p.admit(host, "normalize", path)
                except HIAProgramRejected as exc:
                    need(session.rejection(exc) == refusal, "structured rejection")
                else:
                    need(refusal is None and p.reference(item.as_dict()) == answer and
                         p.actual_cli(host, "normalize", path) == answer, "unchanged display")
            cases[group][name] = path, "normalize", answer, refusal
            info[group][name] = dict(payload=digest(raw), reason=hint.reason, refusal=refusal,
                                    output=digest(answer) if answer is not None else None, diagnostic=diag)
    return cases, roster, info


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source-root", type=Path, required=True)
    cli.add_argument("--repo", type=Path, required=True)
    cli.add_argument("--replay", type=Path)
    opts = cli.parse_args()
    host = earlier.profile.host_for(opts.source_root.resolve(strict=True))
    from hepta.hia_json_preflight import _preflight_hia_json_reference as reference
    report = identity()
    report["prior_checks"] = compare(reference, old.diagnostic_rows())
    need(report["prior_checks"] == related("single")["grammar"], "repeat original diagnostic ledger")
    report["extra_checks"] = compare(reference, escaped_units())
    with TemporaryDirectory(prefix="string-qualification-") as directory:
        _, report["selection"], info = fixtures(opts, host, Path(directory))
    report["inputs"] = digest(wire(info))
    report["observations"] = {g: dict(Counter(str(x["diagnostic"]) for x in items.values()))
                              for g, items in info.items()}
    raw = wire(report)+b"\n"
    if opts.replay:
        need(raw == opts.replay.read_bytes(), "repeat qualification")
    sys.stdout.buffer.write(raw)


if __name__ == "__main__":
    main()
