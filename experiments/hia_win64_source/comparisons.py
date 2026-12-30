# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Test-only conversion of pinned, previously checked plans to ordinary SSA."""
from cases import corpus,function
from fixtures import fixtures,parts,need,CC


def spelling(name,n,ops):
    values={f"r{k+1}":f"a{k}" for k in range(n)}
    body=[]
    flags=None
    def define(expr,typ="u32"):
        label=f"v{len(body)}"
        body.append(f"  {label}:{typ} = {expr}")
        return label
    for i,(op,d,*rest) in enumerate(ops):
        if op=="lit":
            # In two 128-step stress plans every overwritten literal is dead.
            # Do not count the overwritten constants against the separate SSA limit.
            if i+1<len(ops) and ops[i+1][:2]==["lit",d]:
                continue
            values[d]=define(f"const {int(rest[0],16)}")
            continue
        if op=="inv":
            values[d]=define(f"bit.not({values[d]})")
            continue
        arg,=rest
        b=values[arg]
        if op=="mov":
            values[d]=b
            continue
        a=values[d]
        if op in CC:
            x,y=flags
            cond=define(f"compare.{op[1:]}({x},{y})","bool")
            values[d]=define(f"select({cond},{b},{a})")
            continue
        if op in ("cmp","sub"):
            flags=a,b
            if op=="cmp":
                continue
        opcode={"add":"int.add.wrap","sub":"int.sub.wrap","mul":"int.mul.wrap",
                "and":"bit.and","ior":"bit.or","xor":"bit.xor"}[op]
        values[d]=define(f"{opcode}({a},{b})")
        if op=="add":
            flags=values[d],a
        elif op!="sub":
            flags=None
    body.append(f"  ret({values['r0']})")
    return function(name,n,body)


def suite(reg):
    plans={}
    for raw in fixtures(reg):
        name,n,ops=parts(raw)
        plans[name]=(raw,n,ops)
    for source in corpus():
        if b"exports(flow_saturate)\n" in source:
            # Already supplied as an independently authored branch-and-return program.
            yield source,plans.pop("flow_saturate")[0],"flow"
        else:
            yield source,None,"flow"
    need(len(plans)==19,"plan inventory")
    for name,(raw,n,ops) in plans.items():
        yield spelling(name,n,ops),raw,"plan-derived"
