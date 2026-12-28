"""Agent-side assignment of optional transient registers to ordinary spills."""


def plan_for(checked, base, module):
    fn, = checked.as_dict()["functions"]
    saved = base["value_registers"].get(fn["name"], {})
    extra = {}
    ties = []
    for block in fn["blocks"]:
        uses = {}
        starts = {p["name"]: 0 for p in block["params"] if p["type"] != "readbuf"}
        ends = dict(starts)
        for i, op in enumerate(block["ops"], 1):
            for arg in op["args"]:
                if arg in starts:
                    ends[arg] = i
                    uses[arg] = uses.get(arg, 0) + 1
            if op["op"] != "const":
                for out in op["out"]:
                    starts[out["name"]] = ends[out["name"]] = i
        for arg in module.plans._terminal_arguments(block["term"]):
            if arg in starts:
                ends[arg] = len(block["ops"]) + 1
        # Read-heavy spilled values first, then short intervals.
        claimed = {reg: [] for reg in module.EXTRA}
        def priority(name):
            return (-uses.get(name, 0), ends[name]-starts[name], starts[name])
        for name in sorted(starts, key=priority):
            if name in saved:
                continue
            for reg, occupied in claimed.items():
                if all(last < starts[name] or ends[name] < first for first, last in occupied):
                    extra[name] = reg
                    occupied.append((starts[name], ends[name]))
                    break
        homes = {**saved, **extra}
        for pos, op in enumerate(block["ops"], 1):
            out = op["out"][0]["name"]
            if op["op"] in module.IN_PLACE and out in homes:
                source = op["args"][0]
                if source in homes and ends.get(source) == pos:
                    ties.append(out)
    return {"schema": module.SCHEMA, "base": base, "transient_registers": extra, "in_place": ties}
