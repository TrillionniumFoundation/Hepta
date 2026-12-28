"""Reserve the live loop state and the three region outputs across each word."""
from copy import deepcopy


def schedule(program, original, leaf):
    plan = deepcopy(original)
    fn, = program.as_dict()["functions"]
    block, = (b for b in fn["blocks"] if b["id"] == "bulk")
    names = {p["name"] for p in block["params"] + [op["out"][0] for op in block["ops"]]}
    saved = plan["base"]["value_registers"][fn["name"]]
    extra = plan["transient_registers"]
    for name in names:
        saved.pop(name, None)
        extra.pop(name, None)
    ties = [v for v in plan["in_place"] if v not in names]
    plan["in_place"] = ties
    extra.update(pidx="r8", ptotal="r9", prior="rdi", zv_next_prior="rdi", candidate_flags="rsi")
    saved.update(stop_flags="rbx")
    regs = (*leaf.plans.VALUE_REGISTERS, *leaf.EXTRA)
    ends = {}
    for i, op in enumerate(block["ops"]):
        for arg in op["args"]:
            ends[arg] = i
    for arg in leaf.plans._terminal_arguments(block["term"]):
        ends[arg] = len(block["ops"])
    active = {"pidx": "r8", "ptotal": "r9", "zv_next_prior": "rdi", "candidate_flags": "rsi", "stop_flags": "rbx"}
    start = next(i+1 for i, op in enumerate(block["ops"]) if op["out"][0]["name"] == "candidate_flags")
    for i, op in enumerate(block["ops"][start:], start):
        if op["op"] == "const":
            continue
        v = op["out"][0]["name"]
        active = {name:reg for name, reg in active.items() if ends.get(name, -1) >= i}
        reg = next((r for r in regs if r not in active.values()), None)
        if reg is not None:
            (saved if reg in leaf.plans.VALUE_REGISTERS else extra)[v] = reg
            active[v] = reg
            if op["op"] in leaf.IN_PLACE and op["args"][0] in active and ends[op["args"][0]] == i:
                ties.append(v)
    return plan
