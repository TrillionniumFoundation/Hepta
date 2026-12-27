"""Real changed Core pages. A local approval never authorizes replacement."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bridge as b
from bridge import need,q,sha,pretty


def run():
    args,c,prior,reference,previous=b.setup()
    import offline,model,compose,runpy
    from hepta.hia_program import verify_program,HIAProgramRejected
    from pipeline import PINS
    controls=runpy.run_path(str(Path(compose.__file__).resolve().with_name("controls.py")))
    ctrl,identity=b.kernel()
    raw,prior_pages=offline.load()
    doc=compose.snapshot(raw)
    h=b.facts(doc)
    status,w,pages,_=b.split(ctrl,h,raw)
    cut=q(w,0)
    sizes=(cut,len(doc["functions"])-cut)
    need(status==0 and [sha(h),sha(w),*map(sha,pages)]==PINS["general"][:4],"same new split")
    approved=[verify_program(p) for p in pages]
    canonical=b.receipt(doc,approved)
    need(sha(canonical)==PINS["general"][4] and b.accept(ctrl,h,w,canonical)[0]==0,"formal result")
    # Even an alternate, previously admitted decomposition of the same logical
    # program cannot stand in for the selected pages in this admission record.
    legacy=[verify_program(p) for p in prior_pages]
    blocked,old_cost=b.accept(ctrl,h,w,b.receipt(doc,legacy))
    need(blocked==25,"stale plan")
    cases={}
    codes={"different_formal":28,"wrong_import_effect":27,"fake_loan_declaration":28,"changed_trap":28,
           "independent_change":28,"wrong_order":25,"different_module":28,"duplicate_global_owner":28,"duplicate_owner_only":25}
    caseset=[*controls["cases"](),(1,"duplicate_owner_only","accepted","global owner",None)]
    for side,label,want,why,fn in caseset:
        page=approved[side].as_dict()
        fs=page["functions"]
        table={f["name"]:f for f in fs}
        if label=="duplicate_owner_only":
            need(fs[0]["name"]=="A_135","no local caller")
            fs[0]["name"]="handoff"
        else:
            controls["mutate"](label,table)
        if label=="different_module":
            page["module"]="different"
        if label=="wrong_order":
            fs[1:3]=fs[1:3][::-1]
        alt=model.wire(page)
        need(alt!=pages[side],"active page "+label)
        try:
            changed=verify_program(alt)
        except HIAProgramRejected as exc:
            need(exc.code==want,"local core refusal "+label)
            cases[label]=dict(side=side,alternate=sha(alt),core=exc.code,hia=None)
        else:
            need(want=="accepted" and not fn and changed.canonical_bytes==alt,"formal mutant "+label)
            formal=list(approved)
            formal[side]=changed
            receipt=b.receipt(doc,formal)
            code,cost=b.accept(ctrl,h,w,receipt)
            need(code==codes[label],"HIA acceptance "+label+" got "+str(code))
            try:
                compose.glue(raw,[p.canonical_bytes for p in formal],sizes)
            except model.Denied as e:
                need(str(e)==why,"independent refusal "+label)
            else:
                raise ValueError("missed mutation "+label)
            cases[label]=dict(side=side,alternate=sha(alt),core=want,hia=code,steps=cost,independent=why)
    c.parent.checkout(c.h)
    return dict(controller=identity,source=sha(raw),pages=list(map(sha,pages)),cases=cases,
                previous_split=dict(pages=list(map(sha,prior_pages)),hia=blocked,steps=old_cost),
                object_emitted=False,object_executed=False)

if __name__=="__main__":
    sys.stdout.buffer.write(pretty(run()))
