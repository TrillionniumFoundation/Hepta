"""One explicit Core-bound v5 plan for the unchanged stateful workloads.

These hand-specified maps are proposals, not a compiler allocator or profit
search. The independent production plan verifier checks every inclusive SSA
lifetime and frame. Histogram word operations retain only callee-saved value
registers; they are not added to the r8/r9 leaf whitelist.
"""
TASKS_SHA256 = "ff4ad7c1456d47ed0bb61ca5bb818fd36ac7b96cd6bb50c8a6b906c200c2be0a"
CORE_SHA256 = "fb52d2d9763e7ae54d515912e7eba3ab2260d469c14b2f400e087998443999b3"


def assignments():
    return {
        "histogram": {
            "seed": "rbx", "capacity": "r12", "bytes": "r13", "size_ok": "r14",
            "initial": "r12", "seed_ok": "r13", "valid": "r12", "zero": "rbx",
            "bad": "rbx", "index": "rbx", "n": "r12", "more": "r13",
            "at": "rbx", "value": "r12", "bin": "r13", "width": "r12",
            "offset": "r14", "previous": "r12", "one": "r13", "updated": "r15",
            "step": "r12", "next": "r13", "ok": "rbx",
        },
        "json_marks": {
            "seed": "rbx", "size": "r12", "capacity": "r13", "size_ok": "r14",
            "max": "r12", "seed_ok": "r13", "valid": "r12", "zero": "r13",
            "bad": "rbx", "index": "rbx", "state": "r12", "n": "r13", "more": "r14",
            "pos": "rbx", "mode": "r12", "byte": "r13", "plain": "r14", "inside": "r15",
            # The long-lived quote/slash/mark constants remain ordinary stack
            # slots. Inputs and outputs at a single instruction still interfere.
            "i": "rbx", "b": "r12", "st": "r13", "two": "r14", "one": "r15",
            "fresh": "r8", "ending": "r13", "escape": "r9", "closing": "r12",
            "escaping": "r13", "mid": "r8", "advanced": "r13", "token": "r14",
            "at": "rbx", "value": "r12", "mask": "r13", "folded": "r14",
            "left": "r13", "right": "r15", "colon": "r9",
            "p0": "r8", "p1": "r13", "p2": "r14", "p3": "r15", "group": "r9",
            "pair": "r8", "punct": "r13", "opening": "r14", "none": "r15",
            "start": "r8", "ordinary": "r9", "mark": "r12", "quoted": "r13",
            "bare": "r15", "after": "r8",
            "offset": "rbx", "carry": "r12", "label": "r13", "step": "r13",
            "next": "r14", "answer": "rbx",
        },
    }


def plan_for(checked):
    from hepta.hia_machine_plan import MachinePlanRejected, validate_plan
    if checked.sha256 != CORE_SHA256:
        raise MachinePlanRejected("stateful v5 plan requires the unchanged original Core")
    functions = checked.as_dict()["functions"]
    return validate_plan(checked, {
        "schema": "hepta.hia.agent.machine-plan.v5", "core_sha256": CORE_SHA256,
        "function_alignment": 64,
        "function_order": [fn["name"] for fn in functions],
        "block_order": {fn["name"]: [b["id"] for b in fn["blocks"]] for fn in functions},
        "scratch_registers": {"r10": "r10", "r11": "r11"},
        "instruction_selection": {"move_immediate": "mov32_if_exact", "alu_immediate": "imm8_if_exact",
                                  "scalar_select": "cmov_scalar"},
        "value_registers": assignments(),
    })
