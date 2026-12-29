"""Generate fully live private scalar calls from grouped records or primitive Core."""
from pathlib import Path
import json
import sys

sys.path[:0] = [str(Path(__file__).resolve().parent.parent/"frames"), str(Path.cwd())]
from fields import row, unpack, encode, digest, verify_program, invoke, need, FIRST, SECOND


def op(kind, args, out, typ, **attrs):
    return dict(args=args, attrs=attrs, op=kind, out=[row(out, typ)])


def function(name, params, ops, result, typ):
    block = dict(id="start", params=params, ops=ops, term=dict(op="ret", values=[result]))
    return dict(blocks=[block], effects=[], entry="start", name=name, params=params, returns=[typ])


def example(width, typ="u64", grouped=True, sites=1, distinct=False):
    types = []
    names = ["a"+str(i) for i in range(width)]
    scalars = [row(n, typ) for n in names]
    params = []
    body = []
    caller = []
    pairs = [row("x", typ), row("y", typ)]
    actuals = ["x" if i%3 == 1 else "y" for i in range(width)]
    if distinct:
        actuals = ["x","y"]
        for i in range(2,width):
            label = "slot"+str(i)
            caller.append(op("int.add.wrap", [actuals[-1],"x"], label, typ))
            actuals.append(label)
    args = []
    if grouped:
        for i in range(0, width, 64):
            group = "G"+str(i)
            slot = "p"+str(i)
            subset = scalars[i:i+64]
            types.append(dict(name=group, kind="record", params=[], fields=subset))
            params.append(row(slot, group))
            body.append(unpack(slot, subset))
            caller.append(op("record.make", actuals[i:i+64], slot, group))
            args.append(slot)
    else:
        params, args = scalars, actuals
    acc = names[0]
    for i, name in enumerate(names[1:], 1):
        dst = "r"+str(i)
        kind = ("int.add.wrap", "int.sub.wrap", "bit.xor")[i%3]
        body.append(op(kind, [acc, name], dst, typ))
        acc = dst
    helper = function("combine", params, body, acc, typ)
    for i in range(sites):
        label = "v"+str(i)
        values = args if grouped or not i%2 else args[::-1]
        caller.append(op("call", values, label, typ, function="combine"))
        if i:
            name = "join"+str(i)
            caller.append(op("int.add.wrap", [prev, label], name, typ))
            label = name
        prev = label
    outer = function("reduce_inputs", pairs, caller, prev, typ)
    doc = dict(module="wide_case", functions=[helper,outer])
    if grouped:
        doc.update(schema="hepta.hia.composite.v4", types=types)
    else:
        doc.update(schema="hepta.hia.program.v8", exports=["reduce_inputs"])
    return encode(doc)
