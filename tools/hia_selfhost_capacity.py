"""Independent boundary fixtures for the bounded Selfhost-Core v5 capacity.

The fixture renderer only creates ordinary assembly bytes. All admission is
performed by the general Core checker before B0 and again by each native
successor. Over-budget inputs are retained; no checker limit is monkeypatched.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json

from tools.hia_selfhost_cases import HEADER
from tools.hia_selfhost_limits import (MAX_INSTRUCTIONS, MAX_CORE_NODES,
    MAX_FUNCTIONS, MAX_BLOCKS, MAX_RELOCATIONS, MODULE_MAX_RELOCATIONS,
    MODULE_MAX_FUNCTIONS, MODULE_MAX_BLOCKS)


def count_nodes(value):
    """Count a complete fixture tree, independently of native parser charges."""
    pending, total = [value], 0
    while pending:
        current = pending.pop()
        total += 1
        if isinstance(current, dict):
            pending.extend(current.values())
        elif isinstance(current, list):
            pending.extend(current)
    return total


def instruction_capacity_source(instructions):
    if not 3072 <= instructions <= MAX_INSTRUCTIONS + 1:
        raise ValueError(f"capacity fixture requires 3072..{MAX_INSTRUCTIONS + 1} operations")
    functions = (instructions + 1023) // 1024
    remaining, lines = instructions, []
    for fn in range(functions):
        size = min(1024, remaining)
        remaining -= size
        if fn == 0:
            lines += [HEADER, '  v3:u32 = const() {"value":0}\n']
            current, serial, overhead = 3, 4, 2
        else:
            lines += [f"fn f{fn}(v0:u32) -> (u32) effects(read,write,trap) entry(b0)\n",
                      "block b0(v0:u32)\n"]
            current, serial, overhead = 0, 1, 1
        one = serial
        lines.append(f'  v{one}:u32 = const() {{"value":1}}\n')
        serial += 1
        has_call = fn + 1 < functions
        for _ in range(size - overhead - int(has_call)):
            lines.append(f"  v{serial}:u32 = int.add.wrap(v{current},v{one})\n")
            current, serial = serial, serial + 1
        if has_call:
            lines.append(f'  v{serial}:u32 = call(v{current}) {{"function":"f{fn + 1}"}}\n')
            current = serial
        lines.append(f"  ret(v{current})\nend\n")
    return "".join(lines).encode(), instructions - 2 * functions


def instruction_boundaries():
    # Retain both historical limits/+1 as real inputs in the new profile.
    return tuple(dict.fromkeys((3072, 3073, 8192, 8193, MAX_INSTRUCTIONS, MAX_INSTRUCTIONS + 1)))


def dense_relocation_source(*, allocating=False):
    """Ordinary source with >12000 call/edge records, within all other caps.

    Each helper block has one bool parameter and six zero-result leaf calls.
    This avoids exhausting 2048 SSA names while exercising 1536 total blocks.
    The allocating variant places its two external calls in the last helper,
    after the old relocation boundary, and retains the ordinary owned ABI.
    """
    if type(allocating) is not bool:
        raise ValueError("dense allocation selection must be an explicit bool")
    effects = "alloc,read,write,trap" if allocating else "read,write,trap"
    header = HEADER.replace("effects(read,write,trap)", f"effects({effects})")
    if allocating:
        header = header.replace("v8 selfhost\n", "v8 selfhost_elf\n", 1)
    lines = [header, '  v3:bool = const() {"value":true}\n',
             '  v4:u32 = call(v3) {"function":"f1"}\n', "  ret(v4)\nend\n"]
    for number, blocks in enumerate((256, 256, 256, 256, 255, 255), 1):
        lines.append(f"fn f{number}(v0:bool) -> (u32) effects({effects}) entry(b0)\n")
        for block in range(blocks):
            lines.append(f"block b{block}(v{block}:bool)\n")
            lines.extend(['  _ = call() {"function":"f7"}\n'] * 6)
            if block + 1 < blocks:
                lines.append(f"  branch v{block} b{block + 1}(v{block}) b{block + 1}(v{block})\n")
            else:
                if number < 6:
                    lines.append(f'  v{blocks}:u32 = call(v{block}) {{"function":"f{number + 1}"}}\n')
                else:
                    if allocating:
                        lines.extend([f'  v{blocks + 1}:usize = const() {{"value":8}}\n',
                            f"  v{blocks + 2}:buffer,v{blocks + 3}:bool = buffer.try_new(v{blocks + 1})\n",
                            f"  _ = owner.drop(v{blocks + 2})\n"])
                    lines.append(f'  v{blocks}:u32 = const() {{"value":37}}\n')
                lines.append(f"  ret(v{blocks})\n")
        lines.append("end\n")
    lines.extend(["fn f7() -> () effects(read,write,trap) entry(b0)\n",
                  "block b0()\n  ret()\nend\n"])
    source = "".join(lines).encode()
    if len(source) > 1 << 20:
        raise AssertionError("dense fixture exceeds separate source-byte admission")
    return source, 37


def dense_relocation_reference(*, allocating=False):
    # Keep the original >12000-record witnesses at exactly 1536 blocks.
    # Slot growth has separate new inputs and must not silently rewrite them.
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import execute_program
    source, expected = dense_relocation_source(allocating=allocating)
    checked = assemble_program(source)
    document = checked.as_dict()
    functions = document["functions"]
    blocks = [block for function in functions for block in function["blocks"]]
    ops = [op for block in blocks for op in block["ops"]]
    per_function = [{"function": fn["name"], "blocks": len(fn["blocks"]),
        "ssa_names": len({p["name"] for b in fn["blocks"]
                          for p in [*b["params"], *(v for op in b["ops"] for v in op["out"]) ]})}
        for fn in functions]
    calls = sum(op["op"] == "call" for op in ops)
    edges = sum(2 if block["term"]["op"] == "branch" else 0 for block in blocks)
    external_calls = sum(op["op"] in ("buffer.try_new", "owner.drop") for op in ops)
    # Both fixtures select the historical borrowed entry ABI without explicit
    # exports. Its public wrapper calls f0 once; this record is not a Core op.
    if document.get("exports") or document["module"] not in ("selfhost", "selfhost_elf"):
        raise AssertionError("dense fixture no longer selects the default entry wrapper")
    wrapper_relocations = 1
    entry_relocations = sum(fn["entry"] != fn["blocks"][0]["id"] for fn in functions)
    relocations = calls + edges + external_calls + wrapper_relocations + entry_relocations
    if (len(functions) > MAX_FUNCTIONS or len(blocks) != 1536
            or len(ops) > MAX_INSTRUCTIONS or any(row["blocks"] > 256 or row["ssa_names"] > 2048 for row in per_function)
            or not MODULE_MAX_RELOCATIONS < relocations <= MAX_RELOCATIONS):
        raise AssertionError("dense fixture does not cross only the intended old relocation boundary")
    if allocating:
        from tools.hia_selfhost_owned_elf_cases import reference
        execution = reference({"source": source.decode(), "expected_result": expected,
                               "expected_output_hex": (b"\xa5" * 8).hex()})
        scalar_change = None
    else:
        scalar = deepcopy(document)
        scalar["functions"][0]["params"] = []
        scalar["functions"][0]["blocks"][0]["params"] = []
        execution = execute_program(scalar, "f0", [])
        scalar_change = "remove three unused borrowed entry parameters; all operations and control flow unchanged"
    if execution["result"] != expected:
        raise AssertionError("dense fixture independent execution differs")
    return {"case": "dense-relocations-owned-elf" if allocating else "dense-relocations-flat",
        "source_sha256": sha256(source).hexdigest(), "source_bytes": len(source),
        "core_sha256": checked.sha256, "core_nodes": count_nodes(document),
        "canonical_bytes": len(json.dumps(document, sort_keys=True, separators=(",", ":")).encode()),
        "functions": len(functions), "blocks": len(blocks), "instructions": len(ops),
        "per_function": per_function, "calls": calls, "edge_records": edges,
        "external_calls": external_calls, "wrapper_relocations": wrapper_relocations,
        "entry_relocations": entry_relocations, "relative_relocations": relocations,
        "general_core": "accepted", "expected_result": expected,
        "reference_result": execution, "scalar_reference_change": scalar_change}


def _fixture_assembly(document):
    # Intentionally does not call render_assembly: that would reject limit+1
    # before the native compiler could observe the original source bytes.
    def params(values):
        return ",".join(p["name"] + ":" + p["type"] for p in values)
    lines = ["hia-asm.v1 hepta.hia.program.v8 selfhost"]
    for fn in document["functions"]:
        lines.append(f'fn {fn["name"]}({params(fn["params"])}) -> ({fn["returns"][0]}) effects({",".join(fn["effects"])}) entry(b0)')
        for block in fn["blocks"]:
            lines.append(f'block {block["id"]}({params(block["params"])})')
            for op in block["ops"]:
                line = f'{params(op["out"]) or "_"}={op["op"]}({",".join(op["args"])})'
                if op["attrs"]:
                    line += " " + json.dumps(op["attrs"], separators=(",", ":"))
                lines.append(line)
            term = block["term"]
            if term["op"] == "ret":
                lines.append("ret(" + ",".join(term["values"]) + ")")
            else:
                left, right = term["then"], term["else"]
                lines.append(f'branch {term["cond"]} {left["target"]}({",".join(left["args"])}) {right["target"]}({",".join(right["args"])})')
        lines.append("end")
    return ("\n".join(lines) + "\n").encode()


def structural_capacity_fixture(over=False, *, allocating=False):
    """Exactly 262144 or 262145 Core nodes, below all other source limits."""
    def op(name, args, output, attrs=None):
        return {"op": name, "args": args, "out": [output], "attrs": attrs or {}}
    root_params = [{"name": "v0", "type": "readbuf"},
                   {"name": "v1", "type": "mutbuf"},
                   {"name": "v2", "type": "mutbuf"}]
    functions = [{"name": "f0", "params": root_params, "returns": ["u32"],
        "effects": ["read", "write", "trap"], "entry": "b0", "blocks": [{
            "id": "b0", "params": deepcopy(root_params),
            "ops": [op("const", [], {"name": "v3", "type": "u32"}, {"value": 0})],
            "term": {"op": "ret", "values": ["v3"]}}]}]
    for fn in range(1, 17):
        block_count = 1 if fn == 16 else 53
        blocks, serial = [], 16 * block_count
        for block in range(block_count):
            params = [{"name": f"v{16 * block + i}", "type": "bool" if i == 15 else "u8"}
                      for i in range(16)]
            names = [p["name"] for p in params]
            operations = []
            if fn != 16 and block == 0:
                for _ in range(500 + (7 if fn == 1 else 0)):
                    operations.append(op("call", names, {"name": f"v{serial}", "type": "u8"}, {"function": "f16"}))
                    serial += 1
                if fn == 1:
                    for _ in range(3):
                        operations.append(op("int.add.wrap", names[:2], {"name": f"v{serial}", "type": "u8"}))
                        serial += 1
                    extra_operand = over and not allocating
                    operations.append(op("int.add.wrap" if extra_operand else "const",
                        names[:2] if extra_operand else [], {"name": f"v{serial}", "type": "u8"},
                        {} if extra_operand else {"value": 0}))
                    serial += 1
            if block + 1 == block_count:
                term = {"op": "ret", "values": [names[0]]}
            else:
                edge = {"target": f"b{block + 1}", "args": names}
                term = {"op": "branch", "cond": names[15], "then": edge, "else": deepcopy(edge)}
            blocks.append({"id": f"b{block}", "params": params, "ops": operations, "term": term})
        functions.append({"name": f"f{fn}", "params": deepcopy(blocks[0]["params"]),
                          "returns": ["u8"], "effects": ["read", "write", "trap"],
                          "entry": "b0", "blocks": blocks})
    if allocating:
        # Declaring an unused alloc effect is valid Core and adds exactly one
        # structural node. Keep the allowed control at the exact same limit by
        # replacing one unused two-operand arithmetic result with a constant.
        functions[0]["effects"].insert(0, "alloc")
        if not over:
            arithmetic = next(ins for ins in functions[1]["blocks"][0]["ops"]
                              if ins["op"] == "int.add.wrap")
            arithmetic.update(op="const", args=[], attrs={"value": 0})
    document = {"schema": "hepta.hia.program.v8", "module": "selfhost", "functions": functions}
    if count_nodes(document) != MAX_CORE_NODES + int(over):
        raise AssertionError("structural fixture is not at its declared boundary")
    source = _fixture_assembly(document)
    if len(source) > 1 << 20:
        raise AssertionError("structural fixture exceeds the separate source byte limit")
    return source, document


def independent_capacity_reference():
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import HIAProgramRejected, execute_program
    observations = []
    for size in instruction_boundaries():
        source, expected = instruction_capacity_source(size)
        checked = assemble_program(source)
        scalar = checked.as_dict()
        # These borrowed entry parameters are unused. Retain every operation,
        # branch and call while making the entry invocable by the scalar VM.
        scalar["functions"][0]["params"] = []
        scalar["functions"][0]["blocks"][0]["params"] = []
        result = execute_program(scalar, "f0", [])
        if result["result"] != expected:
            raise AssertionError("independent Core execution disagrees with integer oracle")
        observations.append({"case": "instructions-" + str(size), "instructions": size,
            "source_bytes": len(source), "source_sha256": sha256(source).hexdigest(),
            "core_sha256": checked.sha256, "core_nodes": count_nodes(checked.as_dict()),
            "expected_result": expected, "general_core": "accepted", "reference_result": result,
            "scalar_reference_change": "remove three unused borrowed entry parameters; all operations and control flow unchanged",
            "selfhost_profile_expected": "accepted" if size <= MAX_INSTRUCTIONS else "instruction_limit_rejected"})
    for allocating, over in ((False, False), (False, True), (True, False), (True, True)):
        source, document = structural_capacity_fixture(over, allocating=allocating)
        entry = {"case": ("structural-alloc-nodes-" if allocating else "structural-nodes-") + str(MAX_CORE_NODES + int(over)),
            "source_sha256": sha256(source).hexdigest(), "source_bytes": len(source),
            "core_nodes": count_nodes(document),
            "canonical_bytes": len(json.dumps(document, sort_keys=True, separators=(",", ":")).encode())}
        try:
            checked = assemble_program(source)
        except HIAProgramRejected as exc:
            if not over or exc.code != "E_HIA_LIMIT":
                raise
            entry.update(general_core="rejected", code=exc.code)
        else:
            if over or checked.as_dict() != document:
                raise AssertionError("structural reference admitted the wrong tree")
            entry.update(general_core="accepted", core_sha256=checked.sha256)
        observations.append(entry)
    observations.extend(dense_relocation_reference(allocating=allocating) for allocating in (False, True))
    observations.extend(slot_capacity_reference())
    return {"profile_instruction_limit": MAX_INSTRUCTIONS, "core_node_limit": MAX_CORE_NODES,
            "observations": observations}


def qualify_capacity(directory, compilers, checks, reference):
    from tools.qualify_hia_selfhost import (INVALID, NO_SPACE, compile_stage, invoke,
                                          inspect_selfhost_object, digest, observe_native_tool)
    observations = []
    refs = {r["case"]: r for r in reference["observations"]}
    for label, compiler in compilers:
        for size in (n for n in instruction_boundaries() if n <= MAX_INSTRUCTIONS):
            case = label + "-capacity-" + str(size)
            source, expected = instruction_capacity_source(size)
            image, build = compile_stage(directory, case, compiler, source, workspace_fill=0xa7)
            observations.append(build)
            header = build["workspace_header"]
            checks[case + "-counts"] = (header["112"] == size
                and header["248"] == refs["instructions-" + str(size)]["core_nodes"])
            run, _ = invoke(directory, case + "-run", image, b"", capacity=0, workspace_size=0)
            checks[case + "-behavior"] = (run.get("status") == "returned" and run.get("core_u32") == expected)
            observations.append(run)
            if size == MAX_INSTRUCTIONS:
                obj, obj_build = compile_stage(directory, case + "-elf", compiler,
                    source.replace(b"v8 selfhost\n", b"v8 selfhost_elf\n", 1), output_extension=".o")
                inspection = inspect_selfhost_object(obj.read_bytes())
                checks[case + "-elf-text"] = inspection["text_sha256"] == digest(image.read_bytes())
                observations.append({**obj_build, "object_inspection": inspection})
                short, _ = invoke(directory, case + "-short-output", compiler, source,
                                  capacity=build["produced_bytes"] - 1)
                checks[case + "-preflight"] = (short.get("status") == "returned"
                    and short.get("core_u32") == NO_SPACE and short.get("output_unchanged")
                    and short.get("workspace_header", {}).get("224") == header["224"])
                observations.append(short)
        source, _ = instruction_capacity_source(MAX_INSTRUCTIONS + 1)
        case = label + "-capacity-over-limit"
        rejected, _ = invoke(directory, case, compiler, source)
        checks[case] = (rejected.get("status") == "returned" and rejected.get("core_u32") == INVALID
            and rejected.get("output_unchanged") and rejected.get("source_unchanged")
            and rejected.get("workspace_header", {}).get("40") == 54)
        observations.append(rejected)
        observations.extend(qualify_slot_capacity(directory, label, compiler, checks, reference))
        for allocating in (False, True):
            key = "dense-relocations-owned-elf" if allocating else "dense-relocations-flat"
            case = label + "-" + key
            source, expected = dense_relocation_source(allocating=allocating)
            ref = refs[key]
            image, build = compile_stage(directory, case, compiler, source,
                workspace_fill=0xa7, output_extension=".o" if allocating else ".image.bin")
            header = build["workspace_header"]
            checks[case + "-counts"] = (header["112"] == ref["instructions"]
                and header["80"] == ref["blocks"] and header["1024"] == ref["functions"]
                and header["248"] == ref["core_nodes"]
                and header["224"] == ref["relative_relocations"] > MODULE_MAX_RELOCATIONS)
            observations.append(build)
            if allocating:
                from tools.qualify_hia_selfhost_owned_elf import inspect_owned_object
                inspection = inspect_owned_object(image.read_bytes())
                checks[case + "-closed-external-records"] = (
                    len(inspection["external_relocations"]) == ref["external_calls"] == 2
                    and [row["symbol"] for row in inspection["external_relocations"]] == ["calloc", "free"])
                linked = directory / (case + ".so")
                link = observe_native_tool(directory, case + "-link", "ld", ["-m", "elf_x86_64", "-shared",
                    "-z", "defs", "-z", "noexecstack", "-z", "relro", "-z", "now", "--build-id=none", image, "-lc", "-o", linked])
                observations.append({"case": case, "object_inspection": inspection, "link": link,
                                     "linked_sha256": digest(linked.read_bytes())})
                run, _ = invoke(directory, case + "-run", linked, b"", image_format="linked-selfhost",
                                capacity=0, workspace_size=0)
            else:
                run, _ = invoke(directory, case + "-run", image, b"", capacity=0, workspace_size=0)
                obj, obj_build = compile_stage(directory, case + "-elf", compiler,
                    source.replace(b"v8 selfhost\n", b"v8 selfhost_elf\n", 1), output_extension=".o")
                inspection = inspect_selfhost_object(obj.read_bytes())
                checks[case + "-elf-text"] = inspection["text_sha256"] == digest(image.read_bytes())
                observations.append({**obj_build, "object_inspection": inspection})
            checks[case + "-behavior"] = (run.get("status") == "returned"
                and run.get("core_u32") == expected and run.get("source_unchanged") is True)
            observations.append(run)
            short, _ = invoke(directory, case + "-short-output", compiler, source,
                              capacity=build["produced_bytes"] - 1, workspace_fill=0xa7)
            checks[case + "-preflight"] = (short.get("status") == "returned"
                and short.get("core_u32") == NO_SPACE and short.get("output_unchanged") is True
                and short.get("source_unchanged") is True
                and short.get("workspace_header", {}).get("224") == header["224"])
            observations.append(short)
        for allocating, over in ((False, False), (False, True), (True, False), (True, True)):
            source, _ = structural_capacity_fixture(over, allocating=allocating)
            case = label + ("-capacity-alloc-nodes-" if allocating else "-capacity-nodes-") + str(MAX_CORE_NODES + int(over))
            result, _ = invoke(directory, case, compiler, source, capacity=32, workspace_fill=0xa7)
            # The exact-limit source passes semantic/node checks and reaches
            # output preflight. +1 must be rejected in pass zero, before output.
            checks[case] = (result.get("status") == "returned"
                and result.get("core_u32") == (INVALID if over else NO_SPACE)
                and result.get("output_unchanged") and result.get("source_unchanged")
                and result.get("workspace_header", {}).get("248") == MAX_CORE_NODES + int(over)
                and result.get("workspace_header", {}).get("40") == (58 if over else 0))
            observations.append(result)
    return observations


def function_slot_capacity_source(function_count):
    """Exercise the last function name, a backward call and the entire DAG."""
    if type(function_count) is not int or not 2 <= function_count <= MAX_FUNCTIONS + 1:
        raise ValueError("function-slot fixture is outside its explicit boundary domain")
    source = (HEADER + '  v3:u32 = const() {"value":1}\n'
              f'  v4:u32 = call(v3) {{"function":"slot_fn{function_count - 1}"}}\n'
              "  ret(v4)\nend\n")
    source += "fn slot_fn1(v0:u32) -> (u32) effects(read,write,trap) entry(b0)\n"
    source += "block b0(v0:u32)\n  ret(v0)\nend\n"
    for number in range(2, function_count):
        source += (f"fn slot_fn{number}(v0:u32) -> (u32) effects(read,write,trap) entry(b0)\n"
                   "block b0(v0:u32)\n"
                   '  v1:u32 = const() {"value":1}\n'
                   "  v2:u32 = int.add.wrap(v0,v1)\n"
                   f'  v3:u32 = call(v2) {{"function":"slot_fn{number - 1}"}}\n'
                   "  ret(v3)\nend\n")
    return source.encode(), function_count - 1


def block_slot_capacity_source(total_blocks):
    """Visit every block across <=256-block functions and return the count."""
    if type(total_blocks) is not int or not 2 <= total_blocks <= MAX_BLOCKS + 1:
        raise ValueError("block-slot fixture is outside its explicit boundary domain")
    lines = [HEADER, '  v3:u32 = const() {"value":0}\n',
             '  v4:u32 = call(v3) {"function":"f1"}\n', "  ret(v4)\nend\n"]
    remaining, number = total_blocks - 1, 1
    while remaining:
        blocks = min(remaining, 256)
        remaining -= blocks
        lines.append(f"fn f{number}(v0:u32) -> (u32) effects(read,write,trap) entry(b0)\n")
        for block in range(blocks):
            current = 3 * block
            lines.extend([f"block b{block}(v{current}:u32)\n",
                          f'  v{current + 1}:u32 = const() {{"value":1}}\n',
                          f"  v{current + 2}:u32 = int.add.wrap(v{current},v{current + 1})\n"])
            if block + 1 < blocks:
                lines.append(f"  jump b{block + 1}(v{current + 2})\n")
            elif remaining:
                lines.extend([f'  v{current + 3}:u32 = call(v{current + 2}) {{"function":"f{number + 1}"}}\n',
                              f"  ret(v{current + 3})\n"])
            else:
                lines.append(f"  ret(v{current + 2})\n")
        lines.append("end\n")
        number += 1
    return "".join(lines).encode(), total_blocks - 1


def block_definition_overflow_source(block_limit):
    """Reach exactly the chosen table limit, then define one extra block.

    All jumps stay below the chosen limit. A forward function call reaches
    the extra one-block function, so its definition is the first overflow.
    """
    if type(block_limit) is not int or block_limit not in (MODULE_MAX_BLOCKS, MAX_BLOCKS):
        raise ValueError("definition-overflow fixture requires a declared slot profile")
    source, expected = block_slot_capacity_source(block_limit)
    functions = 1 + (block_limit - 1 + 255) // 256
    last_blocks = (block_limit - 2) % 256 + 1
    result = 3 * (last_blocks - 1) + 2
    suffix = f"  ret(v{result})\nend\n".encode()
    if not source.endswith(suffix) or expected != block_limit - 1:
        raise AssertionError("base block-chain final return differs")
    tail = (f'  v{result + 1}:u32 = call(v{result}) {{"function":"f{functions}"}}\n'
            f"  ret(v{result + 1})\nend\n"
            f"fn f{functions}(v0:u32) -> (u32) effects(read,write,trap) entry(b0)\n"
            "block b0(v0:u32)\n"
            '  v1:u32 = const() {"value":1}\n'
            "  v2:u32 = int.add.wrap(v0,v1)\n"
            "  ret(v2)\nend\n")
    return source[:-len(suffix)] + tail.encode(), block_limit


def block_definition_capacity_reference():
    """Independently check and execute both definition-first overflow inputs."""
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import execute_program
    rows = []
    for limit in (MODULE_MAX_BLOCKS, MAX_BLOCKS):
        source, expected = block_definition_overflow_source(limit)
        checked = assemble_program(source)
        document = checked.as_dict()
        functions = document["functions"]
        blocks = [block for function in functions for block in function["blocks"]]
        operations = [op for block in blocks for op in block["ops"]]
        calls = sum(op["op"] == "call" for op in operations)
        expected_functions = 2 + (limit - 1 + 255) // 256
        expected_blocks = limit + 1
        per_function = [{"function": fn["name"], "blocks": len(fn["blocks"]),
            "ssa_names": len({p["name"] for block in fn["blocks"]
                              for p in [*block["params"], *(v for op in block["ops"] for v in op["out"]) ]})}
            for fn in functions]
        before_extra = sum(len(fn["blocks"]) for fn in functions[:-1])
        last_term = functions[-2]["blocks"][-1]
        last_call = last_term["ops"][-1]
        if (len(functions) != expected_functions or len(blocks) != expected_blocks
                or len(operations) != 2 * expected_blocks + expected_functions - 2
                or calls != expected_functions - 1 or before_extra != limit
                or len(functions[-1]["blocks"]) != 1
                or last_call["op"] != "call" or last_call["attrs"]["function"] != functions[-1]["name"]
                or last_term["term"] != {"op": "ret", "values": [last_call["out"][0]["name"]]}
                or len(source) > 1 << 20 or count_nodes(document) > MAX_CORE_NODES
                or len(checked.canonical_bytes) > 8 << 20
                or any(row["blocks"] > 256 or row["ssa_names"] > 2048 for row in per_function)):
            raise AssertionError("definition-overflow input crosses another limit or earlier edge")
        scalar = deepcopy(document)
        scalar["functions"][0]["params"] = []
        scalar["functions"][0]["blocks"][0]["params"] = []
        execution = execute_program(scalar, "f0", [], max_call_depth=expected_functions)
        if execution["result"] != expected:
            raise AssertionError("definition-overflow independent execution differs")
        rows.append({"case": "slots-block-definition-" + str(limit + 1), "slot_kind": "block-definition",
            "slot_count": limit + 1, "definition_limit": limit, "source_sha256": sha256(source).hexdigest(),
            "source_bytes": len(source), "core_sha256": checked.sha256, "core_nodes": count_nodes(document),
            "canonical_bytes": len(checked.canonical_bytes), "functions": len(functions), "blocks": len(blocks),
            "instructions": len(operations), "calls": calls, "per_function": per_function,
            "expected_result": expected, "general_core": "accepted", "reference_result": execution,
            "blocks_before_extra_function": before_extra, "extra_function": functions[-1]["name"],
            "native_refusal_error_for_matching_limit": 11,
            "selfhost_profile_expected": "accepted" if limit + 1 <= MAX_BLOCKS else "slot_limit_rejected",
            "retained_slot_profile_expected": "accepted" if limit + 1 <= MODULE_MAX_BLOCKS else "slot_limit_rejected",
            "scalar_reference_change": "remove three unused borrowed entry parameters; all operations and control flow unchanged"})
    return rows


def slot_capacity_cases():
    # Historical limits/+1 remain distinct source inputs. The new profile
    # admits them; the retained old compiler keeps its original refusals.
    return tuple(("functions", count) for count in
                 dict.fromkeys((MODULE_MAX_FUNCTIONS, MODULE_MAX_FUNCTIONS + 1,
                                MAX_FUNCTIONS, MAX_FUNCTIONS + 1))) + tuple(
                 ("blocks", count) for count in
                 dict.fromkeys((MODULE_MAX_BLOCKS, MODULE_MAX_BLOCKS + 1,
                                MAX_BLOCKS, MAX_BLOCKS + 1)))


def slot_capacity_reference():
    """Independent Core counts/execution; not native capacity admission."""
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import execute_program
    rows = []
    for kind, count in slot_capacity_cases():
        source, expected = (function_slot_capacity_source(count) if kind == "functions"
                            else block_slot_capacity_source(count))
        checked = assemble_program(source)
        document = checked.as_dict()
        functions = document["functions"]
        blocks = [block for function in functions for block in function["blocks"]]
        operations = [op for block in blocks for op in block["ops"]]
        expected_functions = count if kind == "functions" else 1 + (count - 1 + 255) // 256
        expected_blocks = count
        expected_operations = 3 * count - 4 if kind == "functions" else 2 * count + expected_functions - 2
        calls = sum(op["op"] == "call" for op in operations)
        per_function = [{"function": fn["name"], "blocks": len(fn["blocks"]),
            "ssa_names": len({p["name"] for block in fn["blocks"]
                              for p in [*block["params"], *(v for op in block["ops"] for v in op["out"]) ]})}
            for fn in functions]
        if (len(functions) != expected_functions or len(blocks) != expected_blocks
                or len(operations) != expected_operations or calls != expected_functions - 1
                or len(source) > 1 << 20 or count_nodes(document) > MAX_CORE_NODES
                or len(checked.canonical_bytes) > 8 << 20
                or any(row["blocks"] > 256 or row["ssa_names"] > 2048 for row in per_function)):
            raise AssertionError("slot fixture crosses an unrelated independent limit")
        scalar = deepcopy(document)
        scalar["functions"][0]["params"] = []
        scalar["functions"][0]["blocks"][0]["params"] = []
        # This existing VM option is within its unchanged 1..256 contract.
        # Its explicit depth matches the actual acyclic input, not a new VM cap.
        execution = execute_program(scalar, "f0", [], max_call_depth=expected_functions)
        if execution["result"] != expected:
            raise AssertionError("slot fixture independent execution differs")
        rows.append({"case": "slots-" + kind + "-" + str(count), "slot_kind": kind,
            "slot_count": count, "source_sha256": sha256(source).hexdigest(), "source_bytes": len(source),
            "core_sha256": checked.sha256, "core_nodes": count_nodes(document),
            "canonical_bytes": len(checked.canonical_bytes), "functions": len(functions),
            "blocks": len(blocks), "instructions": len(operations), "calls": calls,
            "per_function": per_function, "expected_result": expected, "general_core": "accepted",
            "reference_result": execution,
            "selfhost_profile_expected": "accepted" if count <= (MAX_FUNCTIONS if kind == "functions" else MAX_BLOCKS) else "slot_limit_rejected",
            "retained_slot_profile_expected": "accepted" if count <= (MODULE_MAX_FUNCTIONS if kind == "functions" else MODULE_MAX_BLOCKS) else "slot_limit_rejected",
            "scalar_reference_change": "remove three unused borrowed entry parameters; all operations and control flow unchanged"})
    rows.extend(block_definition_capacity_reference())
    return rows


def qualify_slot_capacity(directory, label, compiler, checks, reference, *,
                          function_limit=MAX_FUNCTIONS, block_limit=MAX_BLOCKS):
    """Use actual supplied compiler bytes; profile expectations never alter it.

    The retained 128/1536 choice is for separately pinned old-parent controls,
    not permission to give a module producer a new source/image identity.
    """
    from tools.qualify_hia_selfhost import (INVALID, NO_SPACE, compile_stage, invoke,
                                          inspect_selfhost_object, digest)
    if (function_limit, block_limit) not in ((MAX_FUNCTIONS, MAX_BLOCKS),
                                            (MODULE_MAX_FUNCTIONS, MODULE_MAX_BLOCKS)):
        raise ValueError("slot qualification accepts only the current or retained slot profile")
    observations = []
    refs = {row["case"]: row for row in reference["observations"]}
    for kind, count in slot_capacity_cases():
        source, expected = (function_slot_capacity_source(count) if kind == "functions"
                            else block_slot_capacity_source(count))
        ref = refs["slots-" + kind + "-" + str(count)]
        if sha256(source).hexdigest() != ref["source_sha256"] or expected != ref["expected_result"]:
            raise AssertionError("slot native input differs from its independent reference")
        case = label + "-slots-" + kind + "-" + str(count)
        limit = function_limit if kind == "functions" else block_limit
        if count > limit:
            # The block chain reaches the first out-of-range jump target
            # before defining it. edge() must reject this exact path with 18.
            result, _ = invoke(directory, case, compiler, source, workspace_fill=0xa7)
            checks[case + "-refusal"] = (result.get("status") == "returned"
                and result.get("core_u32") == INVALID and result.get("source_unchanged") is True
                and result.get("output_unchanged") is True
                and result.get("workspace_header", {}).get("40") == (2 if kind == "functions" else 18)
                and (kind == "functions" or result.get("workspace_header", {}).get("80") == block_limit))
            observations.append(result)
            continue
        image, build = compile_stage(directory, case, compiler, source, workspace_fill=0xa7)
        header = build["workspace_header"]
        checks[case + "-counts"] = (header["1024"] == ref["functions"]
            and header["80"] == ref["blocks"] and header["112"] == ref["instructions"]
            and header["248"] == ref["core_nodes"])
        observations.append(build)
        run, _ = invoke(directory, case + "-run", image, b"", capacity=0, workspace_size=0)
        checks[case + "-behavior"] = (run.get("status") == "returned"
            and run.get("core_u32") == expected and run.get("source_unchanged") is True)
        observations.append(run)
        if count == limit:
            obj, obj_build = compile_stage(directory, case + "-elf", compiler,
                source.replace(b"v8 selfhost\n", b"v8 selfhost_elf\n", 1), output_extension=".o")
            inspection = inspect_selfhost_object(obj.read_bytes())
            checks[case + "-elf-text"] = inspection["text_sha256"] == digest(image.read_bytes())
            observations.append({**obj_build, "object_inspection": inspection})
            short, _ = invoke(directory, case + "-short-output", compiler, source,
                              capacity=build["produced_bytes"] - 1, workspace_fill=0xa7)
            checks[case + "-preflight"] = (short.get("status") == "returned"
                and short.get("core_u32") == NO_SPACE and short.get("output_unchanged") is True
                and short.get("source_unchanged") is True
                and short.get("workspace_header", {}).get("224") == header["224"])
            observations.append(short)
    # This separate input is split at this compiler's actual selected limit.
    # The extra function's first definition, rather than an earlier edge,
    # must be the event that rejects the additional block with error 11.
    source, expected = block_definition_overflow_source(block_limit)
    name = "slots-block-definition-" + str(block_limit + 1)
    ref = refs[name]
    if sha256(source).hexdigest() != ref["source_sha256"] or expected != ref["expected_result"]:
        raise AssertionError("definition-overflow input differs from its independent reference")
    case = label + "-" + name
    result, _ = invoke(directory, case, compiler, source, workspace_fill=0xa7)
    checks[case + "-refusal"] = (result.get("status") == "returned"
        and result.get("core_u32") == INVALID and result.get("source_unchanged") is True
        and result.get("output_unchanged") is True
        and result.get("workspace_header", {}).get("40") == 11
        and result.get("workspace_header", {}).get("80") == block_limit)
    observations.append(result)
    return observations
