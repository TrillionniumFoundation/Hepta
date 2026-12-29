"""Independent clocks, crossover and admission-stage reconstruction without executable products."""
from collections import Counter
from hashlib import sha1, sha256
import json
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
QUALIFIED = "7e6285d75d3f0e478a9f3b1b5027aba988c3fbb1871a7797f41c93856b1b6817"
SCRIPT = "056c95f60dbe3c828e525fa2b802fc125b36d5b9"
PHASES = ["setup", "read", "admit", "render", "release"]


def need(ok, message):
    if not ok:
        raise ValueError(message)


def pack(doc):
    return (json.dumps(doc, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode()


def read(name):
    raw = (HERE/name).read_bytes()
    doc = json.loads(raw)
    need(pack(doc) == raw, name)
    return doc, sha256(raw).hexdigest()


def orders(seed):
    rnd = random.Random(seed)
    for pair in (0, 1):
        groups = [(a, g) for g in ("medium", "large") for a in ("normalize", "import-assembly")]
        rnd.shuffle(groups)
        for action, group in groups:
            subjects = [f"{group}_{i:02}" for i in range(10)]
            rnd.shuffle(subjects)
            arms = ["control", "profile"]
            rnd.shuffle(arms)
            for arm in arms+arms[::-1]:
                yield [pair, action, group, arm, subjects]


def check(seed, driver, proof):
    raw, raw_id = read(f"pretty-profile-{seed}.json")
    score, score_id = read(f"pretty-profile-{seed}.score.json")
    need(raw["seed"] == seed and raw["qualified"] == QUALIFIED and raw["driver"] == driver
         and raw["fields"] == PHASES and raw["score"] == score and raw["repeats"] == 4 and
         raw["product"] == proof["products"]["hia"], "session")
    events = Counter()
    stages, parts, counts, inner = {}, {}, {}, Counter()
    actions = 0
    for block, expected in zip(raw["blocks"], orders(seed), strict=True):
        need(block["order"] == expected, "balanced paired order")
        _, action, group, mode, subjects = expected
        key = action+"/"+group
        phases = stages.setdefault(key, {}).setdefault(mode, Counter())
        direct = parts.setdefault(key, Counter())
        invokes = counts.setdefault(key, Counter())
        for name, sample in zip(subjects, block["samples"], strict=True):
            events[action, group, mode, name] += 1
            need(name in proof["selection"]["fixtures"] and sample["moved"] == 0, "fixture")
            row = dict(zip(PHASES, sample["phases"], strict=True))
            need(all(type(v) is int and v >= 0 for v in row.values())
                 and 0 < sample["child"] <= row["render"], "action")
            phases.update(row)
            actions += sum(row.values())
            inner[key+"/"+mode] += sample["child"]
            fees, numbers = sample["exclusive"], sample["calls"]
            need(set(fees) == set(numbers) and all(type(t) is int and t >= 0 for t in fees.values())
                 and all(type(n) is int and n > 0 for n in numbers.values())
                 and row["admit"] == sum(fees.values())+sample["outside"] and sample["outside"] >= 0,
                 "exclusive")
            if mode == "control":
                need(not fees, "no hooks")
            else:
                need({"body", "core_shape", "structure", "canonical", "detach_wire"} <= set(fees), "Core")
                required = {"source", "syntax", "snapshot"} if action == "import-assembly" else {"preflight", "submitted_values"}
                need(required <= set(fees), "intake")
                direct.update(fees)
                direct["outside"] += sample["outside"]
                invokes.update(numbers)
    need(len(events) == 80 and set(events.values()) == {4} and actions+sum(raw["setup_ns"].values()) <=
         raw["experiment_ns"], "coverage")
    by_action = {}
    for a in ("normalize", "import-assembly"):
        keys = [a+"/"+g for g in ("medium", "large")]
        totals = {m: sum(stages[k][m]["admit"] for k in keys) for m in ("control", "profile")}
        exclusive = {name: sum(parts[k][name] for k in keys) for name in set(parts[keys[0]]) | set(parts[keys[1]])}
        order = sorted(exclusive, key=lambda label: (-exclusive[label], label))
        by_action[a] = dict(control_ns=totals["control"], measured_ns=totals["profile"],
                            delta_ns=totals["profile"]-totals["control"], exclusive_ns=exclusive, ranking=order)
    expected = dict(seed=seed, samples=320, cpu_changes=0, phases_ns=stages, exclusive_ns=parts,
                    calls=counts, inside_render_ns=inner, actions=by_action, measured_actions_ns=actions,
                    experiment_ns=raw["experiment_ns"], setup_ns=raw["setup_ns"])
    need(pack(expected) == pack(score), "independent score")
    return dict(raw=raw_id, score=score_id, measured_actions_ns=actions, actions=by_action)


def main():
    proof, pin = read("pretty-vector-qualified.json")
    data = (HERE/"profile_pretty_admission.py").read_bytes()
    need(pin == QUALIFIED and sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest() == SCRIPT, "inputs")
    runs = {str(s): check(s, sha256(data).hexdigest(), proof) for s in (721701, 721702)}
    sys.stdout.buffer.write(pack(dict(schema="hepta.hia.pretty-admission.audit.v1", runs=runs,
        scope="Recomputed stage accounting and balanced orders only. Instrumentation, timing and output checks "
              "remain observations from the recorded host.")))


if __name__ == "__main__":
    main()
