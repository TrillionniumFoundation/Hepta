"""Check a fixed display emitter and recalculate both sessions without native execution."""
from collections import Counter
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit_pretty_controls as audit
from audit_pretty_controls import require as check, read, wire, ENGINES
from verify_source_fusion import FixedEmitter, formals, digest

SOURCE = "ac15d6716b9eec309b5f34bfee1e68d7597cee6393c0964e67e055e4c70ad511"
RECEIPT = "446ea9af85e4f0ff4adf1bbb4983ffc0de0f328e2ee4b33985d40ac2f45de5ac"
PINS = {"time_pretty_direct.py": "a7653b97c78c33f38878a9e0248320b3010c2e3f",
        "pretty_direct.py": "1f7f6f44c5dae7e52ce86fc558522b3e1c61e1a4",
        "pretty_loop.c": "cf5c34f6d1104df32adce91fa71dfbeb73f6b248",
        "time_pretty_controls.py": "0d2a0f58af65a052f951a55bd48f416d9a80340d",
        "audit_pretty_controls.py": "b4c802a119b3fd875500841a04e12760b1023289",
        "verify_source_fusion.py": "c3320ba2cc02d00b69e384705edadd928671eaa5"}


class Direct(FixedEmitter):
    """Reuse the integer interpreter, restricting the parser to this new source."""
    def __init__(self, raw):
        check(digest(raw) == SOURCE, "fixed HIA source only")
        self.functions = {}
        for fn in raw.decode("ascii").split("\nfn ")[1:]:
            head, *body = fn.splitlines()
            name, args = head.split("(", 1)
            blocks = {}
            self.functions[name] = formals(args.split(")")[0]), blocks
            for line in body:
                if line.startswith("block "):
                    block, params = re.fullmatch(r"block (\w+)\((.*)\)", line).groups()
                    rows = []
                    blocks[block] = (formals(params), rows)
                elif line.startswith("  "):
                    rows.append(line.strip())

    def call(self, name, args):
        if name in ("memory", "vector", "branch", "patch"):
            self.trace.append((name, *args[1:]))
        return super().call(name, args)


def little(obj, pos, size):
    return int.from_bytes(obj[pos:pos+size], "little")


def inspect(obj, text_bytes, trace):
    counts, jumps, targets = Counter(), {}, {}
    for name, p, *fields in trace:
        counts[name] += 1
        if name == "patch":
            to, n = fields
            check((p, n) not in targets, "unique patch")
            targets[p, n] = to
            continue
        if name == "branch":
            width = 2 if obj[p] == 15 else 1
            code = little(obj, p, width)
            n = 1 if 0x70 <= code <= 0x7f or code == 0xeb else 4
            end = p+width+n
            delta = int.from_bytes(obj[end-n:end], "little", signed=True)
            check((end, n) not in jumps and 64 <= end+delta < 64+text_bytes, "branch range")
            jumps[end, n] = end+delta
            decoded = [code, n]
        elif name == "vex":
            magic, x, y, op, modrm = obj[p:p+5]
            check(magic == 0xc4 and x & 64 and y & 128 and modrm >> 6 == 3, "VEX")
            decoded = [x & 31, y & 7, op, (~x >> 4 & 8) | (modrm >> 3 & 7),
                       ~y >> 3 & 15, (~x >> 2 & 8) | (modrm & 7)]
        elif name == "vector":
            magic, x, y, z, op, modrm = obj[p:p+6]
            check(magic == 0x62 and x & 0xfc == 0xf0 and y & 0xfc == 0x7c and z & 0x98 == 8, "EVEX")
            decoded = [x & 3, y & 3, op, modrm >> 3 & 7, modrm & 7, z >> 5 & 3, z & 7, modrm >> 6]
        else:
            rex = obj[p] if obj[p] & 0xf0 == 0x40 else 0
            start = p+int(rex != 0)
            width = 2 if obj[start] == 15 else 1
            modrm = obj[start+width]
            decoded = [little(obj, start, width), ((rex & 4) << 1) | (modrm >> 3 & 7),
                       ((rex & 1) << 3) | (modrm & 7)]
            if name == "memory":
                decoded.extend([rex & 0xf8, modrm >> 6])
            else:
                check(name == "registers" and rex & 0xfa == 0x48 and modrm >> 6 == 3, "GPR")
        check(fields == decoded, "decoded "+name)
    check(jumps == targets and len(jumps) > 0, "signed branch destinations")
    return dict(counts=counts, targets=len(set(jumps.values())), trace=digest(wire(trace)))


def mask_laws():
    full = (1 << 64)-1
    for mask in range(1 << 16):
        k = (mask & -mask).bit_length() if mask else 16
        stores = full & ((1 << k)-1)
        first = next((i for i in range(16) if mask >> i & 1), 15)
        check(stores == sum(1 << i for i in range(first+1)), "through first event")
    for d in range(65):
        n = 2*d
        low = full if n >= 64 else (1 << n)-1
        high = (1 << (n-64))-1 if n > 64 else 0
        check(low+(high << 64) == (1 << n)-1 and n+4 <= 132, "indent coverage and headroom")
    return dict(event_masks=65536, depths=65)


def emitter(proof):
    source = (HERE/"pretty_direct.hepta").read_bytes()
    evaluator = Direct(source)
    request = bytes.fromhex(proof["packet"])
    obj = evaluator.emit(request)
    check(digest(source) == proof["source"] and digest(obj) == proof["object"] and
          digest(obj[64:64+proof["text_bytes"]]) == proof["text"], "whole object and text")
    result = dict(obj=digest(obj), text=proof["text"], steps=evaluator.steps,
                  **inspect(obj, proof["text_bytes"], evaluator.trace), masks=mask_laws())
    bad = {bytes.fromhex(x) for x in proof["refused"]}
    bad.update(request[:i]+bytes([x])+request[i+1:] for i, val in enumerate(request)
               for x in range(256) if x != val)
    check(all(evaluator.emit(x) is None for x in bad), "fixed request")
    check(all(evaluator.emit(request, n) is None for n in (0, 1168, 2047)), "small output")
    return dict(**result, bad_requests=len(bad), small_buffers=3)


def diagnostics(report, score, fixture):
    loop = report["loop"]
    check(report["loop_repeats"] == 32 and loop["proof"]["objects"]["hia"] == fixture["object"] and
          set(loop["proof"]["objects"]) == set(loop["proof"]["programs"]) == set(ENGINES),
          "loop identity")
    seen, savings = {}, []
    count = wall = 0
    for group in loop["groups"]:
        name = group["name"]
        check(name not in seen and name in fixture["examples"] and len(group["rows"]) == 8,
              "loop fixtures")
        audit.check_design(group["rows"], 4)
        times = {k: [] for k in ENGINES}
        for row, values in zip(group["rows"], group["values"], strict=True):
            for k, (elapsed, total, moved) in zip(row, values, strict=True):
                check(type(total) is int and type(elapsed) is int and moved == 0 and
                      0 < elapsed < total, "loop extent")
                count += 1
                wall += total
                times[ENGINES[k]].append(elapsed)
        med = {k: median(v) for k, v in times.items()}
        diff = {c: med[c]-med["hia"] for c in ENGINES[1:]}
        savings.extend(diff.values())
        seen[name] = dict(median_32_ns=med, saved_32_ns=diff)
    check(count == 128 and wall <= report["loop_ns"] and len(savings) == 12, "diagnostic workload")
    expected = dict(batches=count, outer_ns=wall, procedure_ns=report["loop_ns"], cpu_changes=0,
                    fixtures=seen, all_positive=min(savings) > 0)
    check(wire(expected) == wire(score["loop"]), "diagnostic scores")
    return dict(timed_calls=32*count, positive_of_12=sum(v > 0 for v in savings),
                objects=loop["proof"]["objects"], outer_ns=wall)


def recalculate(seed, driver, fixture):
    report, raw = read(f"pretty-direct-{seed}.json")
    score, summary = read(f"pretty-direct-{seed}.score.json")
    check(report["driver"] == driver and report["qualified"] == RECEIPT and report["seed"] == score["seed"] == seed and
            report["arms"] == audit.METHODS and wire(report["score"]) == wire(score) and report["jobs"] == audit.JOBS, "identity")
    fees = report["costs"]
    check(fees == score["costs"] and set(fees) == set(ENGINES) and
            all(set(v) == {"build_ns", "bind_ns", "close_ns"} and
                all(type(t) is int and t > 0 for t in v.values()) for v in fees.values()), "costs")
    fixture_bytes = report["examples"]
    check(len({d["compact"] for d in fixture_bytes.values()}) == 14 and
            all(fixture_bytes[k] == v for k, v in fixture["examples"].items()), "fixture identities")
    measured = report["loop_ns"]+report["inventory_ns"]+report["fixture_ns"]+sum(sum(assoc.values()) for assoc in fees.values())
    triage = report["tiny_panel"]
    tiny = {k: [] for k in ENGINES}
    audit.check_design(triage["rows"], 4)
    check(len(triage["rows"]) == 32, "diagnostic count")
    for row, values in zip(triage["rows"], triage["values"], strict=True):
        for k, (elapsed, moved) in zip(row, values, strict=True):
            check(type(elapsed) is int and elapsed > 0 and moved == 0, "diagnostic")
            tiny[ENGINES[k]].append(elapsed)
            measured += elapsed
    check({k: median(v) for k, v in tiny.items()} == score["tiny_median_ns"], "diagnostic median")
    names = [a+"/"+j for a in ("normalize", "import-assembly") for j in audit.JOBS]
    observed = [r["action"]+"/"+r["job"] for r in report["panels"]]
    check(sorted(observed) == sorted(names) == sorted(score["panels"]), "panel identities")
    sums = Counter()
    checks = {name: [] for name in audit.TESTS}
    details = {}
    for name, panel in zip(observed, report["panels"], strict=True):
        item = audit.verify_panel(panel, fixture_bytes, fees)
        check(wire(item) == wire(score["panels"][name]), "all ledger fields "+name)
        measured += sum(item["action_ns"].values())
        sums.update(item["action_ns"])
        ctx = item["matches"]["context"]
        details[name] = {c: dict(display_ns=ctx["display"][c]["warm"],
                                 outside_display_ns=ctx["action"][c]["warm"]-ctx["display"][c]["warm"],
                                 **ctx["action"][c]) for c in ENGINES[1:]}
        if panel["job"] != "same":
            for test, (window, level) in audit.TESTS.items():
                checks[test].extend(ctx[window][c][level] for c in ENGINES[1:])
    total_bytes = 20*sum(fixture_bytes[k]["display_bytes"] for items in audit.JOBS.values() for k in items)
    check(score["shared_context_ns"] == audit.cost(sums, fees, "_context") and score["cpu_changes"] == 0 and
            score["calls"] == 800 and score["display_bytes"] == total_bytes and
            score["experiment_ns"] == report["experiment_ns"] >= measured, "full extent")
    check(all(len(v) == 12 and score[k] is (min(v) > 0) for k, v in checks.items()), "four predicates")
    return dict(raw=raw, score=summary, details=details, loop=diagnostics(report, score, fixture),
                positive_of_12={k: sum(t > 0 for t in v) for k, v in checks.items()})


def main():
    for name, pin in PINS.items():
        blob = (HERE/name).read_bytes()
        check(sha1(b"blob "+str(len(blob)).encode()+b"\0"+blob).hexdigest() == pin, "pin "+name)
    fixture, signature = read("pretty-direct-qualified.json")
    check(signature == RECEIPT, "qualification")
    driver = digest((HERE/"time_pretty_direct.py").read_bytes())
    runs = {str(s): recalculate(s, driver, fixture) for s in (721501, 721502)}
    check(runs["721501"]["loop"]["objects"] == runs["721502"]["loop"]["objects"], "same objects")
    sys.stdout.buffer.write(wire(dict(schema="hepta.hia.pretty-direct.audit.v1", runs=runs,
        emitter=emitter(fixture), scope="Pinned SSA subset and selected instruction fields. Finite mask "
        "arithmetic checked separately. Closed clocks only, no machine-code execution or semantic proof.")))


if __name__ == "__main__":
    main()
