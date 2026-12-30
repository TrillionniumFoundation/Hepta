# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Validate four immutable objects as bytes, never run the corresponding applications."""
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import analysis
import measure
import account


def verify(root,runtime,core,owned,typed,wide,history,events,exe,tmp):
    sys.path[1:1] = [str(p) for p in (owned,root,core)]
    import compile_filters as c
    from hepta.hia_agent_assembly import assemble_program
    c.pin(owned/"verify.py","c56ff220a606d90c571b20a1b633e3d97cacf7eceed80e554681fad434aed332")
    c.pin(owned/"model_owned.py","f53997f0f5ad07bc986f168668e44caa66999f76cabfe1c42741cd65301f05f6")
    c.pin(root/"hepta/hia_program_runtime.py","db118314608168799a0d2c1210cec04ba38981a329e8da6cf4debcd07b267aa0")
    helper = runpy.run_path(str(owned/"verify.py"))
    _,model = helper["independent"](typed,wide,c)
    ledger = c.pin(history,"24f4e4842e4acafa180a5bdb3dc18c49760ee605de1f776683ba665afd212499")
    records = list(map(json.loads,ledger.splitlines()))
    facts = c.pin(events,
                  "484d51d061bed336ff50ce8777f1072e69ed5977ea36b8d27facefcbec3e74ee")
    earlier = {item["index"]:item for item in map(json.loads,facts.splitlines())}
    result = {}
    for i in [238,242,247,564]:
        row = records[i]
        previous = earlier.get(i,{})
        if previous:
            c.need(previous["source"] == row["source"] and previous["path"] == row["path"],"history")
        program = assemble_program(c.pin(runtime/row["path"],row["source"]))
        c.need(row["core"] == c.digest(program.canonical_bytes),"input")
        result[str(i)] = analysis.analyze(program.as_dict(),previous.get("checks",[]),model,row["object"])
    return dict(static=result,quota_arithmetic=account.check(),
                synthetic=measure.measure(c,exe,model,tmp),executed_runtime_objects=False)


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        inputs = [Path(value).resolve(strict=True) for value in sys.argv[1:]]
        print(json.dumps(verify(*inputs,Path(tmp)),indent=2,sort_keys=True))
