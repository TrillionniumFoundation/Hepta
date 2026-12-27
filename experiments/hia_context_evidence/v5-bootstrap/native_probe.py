"""Observe actual machine plan owner and actual Core lowering, with fallback trapped."""
import contextlib
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
checkout=Path(sys.argv[1]).resolve(strict=True)
sys.path.insert(0,str(checkout))
import tools,tests
if len(sys.argv)==5:
    # Two files from the child commit, imported separately atop its parent.
    tools.__path__=[sys.argv[4],*tools.__path__]
    tests.__path__=[sys.argv[4],*tests.__path__]
from tools import hia_plan_text as p
from tests.test_hia_plan_text import changed,FLOW,LOANS,SOURCE,BORROW
from tests.test_hia_core_lowering_native import selected_guard
from hepta.hia_core_lowering_native import NativeCoreLowering
from hepta.hia_machine_plan_native import NativeMachinePlan
from hepta import hia_machine_plan as owner

owners=[(NativeCoreLowering,"invoke"),(NativeMachinePlan,"validate"),(NativeMachinePlan,"witness")]
def observe(cls,name,counts):
    original=getattr(cls,name)
    def handler(this,*args,**kwargs):
        counts[name]+=1
        if name=='invoke':
            counts[args[0]]+=1
        return original(this,*args,**kwargs)
    return patch.object(cls,name,handler)

compiled={}
cases=[("reorder",FLOW,changed()),("loans",LOANS,p.template(LOANS)),
       ("caller",SOURCE,p.template(SOURCE)),("borrowed",BORROW,p.template(BORROW,borrowed=(("length",1024),)))]
for name,src,data in cases:
    raw,receipt=p.build(src,data)
    compiled[name]=(raw,receipt)

with contextlib.ExitStack() as stack:
    counts=Counter()
    stack.enter_context(selected_guard(Path(sys.argv[2])))
    stack.enter_context(patch.dict(os.environ,{"HEPTA_HIA_MACHINE_PLAN_MANIFEST":sys.argv[3]}))
    for attr in ("_reference_validate_plan","_reference_register_assignment_witness"):
        stack.enter_context(patch.object(owner,attr,side_effect=AssertionError("host fallback")))
    for cls,name in owners:
        stack.enter_context(observe(cls,name,counts))
    for name,src,data in cases:
        counts.clear()
        raw,receipt=p.build(src,data)
        before,record=compiled[name]
        assert raw==before
        for field in ("machine_plan","frames","limits","borrowed_exports"):
            assert receipt[field]==record[field]
        for field in ("nodes","rel32_fixups","object_sha256","machine_plan_sha256"):
            assert receipt["mapping"][field]==record["mapping"][field]
        n=receipt["mapping"]["node_count"]
        assert counts["_Function.operation"]==n*2
        assert counts["validate"]>0 and counts["witness"]>0 and counts["_Function.render"]>0
        print(json.dumps(dict(case=name,body_bytes=receipt["mapping"]["machine_text_bytes"],nodes=n,
                         object_sha256=sha256(raw).hexdigest(),calls=dict(sorted(counts.items())))),flush=True)
    conflict=changed().replace(b"flag r12",b"flag rbx")
    counts.clear()
    try:
        p.build(FLOW,conflict)
    except owner.MachinePlanRejected:
        pass
    else:
        raise AssertionError("accepted conflict")
    choices=p.placements(FLOW,conflict,"choose","flag")["admissible"]
    assert choices==["stack","r12","r13","r14","r15"] and counts["validate"]>=9
    print(json.dumps(dict(case="conflict",admissible=choices,calls=dict(counts))),flush=True)
