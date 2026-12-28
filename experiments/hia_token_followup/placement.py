"""Register scheduling over closed HIA Core blocks, using the five permitted callee-saved registers."""
from collections import Counter


def choose(block):
    """Maximum weighted interval selection with five tracks via residual shortest paths."""
    starts = {v["name"]: 0 for v in block["params"] if v["type"] != "readbuf"}
    ends = dict(starts)
    freq = Counter()
    for i, op in enumerate(block["ops"], 1):
        for value in op["args"]:
            if value in starts:
                ends[value] = i
                freq[value] += 1
        for v in op["out"]:
            starts[v["name"]] = ends[v["name"]] = i
    end = len(block["ops"]) + 1
    term = block["term"]
    if term["op"] == "ret":
        args = term["values"]
    else:
        args = [term["cond"], *term["then"]["args"], *term["else"]["args"]]
    for value in args:
        if value in starts:
            ends[value] = end
            freq[value] += 1
    regs = ("rbx", "r12", "r13", "r14", "r15")
    # An interval occupies both endpoints. A path using it moves to one
    # position beyond its last use. Empty bypasses cost zero.
    graph = [[] for _ in range(end+2)]
    def edge(i, j, capacity, cost):
        forward = [j, capacity, cost, len(graph[j])]
        backward = [i, 0, -cost, len(graph[i])]
        graph[i].append(forward)
        graph[j].append(backward)
        return forward
    for i in range(end+1):
        edge(i, i+1, len(regs), 0)
    choices = {}
    for name, begin in starts.items():
        duration = ends[name]-begin
        # Count reads saved. Favor intervals that end before a staged
        # branch edge. A shorter span wins when costs tie.
        benefit = 1000*freq[name] + 200*(ends[name]<end) - duration
        choices[name] = edge(begin, ends[name]+1, 1, -benefit)
    for _ in regs:
        cost = [0] + [float("inf")] * (end+1)
        pred = [None] * len(graph)
        for _ in graph:
            changed = False
            for i, arcs in enumerate(graph):
                for arc in arcs:
                    j, cap, price, _ = arc
                    if cap and cost[i]+price < cost[j]:
                        cost[j] = cost[i]+price
                        pred[j] = (i, arc)
                        changed = True
            if not changed:
                break
        j = end+1
        while j:
            i, arc = pred[j]
            arc[1] -= 1
            graph[j][arc[3]][1] += 1
            j = i
    free = {reg:-1 for reg in regs}
    mapping = {}
    for name, begin in starts.items():
        if not choices[name][1]:
            reg = next(r for r in free if free[r] < begin)
            mapping[name] = reg
            free[reg] = ends[name]
    return mapping


def tuned(program, original_plan):
    conf = original_plan(program)
    fn, = program.as_dict()["functions"]
    conf["value_registers"] = {fn["name"]: {name: reg for block in fn["blocks"]
                                            for name, reg in choose(block).items()}}
    return conf
