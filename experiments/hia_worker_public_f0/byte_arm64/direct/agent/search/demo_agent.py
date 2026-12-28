# Copyright 2026 TrillionniumFoundation. SPDX-License-Identifier: Apache-2.0
"""A deterministic external proposal client. Rewrites depend on previous public replies."""
from pathlib import Path
import resource
import select
import subprocess
import sys
from time import monotonic_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from search import decode, digest, encode, need, options, source_hash


def program(header, add, mask, variant):
    """Apply f(t) = ((t*t + add) mod 256) XOR mask three times."""
    lines = [header.rstrip()]
    literals = [f'  k:u8 = const() {{"value":{add}}}', f'  m:u8 = const() {{"value":{mask}}}']
    if variant == "inline":
        lines.extend(literals)
        prior = "x"
        for value in "abc":
            lines.extend([f"  p{value}:u8 = int.mul.wrap({prior},{prior})",
                          f"  s{value}:u8 = int.add.wrap(p{value},k)",
                          f"  {value}:u8 = bit.xor(s{value},m)"])
            prior = value
    else:
        lines.extend(f'  {name}:u8 = call({arg}) {{"function":"step"}}' for name, arg in zip("abc", "xab"))
    if variant == "without_fallback":
        lines.append("  ret(c)")
    else:
        lines.append("  above:bool = compare.gt(c,x)")
        if variant == "baseline":
            lines += ["  branch above yes(c) no(x)", "block yes(y:u8)", "  ret(y)", "block no(n:u8)", "  ret(n)"]
        else:
            need(variant in ("inline", "shared"))
            lines += ["  result:u8 = select(above,c,x)", "  ret(result)"]
    lines.append("end")
    if variant != "inline":
        lines += ["fn step(t:u8) -> (u8) effects() entry(start)", "block start(*)", *literals,
                  "  p:u8 = int.mul.wrap(t,t)", "  s:u8 = int.add.wrap(p,k)", "  y:u8 = bit.xor(s,m)",
                  "  ret(y)", "end"]
    return "\n".join(lines) + "\n"


def oracle(add, mask):
    def chain(x):
        for _ in range(3):
            x = ((x*x+add) % 256) ^ mask
        return x
    candidate = bytes(map(chain, range(256)))
    return bytes(max(i, v) for i, v in enumerate(candidate)), candidate


class Demo:
    def __init__(self, child):
        self.child = child
        self.agent_ns = 0
        self.guide = self.receive()
        need(self.guide["event"] == "discovery")
        self.header = self.guide["limits"]["header"]

    def receive(self):
        ready, _, _ = select.select([self.child.stdout], [], [], 190)
        need(ready)
        return decode(self.child.stdout.readline(65537))

    def ask(self, **data):
        raw = encode(data)
        need(self.child.stdin.write(raw) == len(raw))
        self.child.stdin.flush()
        return self.receive()

    def episode(self, label, add, mask, objective, trials, cap=8320):
        started = monotonic_ns()
        original = program(self.header, add, mask, "baseline")
        baseline, incorrect = oracle(add, mask)
        self.agent_ns += monotonic_ns() - started
        ready = self.ask(op="begin", baseline=original, objective=objective, max_proposals=trials, max_elf_bytes=cap)
        need(ready["event"] == "ready" and ready["baseline"]["source_sha256"] == source_hash(original)
             and ready["baseline"]["outputs_sha256"] == digest(baseline))
        rows = []

        def propose(kind):
            started = monotonic_ns()
            text = program(self.header, add, mask, kind)
            self.agent_ns += monotonic_ns() - started
            answer = self.ask(op="propose", candidate=text,
                              expected_baseline_sha256=ready["baseline"]["source_sha256"])
            need(answer["event"] == "compared" and answer["candidate"]["source_sha256"] == source_hash(text))
            bad = kind == "without_fallback"
            expected = incorrect if bad else baseline
            need(answer["candidate"]["outputs_sha256"] == digest(expected))
            differences = [i for i in range(256) if baseline[i] != expected[i]]
            need(answer["differing_inputs"] == len(differences))
            if differences:
                i = differences[0]
                need(answer["first_counterexample"] == dict(input=i, baseline=baseline[i], candidate=expected[i]))
            rows.append(dict(variant=kind, **answer))
            return answer

        blocked = None
        # This fixture intentionally challenges the fallback on the first
        # compactness trial. A witness can force the agent to restore it.
        if objective == "elf_bytes":
            first = propose("without_fallback")
            witness = first["first_counterexample"]
            need(witness and witness["baseline"] == witness["input"] > witness["candidate"])
            if first["proposals_left"]:
                second = propose("shared")
                if second["proposals_left"]:
                    propose("inline")
            else:
                started = monotonic_ns()
                text = program(self.header, add, mask, "shared")
                self.agent_ns += monotonic_ns()-started
                blocked = self.ask(op="propose", candidate=text,
                                   expected_baseline_sha256=ready["baseline"]["source_sha256"])
                need(blocked == dict(event="budget_exhausted", compared=False,
                                     candidate_sha256=source_hash(text), proposals_left=0))
        else:
            first = propose("shared")
            if first["proposals_left"] and first["candidate_minus_baseline"]["stack_bound_bytes"] == 0:
                propose("inline")
        done = self.ask(op="finish")
        need(done["event"] == "finished" and done["decision_window_expired"] is False)
        return dict(name=label, add=add, mask=mask, baseline=ready["baseline"], budget=ready["budget"],
                    proposals=rows, over_budget_proposal=blocked, result=done)

    def exercise(self):
        short = self.episode("compact", 19, 173, "elf_bytes", 3)
        low = self.episode("shallow", 19, 173, "stack_bound_bytes", 2)
        cap = short["baseline"]["elf_bytes"]
        tight = self.episode("shallow_under_size_cap", 19, 173, "stack_bound_bytes", 2, cap)
        stop = self.episode("one_trial", 47, 26, "elf_bytes", 1)
        need([s["result"]["proposal_index"] for s in (short,low,tight,stop)] == [2,2,0,0])
        need(short["proposals"][1]["candidate_minus_baseline"]["elf_bytes"] < 0)
        need(low["proposals"][1]["candidate_minus_baseline"]["stack_bound_bytes"] < 0)
        need(tight["proposals"][1]["decision"] == "resource_limit")
        need(stop["proposals"][0]["decision"] == "counterexample")
        return [short, low, tight, stop]


def run(seed):
    started = monotonic_ns()
    script = HERE / "search.py"
    with subprocess.Popen([sys.executable, "-I", "-B", str(script), "--approve-compiler-selftest", "--seed", str(seed)],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
        try:
            demo = Demo(child)
            episodes = demo.exercise()
            cost = demo.ask(op="close")
            need(cost["event"] == "closed")
            out, err = child.communicate(timeout=15)
            need(child.returncode == 0 and not out and not err)
        finally:
            if child.poll() is None:
                child.kill()
                child.communicate()
    stat = resource.getrusage(resource.RUSAGE_CHILDREN)
    cost.update(wall_ns=monotonic_ns()-started, discovery_ns=demo.guide["discovery_ns"],
                source_generation_and_oracle_ns=demo.agent_ns,
                child_user_us=round(stat.ru_utime*1e6), child_system_us=round(stat.ru_stime*1e6))
    return dict(schema="hia.a64.external-search.v1", strategy="external scripted client, no model invocation",
                client_sha256=digest(Path(__file__).read_bytes()), policy_sha256=digest(script.read_bytes()),
                service_sha256=demo.guide["service_sha256"], scope=demo.guide["scope"], cost=cost, episodes=episodes)


if __name__ == "__main__":
    import json
    print(json.dumps(run(options().seed), sort_keys=True, indent=2))
