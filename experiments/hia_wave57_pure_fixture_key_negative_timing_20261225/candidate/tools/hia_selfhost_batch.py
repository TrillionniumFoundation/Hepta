"""Batch independent straight-line VM witnesses without embedding input values.

Only qualification fixtures are transformed. Every operand remains loaded from
caller bytes and every result remains separately observable in the output.
Identical typed scalar constants may share an SSA definition after byte-offset
relocation; no load, arithmetic operation, store or call is removed.
"""
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
import json


def _constant_identity_key(typ, attrs):
    """Exact former sorted-JSON equality, without encoding bounded integer singletons.

    Only fixture dictionary keys change representation. The fallback still
    performs the original JSON serialization (including its exceptions).
    The fallback canonical-text collision check also preserves equality for
    any JSON-serializable non-exact input that happens to emit the same
    bounded-integer singleton, although the syntax parser returns plain JSON.
    """
    if type(attrs) is dict and len(attrs) == 1:
        key, value = next(iter(attrs.items()))
        if (type(key) is str and key == "value" and type(value) is int
                and -(1 << 64) <= value < (1 << 64)):
            return (typ, "int", value)
    encoded = json.dumps(attrs, sort_keys=True)
    prefix = '{"value": '
    if encoded.startswith(prefix) and encoded.endswith("}"):
        digits = encoded[len(prefix):-1]
        if len(digits) <= 21:
            try:
                value = int(digits)
            except ValueError:
                pass
            else:
                if -(1 << 64) <= value < (1 << 64) and str(value) == digits:
                    return (typ, "int", value)
    return (typ, "json", encoded)


def batch_cases(cases, maximum=12):
    from hepta.hia_agent_assembly import (_parse_assembly_document,
                                         _render_assembly_document)
    groups, documents, layouts = defaultdict(list), {}, {}
    for case in cases:
        source = case["source"]
        if source not in documents:
            # These are mutable syntax fixtures, not admitted programs. The
            # final wrapper is independently assembled and executed below the
            # caller's reference boundary before any native compiler is built.
            document = _parse_assembly_document(source.encode())
            instructions = document["functions"][0]["blocks"][0]["ops"]
            helper_key = sha256(json.dumps(document["functions"][1:],sort_keys=True).encode()).hexdigest()[:12]
            documents[source] = (document, helper_key,
                sum(len(op["out"]) for op in instructions), len(instructions))
        document, helper_key, _, _ = documents[source]
        groups[case.get("batch_group",case["program"]) + "-" + helper_key].append(case)
    result = []
    for name, group in groups.items():
        chunks=[]
        start=0
        while start<len(group):
            chunk=[];definitions=4;instructions_count=1
            for case in group[start:start+maximum]:
                _, _, additional, count = documents[case["source"]]
                if definitions+additional>2048 or instructions_count+count>8192:
                    break
                chunk.append(case);definitions+=additional;instructions_count+=count
            if not chunk:raise ValueError("one witness exceeds the unchanged native profile capacity")
            chunks.append(chunk);start+=len(chunk)
        for batch_index,chunk in enumerate(chunks):
            original = documents[chunk[0]["source"]][0]
            fn = original["functions"][0]
            ops,serial,source_base,output_base = [],3,0,0
            constants = {}
            for case in chunk:
                document = documents[case["source"]][0]
                entry = document["functions"][0]
                if len(entry["blocks"]) != 1 or entry["params"] != fn["params"] or entry["returns"] != ["u32"]:
                    raise ValueError("batching requires a compatible straight-line public entry")
                if document["functions"][1:] != original["functions"][1:] or entry["effects"] != fn["effects"]:
                    raise ValueError("batching cannot change helper or effect identity")
                instructions = entry["blocks"][0]["ops"]
                if case["source"] not in layouts:
                    # This metadata belongs only to this call's fresh syntax
                    # documents. It is not an admitted Core or a VM result.
                    offsets, uses = {}, defaultdict(int)
                    for op in instructions:
                        if op["op"] == "buffer.load": offsets[op["args"][1]] = "input"
                        if op["op"] == "buffer.store": offsets[op["args"][1]] = "output"
                        for argument in set(op["args"]): uses[argument] += 1
                    definitions = {p["name"]:op for op in instructions for p in op["out"]}
                    for index in offsets:
                        defining = definitions[index]
                        if defining["op"] != "const" or defining["out"][0]["type"] != "usize" or uses[index] != 1:
                            raise ValueError("fixture buffer indices must be unshared constant usize values")
                    instruction_layouts = []
                    for op in instructions:
                        # JSON scalars are immutable; nested unknown attributes
                        # still need independent copies and full later admission.
                        shallow = all(type(value) in (str, int, float, bool, type(None))
                                      for value in op["attrs"].values())
                        key = None
                        if op["op"] == "const" and len(op["out"]) == 1 and op["out"][0]["name"] not in offsets:
                            key = _constant_identity_key(op["out"][0]["type"], op["attrs"])
                        instruction_layouts.append((shallow, key))
                    layouts[case["source"]] = offsets, instruction_layouts
                offsets, instruction_layouts = layouts[case["source"]]
                names={"v0":"v0","v1":"v1","v2":"v2"}
                for instruction, (shallow, key) in zip(instructions, instruction_layouts):
                    # The parser gives outputs only immutable name/type text.
                    # Detach the containers we rename, retain a full copy of
                    # arbitrary attributes, and build fresh arguments once.
                    op=instruction.copy()
                    op["out"]=[output.copy() for output in instruction["out"]]
                    op["attrs"]=instruction["attrs"].copy() if shallow else deepcopy(instruction["attrs"])
                    op["args"]=[names[v] for v in instruction["args"]]
                    for old,out in zip(instruction["out"],op["out"]):
                        fresh="v"+str(serial);serial+=1
                        names[old["name"]]=fresh;out["name"]=fresh
                        if old["name"] in offsets:
                            op["attrs"]["value"] += source_base if offsets[old["name"]]=="input" else output_base
                    if op["op"] == "const" and len(op["out"]) == 1:
                        if key is None:
                            key = _constant_identity_key(op["out"][0]["type"], op["attrs"])
                        if key in constants:
                            names[instruction["out"][0]["name"]] = constants[key]
                            serial -= 1
                            continue
                        constants[key] = op["out"][0]["name"]
                    ops.append(op)
                source_base+=len(bytes.fromhex(case["source_hex"]))
                output_base+=len(bytes.fromhex(case["expected_hex"]))
            zero="v"+str(serial)
            ops.append({"op":"const","args":[],"out":[{"name":zero,"type":"u32"}],"attrs":{"value":0}})
            block={**fn["blocks"][0],"ops":ops,"term":{"op":"ret","values":[zero]}}
            updated={**original,"functions":[{**fn,"blocks":[block]},*original["functions"][1:]]}
            # Spelling an intermediate fixture grants no Core authority. Every
            # final batched source still goes through its complete public Core
            # admission and independent VM observation in independent_reference.
            source=_render_assembly_document(updated)
            result.append({**chunk[0],"id":name+"-batch-"+str(batch_index)+"-sample",
                "program":name+"-batch-"+str(batch_index),"source":source,
                "source_hex":"".join(c["source_hex"] for c in chunk),
                "initial_hex":"".join(c["initial_hex"] for c in chunk),
                "expected_hex":"".join(c["expected_hex"] for c in chunk),
                "fixture_transform": "rebase-input/output-byte-indices; share-identical-typed-constants-only",
                "input_cases":[{"id":c["id"],"source_hex":c["source_hex"],"expected_values":c["expected_values"]} for c in chunk]})
    return result
