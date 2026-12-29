"""Measure live admission stages for fixed, previously rendered CLI inputs in one offline process."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import contextmanager, ExitStack, nullcontext
from functools import wraps
import json
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import time_pretty_vector as plan
from time_pretty_vector import ctl, pd, prior, p, CPU, ns, need, wire, digest

SCHEMA = "hepta.hia.pretty-admission.stages.v1"
SEEDS = (721701, 721702)
REPEATS = 4
HOST = {"hia_program": "1b6d74cd96378ee5a5c229cf9aef22a9df2113f8",
        "hia_agent_assembly": "e197a77670b72a37b5e2ec34b8f8b7f76f8c06fa",
        "hia_json_preflight": "97797020b449b26675e75e309a75b4a8bdebf1d7",
        "hia_json_decode": "065b32ce7d725fd92f537804b529975b6cf81851",
        "hia_core_admission_native": "452cf200abf33871a9acbd7d573eee688cffa6da",
        "hia_program_composite": "a90e866e9974586cabf361543cdddf2305f9db97",
        "hia_json_canonical_native": "9f501e85533be956b67e9d0b2b53c24f1d8cd78c"}
FIELDS = ("setup", "read", "admit", "render", "release")


def identity(seed):
    need(type(seed) is int and seed in SEEDS, "profile seed")
    need(p.oid((HERE/"time_pretty_vector.py").read_bytes()) == "2d163acf38a30566d108d30fd4b883ecc59dbfe3",
         "time helper")
    plan.identity(721601)
    return dict(schema=SCHEMA, driver=digest(Path(__file__).read_bytes()), seed=seed, repeats=REPEATS,
                fields=list(FIELDS), qualified=plan.QUALIFIED, host_sources=HOST, clock="CLOCK_MONOTONIC_RAW",
                scope="Exclusive intervals in instrumented admission with adjacent uninstrumented controls. "
                      "Fresh read, full checks and same HIA child for every case. Diagnostic clocks "
                      "include wrapper overhead. No change to installed modules or default paths.")


def host_for(root):
    for name, pin in HOST.items():
        need(p.oid((root/"hepta"/(name+".py")).read_bytes()) == pin, name)
    return p.load(root)


class Watch:
    def reset(self):
        self.frames = []
        self.times, self.calls = Counter(), Counter()

    def wrap(self, label, fn):
        @wraps(fn)
        def call(*args, **kwargs):
            self.frames.append(0)
            start = ns()
            try:
                return fn(*args, **kwargs)
            finally:
                elapsed = ns()-start
                direct = elapsed-self.frames.pop()
                self.times[label] += direct
                self.calls[label] += 1
                if self.frames:
                    self.frames[-1] += elapsed
        return call

    @contextmanager
    def install(self):
        from hepta import hia_program as core, hia_agent_assembly as asm
        from hepta import hia_json_decode as decode, hia_core_admission_native as native
        from hepta import hia_program_composite as composite
        slots = [(asm, "probe_assembly_header", "header"), (asm, "_source", "source"),
                 (asm, "_parse_assembly_document", "syntax"), (core, "_decode", "decode_other"),
                 (core, "_bounded_input_utf8_bytes", "utf8"),
                 (decode, "preflight_hia_json", "preflight"),
                 (core, "decode_hia_json", "submitted_values"),
                 (core, "_bounded_detached_snapshot", "snapshot"), (core, "_structure", "structure"),
                 (core, "selected_canonical_wire", "select_wire"),
                 (core, "decode_internal_canonical", "detach_wire"),
                 (composite, "elaborate_program", "elaborate"),
                 (native, "selected_core_structure", "select_core"),
                 (core, "_primitive_structure", "core_shape"),
                 (core, "_function_interfaces", "interfaces"), (core, "_verify_function", "body")]
        with ExitStack() as stack:
            for module, attr, label in slots:
                old = getattr(module, attr)
                stack.callback(setattr, module, attr, old)
                setattr(module, attr, self.wrap(label, old))
            # Only hia_program's canonical encoder, never the process-wide json module.
            old = core.json
            stack.callback(setattr, core, "json", old)
            core.json = SimpleNamespace(dumps=self.wrap("canonical", old.dumps))
            yield


def schedules(seed):
    rng = random.Random(seed)
    for pair in range(REPEATS//2):
        groups = [(action, group) for group in plan.PRIMARY for action in p.ACTIONS]
        rng.shuffle(groups)
        for action, group in groups:
            cases = plan.NEW[group][:]
            rng.shuffle(cases)
            arms = ["control", "profile"]
            rng.shuffle(arms)
            for order in (arms, list(reversed(arms))):
                for mode in order:
                    yield pair, action, group, mode, cases


def session(host, invoke, fixtures, action, mode, subjects):
    watch = Watch()
    records = []
    with watch.install() if mode == "profile" else nullcontext():
        for i, key in enumerate(subjects):
            watch.reset()
            files, expected, info = fixtures[key]
            path = files[action]
            cpu = CPU()
            a = ns()
            if i == 0:
                fmt = p.Formatter("context", plan.Child(invoke))
            fmt.invoke.elapsed = 0
            b = ns()
            raw = host[1](path)
            c = ns()
            checked = host[2](raw) if action == "import-assembly" else host[0]._admit_program_input(raw)
            del raw
            d = ns()
            display, route = fmt.render(checked)
            e = ns()
            child = fmt.invoke.elapsed
            del checked
            if i+1 == len(subjects):
                del fmt
            f = ns()
            moved = int(CPU() != 1 or cpu != 1)
            need(not watch.frames and route == "hia" and display == expected and digest(display) == info["output"],
                 "complete boundary "+key)
            del display
            other = d-c-sum(watch.times.values())
            records.append(dict(phases=[b-a, c-b, d-c, e-d, f-e], child=child, moved=moved,
                                exclusive=watch.times, calls=watch.calls, outside=other))
    return records


def score(report):
    seed = report["seed"]
    need(all(wire(report[k]) == wire(v) for k, v in identity(seed).items()), "profile settings")
    for phase in ("before", "after"):
        h = report[phase]
        need(h["processor"] == 1 and h["affinity"] == [1] and "ryzen ai max+ 395" in h["model"].lower(),
             "host")
    split, total, counts, nested, sessions = {}, {}, {}, Counter(), Counter()
    calls = moved = observed = 0
    for block, target in zip(report["blocks"], schedules(seed), strict=True):
        pair, action, group, mode, subjects = target
        need(block["order"] == list(target), "crossover order")
        key = action+"/"+group
        times = total.setdefault(key, {}).setdefault(mode, Counter())
        detail = split.setdefault(key, Counter())
        numbers = counts.setdefault(key, Counter())
        sessions[key+"/"+mode] += 1
        for item, name in zip(block["samples"], subjects, strict=True):
            phases = dict(zip(FIELDS, item["phases"], strict=True))
            times.update(phases)
            inner = item["child"]
            need(all(type(t) is int and 0 <= t < 2**52 for t in phases.values()) and
                 type(inner) is int and 0 < inner <= phases["render"] and
                 type(item["moved"]) is int and item["moved"] in (0, 1), "session intervals")
            nested[key+"/"+mode] += inner
            parts, numbers_here = item["exclusive"], item["calls"]
            need(set(parts) == set(numbers_here) and all(type(t) is int and t > 0 for t in numbers_here.values())
                 and all(type(t) is int and t >= 0 for t in parts.values()) and type(item["outside"]) is int
                 and item["outside"] >= 0 and sum(parts.values())+item["outside"] == phases["admit"], "exclusive")
            if mode == "profile":
                need({"structure", "canonical", "detach_wire", "core_shape", "body"} <= set(parts),
                     "full Core admission")
                if action == "normalize":
                    need({"preflight", "submitted_values"} <= set(parts), "JSON checks")
                else:
                    need({"syntax", "source", "snapshot"} <= set(parts), "assembly checks")
                detail.update(parts)
                detail["outside"] += item["outside"]
                numbers.update(numbers_here)
            else:
                need(not parts, "unwrapped control")
            observed += sum(phases.values())
            moved += item["moved"]
            calls += 1
    need(len(sessions) == 8 and set(sessions.values()) == {REPEATS} and calls == 320 and moved == 0,
         "balanced complete single-CPU design")
    fees = report["setup_ns"]
    need(all(type(t) is int and t >= 0 for t in fees.values()) and
         observed+sum(fees.values()) <= report["experiment_ns"], "wall scope")
    by_action = {}
    for action in p.ACTIONS:
        sums, stats = Counter(), Counter()
        for group in plan.PRIMARY:
            key = action+"/"+group
            sums.update(split[key])
            for mode in ("control", "profile"):
                stats[mode] += total[key][mode]["admit"]
        need(sum(sums.values()) == stats["profile"], "admission extent")
        by_action[action] = dict(control_ns=stats["control"], measured_ns=stats["profile"],
                                 delta_ns=stats["profile"]-stats["control"], exclusive_ns=sums,
                                 ranking=[k for k, _ in sorted(sums.items(), key=lambda x: (-x[1], x[0]))])
    return dict(seed=seed, samples=calls, cpu_changes=moved, phases_ns=total, exclusive_ns=split,
                calls=counts, inside_render_ns=nested, actions=by_action, measured_actions_ns=observed,
                experiment_ns=report["experiment_ns"], setup_ns=fees)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    ctl.configure(cli)
    cli.add_argument("--seed", type=int)
    opts = cli.parse_args()
    pd.require_cpu()
    host = host_for(opts.source_root.resolve(strict=True))
    start = ns()
    proof, bins = plan.receipt(opts)
    with TemporaryDirectory(prefix="pretty-profile-") as directory, ExitStack() as lifetime:
        work = Path(directory)
        fixtures = ctl.timing_inputs(opts.repo, host, work, proof)
        if opts.replay:
            raw = opts.replay.read_bytes()
            report = json.loads(raw)
            need(wire(report)+b"\n" == raw and report["product"] == proof["products"]["hia"],
                 "product and record")
            result = score(report)
            need(wire(report["score"]) == wire(result), "stage replay")
            sys.stdout.buffer.write(wire(result)+b"\n")
            return
        report = identity(opts.seed)
        report["before"] = prior.host()
        t = ns()
        image, fees = ctl.build("hia", bins, work, compiler=opts.compiler.resolve(strict=True))
        b = ns()
        invoke, report["product"] = ctl.bind(image, work, lifetime, proof["products"]["hia"])
        fees["binding"] = ns()-b
        fees["boundary"] = b-t-sum(v for k, v in fees.items() if k != "binding")
        report["blocks"] = []
        for order in schedules(opts.seed):
            _, action, _, mode, subjects = order
            samples = session(host, invoke, fixtures, action, mode, subjects)
            report["blocks"].append(dict(order=list(order), samples=samples))
        t = ns()
        lifetime.close()
        fees["closing"] = ns()-t
        report["setup_ns"] = fees
        report["after"] = prior.host()
    report["experiment_ns"] = ns()-start
    report["score"] = score(report)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
