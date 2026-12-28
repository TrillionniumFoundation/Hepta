"""Explicit scalar register placement for one call-free token counter."""


def plan(program):
    function, = program.as_dict()["functions"]
    slots = {}
    for block in function["blocks"]:
        ops = block["ops"]
        start = {v["name"]: 0 for v in block["params"] if v["type"] != "readbuf"}
        last = dict(start)
        for position, op in enumerate(ops, 1):
            for arg in op["args"]:
                if arg in start:
                    last[arg] = position
            for v in op["out"]:
                start[v["name"]] = last[v["name"]] = position
        term = block["term"]
        if term["op"] == "branch":
            live = [term["cond"], *term["then"]["args"], *term["else"]["args"]]
        elif term["op"] == "ret":
            live = term["values"]
        else:
            live = term["args"]
        for arg in live:
            if arg in last:
                last[arg] = len(ops) + 1
        # Prefer the numerous short-lived temporaries. Keep both inputs and
        # outputs of an instruction distinct, including unused output slots.
        free_after = {reg: -1 for reg in ("rbx", "r12", "r13", "r14", "r15")}
        for name, first in start.items():
            if last[name] - first > 12:
                continue
            for reg, end in free_after.items():
                if end < first:
                    slots[name] = reg
                    free_after[reg] = last[name]
                    break
    name = function["name"]
    return {"schema": "hepta.hia.agent.machine-plan.v5", "core_sha256": program.sha256,
            "block_order": {}, "function_order": [name], "function_alignment": 1,
            "scratch_registers": {"r10": "r10", "r11": "r11"},
            "instruction_selection": {"move_immediate": "mov32_if_exact",
                                      "alu_immediate": "imm8_if_exact", "scalar_select": "cmov_scalar"},
            "value_registers": {name: slots}}
