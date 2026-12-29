"""Qualify a fixed historical profile against disjoint display inputs and eight engines."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pretty_offer as offer
import check_pretty_single as verified
from check_pretty_single import check, agent, single, earlier, ctl, plan, p, digest, need, wire
from check_pretty_intake import pd

SCHEMA = "hepta.hia.pretty-offer.qualification.v1"
SINGLE = "4c74c6d8a66a08cea6924ef4f857c19c7410f8ddf9c16c37723389fbacc45996"
PINS = {"pretty_offer.py": "0f0dd02dcbba34c38816c0b895dc852b4dbbce5a",
        "make_pretty_offer.py": "80358c40f1e920baed89c7cb1ff62ececaeca743",
        "check_pretty_single.py": "d22116a0a16c7392eaf6e3bfea422630e93c8863"}
# band, horizon, guaranteed changes, incumbent, challenger state, realized changes.
# The final stress case deliberately breaks its forecast, outside the primary contract.
REQUESTS = {
    "medium_source": ("medium", 64, 64, "python", "source", 64),
    "large_source": ("large", 64, 64, "python", "source", 64),
    "medium_resident": ("medium", 64, 64, "python", "ready", 64),
    "large_resident": ("large", 64, 64, "python", "ready", 64),
    "large_hia_only": ("large", 64, 64, "python", "source", 64),
    "large_repeat": ("large", 64, 1, "python", "source", 1),
    "large_native": ("large", 64, 64, "rustc_simd", "ready", 64),
    "large_unknown": ("large", 64, None, "python", "ready", 64),
    "large_short": ("large", 1, 1, "python", "source", 1),
    "stress": ("large", 64, 64, "python", "source", 1),
}


def identity():
    for key, value in PINS.items():
        need(p.oid((HERE/key).read_bytes()) == value, key)
    verified.identity()
    return dict(schema=SCHEMA, driver=digest(Path(__file__).read_bytes()), profile=offer.PROFILE,
                inputs=PINS, single=SINGLE, cases={k: list(v) for k, v in REQUESTS.items()},
                scope="Local advisory only. Source means an eligible build whose resulting executable must "
                      "match the receipt. Ready means an already bound local renderer.")


def request(name, context, profile):
    band, calls, changed, incumbent, state, _ = REQUESTS[name]
    pool = ["hia"] if name == "large_hia_only" else check.NATIVE
    available = dict.fromkeys(pool, state)
    available["python"] = available[incumbent] = "ready"
    return context(profile, band, calls, changed, incumbent, available)


def malformed(good):
    yield {}
    for key in good:
        yield {k: v for k, v in good.items() if k != key}
    for key, values in {
        "band": ["small", "other"], "action": ["import-assembly"], "model": ["unknown"],
        "changed": [-1, True, 0, 65], "calls": [0, 4097, "64"], "intake": ["unknown"],
        "affinity": [[0], [True], [1, 2]], "incumbent": ["missing"], "available": [{}]
    }.items():
        for v in values:
            yield {**good, key: v}
    for key in ("product", "state"):
        release = {k: dict(v) for k, v in good["available"].items()}
        release["hia"][key] = "unknown"
        yield {**good, "available": release}


def fixtures(opts, host, work, proof):
    one = (HERE/"pretty-single-qualified.json").read_bytes()
    need(digest(one) == SINGLE, "single-pass qualification")
    original, second, mapping = earlier.inputs(opts.repo, host, work, proof)
    need(mapping == json.loads((HERE/"pretty-preflight-qualified.json").read_bytes())["selection"],
         "previous cohort")
    prev = {**original, **second}
    three = work/"third"
    three.mkdir()
    third, prior_selection = ctl.select(opts.repo, host, three, prev)
    prior = (HERE/"pretty-intake-qualified.json").read_bytes()
    need(digest(prior) == verified.PREVIOUS and prior_selection == json.loads(prior)["selection"], "third cohort")
    prev.update({"third_"+k: v for k, v in third.items()})
    folder = work/"fourth"
    folder.mkdir()
    current, roster = ctl.select(opts.repo, host, folder, prev)
    values = [*prev.values(), *current.values()]
    need(len(values) == len({v[2]["compact"] for v in values}) == 134 and
         len({path for files, _, _ in values for path in files.values()}) == 268, "independent roster")
    decisions = {}
    for name, (files, expected, info) in current.items():
        raw = files["normalize"].read_bytes()
        choice = agent.choose(agent.observe("normalize", raw))
        need(choice.try_compact and single.eligible(raw.decode(), 262144, 64), "compact object")
        with single.installed():
            item = p.admit(host, "normalize", files["normalize"])
            need(item.canonical_bytes == raw and p.reference(item.as_dict()) == expected, "checked display")
        decisions[name] = choice.reason
    return current, roster, decisions


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    ctl.configure(cli)
    opts = cli.parse_args()
    pd.require_cpu()
    host = earlier.profile.host_for(opts.source_root.resolve(strict=True))
    vector, bins = plan.receipt(opts)
    profile = offer.load()
    report = identity()
    need(check.images(vector) == profile["images"] and profile["model"] == ctl.prior.host()["model"], "host")
    report["decisions"] = {}
    for name in REQUESTS:
        ctx = request(name, offer.context, profile)
        verdict = offer.decide(ctx)
        command = subprocess.check_output([sys.executable, "-IB", HERE/"pretty_offer.py"], input=wire(ctx))
        need(command == wire(verdict)+b"\n" and not verdict["authority"], "independent CLI")
        report["decisions"][name] = verdict
    good = request("large_source", offer.context, profile)
    count = 0
    for bad in malformed(good):
        reply = offer.decide(bad)
        need(reply["decision"] == "keep" and reply["target"] is None and not reply["authority"],
             "unknown context retains baseline")
        count += 1
    report["invalid"] = count
    with TemporaryDirectory(prefix="display-offer-") as directory:
        work = Path(directory)
        cases, report["selection"], report["routes"] = fixtures(opts, host, work, vector)
        reference, _, _ = pd.reference_object(host, work)
        for key in check.NATIVE:
            image, _ = check.build(key, opts.compiler.resolve(strict=True) if opts.compiler else None,
                                   bins, work, reference=reference if opts.replay else None)
            with ExitStack() as lifetime:
                call, _ = ctl.bind(image, work, lifetime, profile["images"][key])
                for name, (files, output, _) in cases.items():
                    need(call(files["normalize"].read_bytes()) == output, "exact product "+name)
    raw = wire(report)+b"\n"
    if opts.replay:
        need(raw == opts.replay.read_bytes(), "complete qualification")
    sys.stdout.buffer.write(raw)


if __name__ == "__main__":
    main()
