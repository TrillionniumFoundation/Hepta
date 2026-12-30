# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Independent typed Core check of local renaming and entry placement."""


def reorder(program):
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    doc = program.as_dict()
    for fn in doc["functions"]:
        ids = {}
        labels = {}
        entry = fn["entry"]
        blocks = fn["blocks"]
        first, = [block for block in blocks if block["id"] == entry]
        blocks.remove(first)
        blocks.insert(0,first)

        def label(key):
            return labels.setdefault(key,f"b{len(labels)}")

        def bind(value):
            old = value["name"]
            if old in ids:
                raise ValueError("duplicate value")
            ids[old] = value["name"] = f"v{len(ids)}"

        def edge(t):
            t["target"] = label(t["target"])
            t["args"] = [ids[x] for x in t["args"]]

        fn["entry"] = label(entry)
        for p in fn["params"]:
            bind(p)
        for i, block in enumerate(blocks):
            block["id"] = label(block["id"])
            for p in block["params"]:
                if i == 0:
                    p["name"] = ids[p["name"]]
                else:
                    bind(p)
            for op in block["ops"]:
                op["args"] = [ids[x] for x in op["args"]]
                for v in op["out"]:
                    bind(v)
            term = block["term"]
            if term["op"] == "branch":
                term["cond"] = ids[term["cond"]]
                edge(term["then"])
                edge(term["else"])
            elif term["op"] == "jump":
                edge(term)
            elif term["op"] == "ret":
                term["values"] = [ids[x] for x in term["values"]]
            else:
                raise ValueError("terminator")
        if len(labels) != len(blocks) or len(set(ids.values())) != len(ids):
            raise ValueError("mapping")
    source = render_assembly(doc).encode()
    if assemble_program(source).as_dict() != doc:
        raise ValueError("round trip")
    return source
