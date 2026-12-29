"""Check rejection of altered inputs, roles, state transfers and device observations."""
from copy import deepcopy
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import verify_roles as verify


def refuse(call,*args):
    try:
        call(*args)
    except ValueError:
        return 1
    raise AssertionError("accepted alteration in "+call.__name__)


def change(v):
    if type(v) is int:
        return v+1
    if isinstance(v,str):
        return "X"+v[1:]
    if v is None:
        return "missing"
    raise ValueError("unhandled field")


def tests():
    rows,subjects,checks,docs = verify.retained()
    count = 0
    plan = docs[0]["plan"]
    for i,row in enumerate(rows):
        for j,v in enumerate(row):
            other = rows.copy()
            other[i] = row.copy()
            other[i][j] = change(v)
            count += refuse(verify.inventory,other,subjects,checks,plan)
    for name,record in subjects.items():
        for j,item in enumerate(record):
            other = subjects.copy()
            other[name] = record.copy()
            other[name][j] = change(item)
            count += refuse(verify.inventory,rows,other,checks,plan)
    for name,items in checks.items():
        for label,sample in items.items():
            def wrong(field,value):
                altered = checks.copy()
                altered[name] = dict(items)
                altered[name][label] = {**sample,field:value}
                return refuse(verify.inventory,rows,subjects,altered,plan)
            for field in ("rc","steps","prior","patches","changed_lines","changed_sha256"):
                count += wrong(field,change(sample[field]))
            for field in ("result","input","capacity","written_lines"):
                for i,item in enumerate(sample[field]):
                    changed = sample[field].copy()
                    changed[i] = change(item)
                    count += wrong(field,changed)
            for i,region in enumerate(sample["projection"]):
                for j,field in enumerate(region):
                    changed = sample["projection"].copy()
                    changed[i] = region.copy()
                    changed[i][j] = change(field)
                    count += wrong("projection",changed)
    for doc in docs:
        def wrong(d):
            return refuse(verify.validate,d,rows,subjects,checks)
        count += refuse(verify.fresh,doc,doc)
        for i,(n,flag) in enumerate(doc["samples"]):
            for bad in ([0,flag],[n,1-flag]):
                samples = doc["samples"].copy()
                samples[i] = bad
                count += wrong(dict(doc,samples=samples))
        for key in ("pin_rechecked","cleanup_confirmed"):
            bad = deepcopy(doc)
            bad["device"][key] = False
            count += wrong(bad)
        for k in doc["plan"]["images"]:
            bad = deepcopy(doc)
            bad["plan"]["images"][k][1] = "0"*64
            count += wrong(bad)
        for field in ("stream_bytes","stream_sha256"):
            bad = deepcopy(doc)
            bad["suite"][field] = change(bad["suite"][field])
            count += wrong(bad)
    print("PASS",count,"negative role, state and process evidence cases")


if __name__=="__main__":
    tests()
