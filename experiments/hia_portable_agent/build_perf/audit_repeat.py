"""Independent standard-library audit of repeat receipts. Reads files, runs no compiler."""
from hashlib import sha256
from itertools import permutations, product
from pathlib import Path
import argparse
import json
import random
from statistics import median
import sys

BASE = Path(__file__).resolve().parent
FROZEN = {
    "repeat.hia.inc": "75cafe5efb78dd411b09ec52d17e872ba565bc15c82713097d41667755918638",
    "verify.hia.inc": "f13209b1da0550a712f76e845e98a4b7a922dc8919874a2757ac1a0106b79082",
    "material.py": "d638ca2a4eb19a5e7e09d65ea2a048fc3185d2ea0f4ba13c82c1a74267671dfa",
    "qualify_repeat.py": "42edc9dbcad2cf164b95ec14b72039d6038b2786152edf6974335ea9d8b143f7",
    "repeat-qualified.json": "475806a98e247694db7374d0b80996c00007af7b7715a114d3ee1238364ca254",
    "time_repeat.py": "2830aad88026720ee80dcad6403834d1bfcdf77115af8827475576a42bdcd684",
    "repeat-small-inputs.json": "dd33e27939c9f01cdc9dc4378dbd9db9e2b61b1f81217eafc6cec20641f3b25b",
    "repeat-self-inputs.json": "d29d7d42112b1594d307ea3a4453a59b859f146af4968bd7ae4ba2670ac6a000",
    "REPEAT_PROTOCOL.md": "01ed6dc5529c46666fa6f270a359abf6387ff2d0325483d8ca81b743c31b96a5",
}
METHODS = ["shipped", "complete", "reuse"]
STAGES = ["input", "lookup", "framing", "compilation", "check"]
SEEDS = {"small":722301, "self":722302}


def exact(cond, reason):
    if not cond:
        raise ValueError(reason)


def wire(doc):
    return json.dumps(doc, sort_keys=True, separators=(",",":"), allow_nan=False).encode()


def read(path):
    raw = path.read_bytes()
    obj = json.loads(raw)
    exact(raw == wire(obj)+b"\n", "canonical "+path.name)
    return obj, sha256(raw).hexdigest()


def amount(t):
    exact(type(t) is int and 0 <= t < 2**60, "clock")
    return t


def plans(suite, roles, files):
    gen = random.Random(SEEDS[suite])
    if suite == "self":
        order = METHODS.copy()
        gen.shuffle(order)
        for i in (0,1,2):
            for role in (("full","shape") if i!=1 else ("shape","full")):
                if role in roles:
                    yield [role,"full","v1",2,i,order.copy() if role=="full" else order[::-1]]
            order = order[1:]+order[:1]
        return
    keys = list(product(sorted(files), ["v1", "v2", "core"], [1,4], ["full","shape"]))
    mapping = {}
    for case in keys:
        mapping[case] = list(permutations(METHODS))
        gen.shuffle(mapping[case])
    gen.shuffle(keys)
    for i in range(6):
        gen.shuffle(keys)
        for case in keys:
            name, spelling, k, role = case
            if role in roles:
                yield [role,name,spelling,k,i,list(mapping[case][i])]


def level(data, key):
    return [row[key]["ns"] for row in data]


def comparison(base, reused):
    ratios = [b/a for a,b in zip(base,reused,strict=True)]
    delta = sum(x-y for x,y in zip(base,reused,strict=True))
    return dict(pairs=len(base),baseline_ns=sum(base),reuse_ns=sum(reused),net_ns=delta,
                faster=sum(y<x for x,y in zip(base,reused,strict=True)),median=median(ratios),ratios=ratios)


def verify(suite, receipt, grade, material, files):
    roles = receipt["profiles"]
    exact(roles in (["full"],["shape"],["full","shape"]), "profiles")
    exact(receipt["schema"]=="hepta.hia.agent-repeated-emission.session.v1" and
          receipt["suite"]==suite and receipt["seed"]==SEEDS[suite] and
          receipt["qualification"]==FROZEN["repeat-qualified.json"] and
          receipt["manifest"]==FROZEN[f"repeat-{suite}-inputs.json"] and
          receipt["driver"]==FROZEN["time_repeat.py"] and
          receipt["shipped"]==material["host"] and receipt["candidates"]==material["products"] and
          receipt["phases"]==STAGES and receipt["methods"]==METHODS and
          receipt["clock"]=="CLOCK_MONOTONIC_RAW", "identity")
    if suite=="self":
        obj = files["full"]
        exact(obj["inputs"]["v1"]["sha256"]==material["originals"]["full"] and
              obj["outputs"]["full"]["sha256"]==material["host"]["full"] and
              obj["outputs"]["shape"]["sha256"]!=material["host"]["full"], "self image")
    for state in (receipt["before"],receipt["after"]):
        exact(state["model"]==receipt["before"]["model"] and state["abi"]=="x86_64" and
              state["system"]=="Linux" and state["processor"]==receipt["cpu"] and
              state["affinity"]==[receipt["cpu"]], "host")
    setup = {}
    exact(set(receipt["preparation"])==set(roles), "candidate set")
    for key, fees in receipt["preparation"].items():
        setup[key] = amount(fees["wall_ns"])
        phases = fees["stages"]
        exact(set(phases)=={"material","compile","verify_write"} and
              0 < sum(amount(x) for x in phases.values()) <= setup[key] and min(phases.values())>0,"charges")
    orders, table = {}, {}
    observations = calls = moves = total = 0
    for intended, block in zip(plans(suite,roles,files),receipt["samples"],strict=True):
        exact(block["schedule"]==intended, "reconstructed schedule")
        role, name, spelling, k, turn, order = intended
        key = (role,name,spelling,k)
        orders.setdefault(key,[]).append(tuple(order))
        items = {}
        for expected, entry in zip(order,block["arms"],strict=True):
            ticks = sum(amount(t) for t in entry["phases"])
            exact(len(entry["phases"])==5 and min(entry["phases"][1],entry["phases"][3]) > 0 and
                  amount(entry["ns"])==ticks and entry["arm"]==expected and
                  entry["output"]==files[name]["outputs"][role]["sha256"] and
                  type(entry["moved"]) is int and entry["moved"] in (0,1),"single response")
            moves += entry["moved"]
            items[expected] = entry
            observations += 1
            calls += k
            total += ticks
        table.setdefault(key, []).append(items)
    shared = sum(amount(receipt[k]) for k in ("fixtures_ns","verification_ns","cleanup_ns"))
    exact(shared+sum(setup.values())+total<=amount(receipt["wall_ns"]),"accounting")
    exact(observations==len(roles)*(216 if suite=="small" else 9) and
          calls==len(roles)*(540 if suite=="small" else 18),"totals")
    cells = {}
    for key, rows in table.items():
        schedule = orders[key]
        if suite=="small":
            exact(set(schedule)==set(permutations(METHODS)), "all permutations")
        else:
            exact(len(schedule)==3 and all(set(x)==set(METHODS) for x in zip(*schedule,strict=True)),
                  "balanced positions")
        comparisons = {k: comparison(level(rows,k),level(rows,"reuse")) for k in ("shipped","complete")}
        passed = all(item["net_ns"]>0 and item["median"]<.95 and
                     item["faster"] >= (4 if suite=="small" else 2) for item in comparisons.values())
        phases = {arm:{stage:sum(row[arm]["phases"][i] for row in rows) for i,stage in enumerate(STAGES)}
                  for arm in METHODS}
        label = "/".join(map(str,key))
        cells[label] = dict(contrasts=comparisons,stages=phases,gain=not moves and passed)
    ledgers, details = {}, {}
    for role in roles:
        ledgers[role], details[role] = {}, {}
        for k in ([1,4] if suite=="small" else [2]):
            selected = [r for key,rows in table.items() if key[0]==role and key[-1]==k for r in rows]
            costs = {arm:sum(level(selected,arm)) for arm in METHODS}
            net = {arm:costs[arm]-costs["reuse"] for arm in METHODS[:2]}
            overall = net["shipped"]-setup[role]
            accepted = all(cells["/".join(map(str,key))]["gain"] for key in table if key[0]==role and key[-1]==k)
            ledgers[role][str(k)] = dict(net_ns=net,preparation_ns=setup[role],from_source_ns=overall,
                                          including_shared_ns=overall-shared,all_cells=accepted)
            details[role][str(k)] = dict(total_ns=costs,selected_requests=len(selected),
                                          reuse_lookup_ns=sum(row["reuse"]["phases"][1] for row in selected),
                                          reuse_framing_ns=sum(row["reuse"]["phases"][2] for row in selected))
    group = "4" if suite=="small" else "2"
    score = dict(suite=suite,roles=roles,cells=cells,ledgers=ledgers,requested_emissions=calls,
                 observations=observations,cpu_changes=moves,action_ns=total,common_preparation_ns=shared,
                 wall_ns=receipt["wall_ns"],cpu_ns=amount(receipt["cpu_ns"]),
                 primary=all(x[group]["all_cells"] for x in ledgers.values()),
                 cold=not moves and all(x[group]["from_source_ns"]>0 for x in ledgers.values()),
                 including_shared=not moves and all(x[group]["including_shared_ns"]>0 for x in ledgers.values()))
    exact(wire(grade)==wire(score)==wire(receipt["score"]), "independent recomputation")
    return dict(details=details,requested_emissions=calls,observations=observations,cpu_changes=moves,
                primary=score["primary"],cold=score["cold"],including_shared=score["including_shared"])


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--suite",choices=SEEDS,required=True)
    cli.add_argument("--results",type=Path,default=BASE)
    args=cli.parse_args()
    for name, pin in FROZEN.items():
        exact(sha256((BASE/name).read_bytes()).hexdigest()==pin, "frozen "+name)
    material, _=read(BASE/"repeat-qualified.json")
    files, _=read(BASE/f"repeat-{args.suite}-inputs.json")
    receipt, a=read(args.results/f"repeat-{args.suite}.json")
    grade, b=read(args.results/f"repeat-{args.suite}.score.json")
    result=verify(args.suite,receipt,grade,material,files)
    result.update(schema="hepta.hia.agent-repeated-emission.audit.v1",raw=a,score=b,
                  scope="No code generation. Independent reconstruction of the recorded timings.",
                  driver=sha256(Path(__file__).read_bytes()).hexdigest())
    sys.stdout.buffer.write(wire(result)+b"\n")


if __name__=="__main__":
    main()
