"""Independent negative controls after matching the original machine bytes."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import model
from model import src


def changes(ops):
    for i, op in enumerate(ops):
        tag = op[0]
        if tag == "cmov.o":
            yield i, (tag,op[1],op[1])
        if tag == "cmov.l":
            yield i, ("cmov.b",*op[1:])
        if tag == "csel.lt":
            yield i, ("csel.lo",*op[1:])
        if tag == "csinc.le":
            yield i, ("csinc.ls",*op[1:])
        if tag == "csel.eq":
            yield i, (tag,op[1],op[3],op[3])
        if tag == "ccmp.ls":
            yield i, (tag,op[1],op[1],op[3])
        if tag == "cmov.a":
            yield i, ("cmov.b",*op[1:])


def witness(key,steps,index,replacement):
    changed = list(steps)
    pc,end,op,origin,line = steps[index]
    changed[index] = (pc,end,replacement,origin,line)
    for cell in src.cells():
        inputs = cell.example()
        words = tuple(map(src.constant,inputs))
        point = src.Cell(words,cell.lu,1)
        got = model.simulate(key,changed,point,{},anchors=False)
        expected = src.ieee(inputs)
        if got != expected:
            return dict(line=line,pc=pc,op=op,replacement=replacement,
                        words=["%016x"%v for v in inputs],correct=expected,wrong=got)
    raise ValueError((key,op,replacement))


def main():
    doc = src.pinned("INTERVAL_SELECTOR.core.json",src.ORIGINAL)
    report = {}
    for key,raw in model.REFERENCES.items():
        steps = model.read(key,bytes.fromhex(raw),model.sequence(key,doc))
        report[key] = [witness(key,steps,i,op) for i,op in changes([t[2] for t in steps])]
        assert len(report[key]) >= 4
    print(json.dumps(report,sort_keys=True,indent=2))


if __name__=="__main__":
    assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
    main()
