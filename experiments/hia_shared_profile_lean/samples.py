"""Check selected expressions against internal HIA functions in the reference VM."""
from collections import Counter
from hashlib import sha256
from itertools import product


def samples(raw, mapping):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    checked = assemble_program(raw)
    if checked.sha256 != "8200dde4c1d9c82d39e126d8600747014f43f48605a5880c5f222085acf59f54":
        raise ValueError("generated emitter Core")
    vm = _Machine(checked, 1000000, 4194304, None, 256)
    data = bytearray(3145728)
    view = _View(_Owner(-1, data), True)
    equations = []

    def put(offset, word):
        data[offset:offset+8] = word.to_bytes(8, "little")

    def invoke(name, *args):
        result, = vm.invoke(vm.functions[mapping[name]["fn"]], args)
        return result

    def equation(term, value):
        equations.append(f"example : {term} = {value} := by decide\n")

    for tag in range(1, 17):
        for op in ("resource_type", "integer_type"):
            equation(f"{op} {tag}", invoke(op, tag))
    for high in (0, 1, 16, 255, 4095):
        put(4096+40, high)
        equation(f"frame {high}", invoke("frame", view))

    # Call loan_call directly after discovery with active loan checking.
    # These are synthetic lookup tables, not complete legal program states.
    put(264, 1)
    put(480, 2)
    put(4096+24, 2)
    cases = Counter()
    for first, second, a, b in product((6, 7), repeat=4):
        for label, right, root in (("distinct", 1, 1), ("same", 1, 0), ("repeated", 0, 0)):
            if not right and first != second:
                continue
            put(40, 0)
            for i, (name, actual, formal, origin) in enumerate(((0, first, a, 0), (right, second, b, root))):
                put(569344+i*8, name)
                put(4096+48+i*8, formal)
                put(2031616+name*16, actual)
                put(2031616+name*16+8, 1)
                put(2711552+name*24, origin)
                put(2711552+name*24+16, 1)
            result = invoke("loan_call", view, 2, 4096)
            code = int.from_bytes(data[40:44], "little")
            if result != 0 or code not in (0, 62):
                raise ValueError("pair outcome")
            # Slot i=1 is compared against j=0. The separate type check
            # occurs in instruction, outside this helper.
            term = f"decide (aliasReject {second} {first} {b} {a} {root} 0)"
            equation(term, "true" if code else "false")
            cases[f"{label}_{code}"] += 1
    for n, expected in ((0, 0), (17, 17), (1, 2), (2, 1)):
        put(40, 0)
        put(4096+24, expected)
        result = invoke("loan_call", view, n, 4096)
        code = int.from_bytes(data[40:44], "little")
        if result != 0 or code not in (0, 24):
            raise ValueError("arity outcome")
        equation(f"decide (arity {n} {expected})", "true" if code else "false")
    text = "".join(equations)
    return text, dict(core_sha256=checked.sha256, checks=len(equations), pairs=cases, steps=vm.steps,
                      equations_sha256=sha256(text.encode()).hexdigest())
