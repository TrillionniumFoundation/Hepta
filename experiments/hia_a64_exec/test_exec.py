"""Mutation checks for both installation phases, images, failed links and task receipts."""
from pathlib import Path
from copy import deepcopy
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import verify_exec as check


def refuse(fn,*args):
    try:
        fn(*args)
    except ValueError:
        return 1
    raise AssertionError("unexpected acceptance in "+fn.__name__)


def run():
    count = 0
    rows,subjects,docs = check.retained()
    first = docs[0]
    for i,row in enumerate(rows):
        for j in (1,2,3,4,5,6,7,8,9):
            copy = rows.copy()
            copy[i] = row.copy()
            copy[i][j] = row[j]+1 if type(row[j]) is int else "0"*64
            count += refuse(check.inventory,copy,subjects,first["plan"])
    for key,row in subjects.items():
        for j,item in enumerate(row):
            bad = subjects.copy()
            bad[key] = row.copy()
            bad[key][j] = item+1 if type(item) is int else "0"*64
            count += refuse(check.inventory,rows,bad,first["plan"])

    for doc in docs:
        def deny(d):
            return refuse(check.validate,d,rows,subjects)

        for i,(ns,flag) in enumerate(doc["samples"]):
            for pair in ([0,flag],[ns,flag^1]):
                samples = doc["samples"].copy()
                samples[i] = pair
                count += deny(dict(doc,samples=samples))
        for name,row in doc["plan"]["images"].items():
            for i,v in enumerate(row):
                bad = deepcopy(doc)
                bad["plan"]["images"][name][i] = v+1 if type(v) is int else "0"*64
                count += deny(bad)
        for key in ("active","full","replay"):
            for field,value in (("bytes",1),("sha256","bad")):
                bad = deepcopy(doc)
                bad["suite"][key][field] = value
                count += deny(bad)
        for key in doc["suite"]["controls"]:
            bad = deepcopy(doc)
            bad["suite"]["controls"][key] = 0
            count += deny(bad)
        for key in ("cleanup_confirmed","pin_rechecked"):
            bad = deepcopy(doc)
            bad["device"][key] = False
            count += deny(bad)
        bad = deepcopy(doc)
        bad["samples"][159:] = bad["samples"][115:159]
        count += deny(bad)
        count += refuse(check.fresh,doc,doc)
    import verify_math
    for receipt in verify_math.retained(check.TASKS):
        count += refuse(verify_math.fresh,receipt,receipt)
        for i,row in enumerate(receipt["rows"]):
            for j in range(10):
                bad = deepcopy(receipt)
                old = row[j]
                bad["rows"][i][j] = old+1 if type(old) is int else "altered"
                count += refuse(verify_math.validate,bad)
            for j in (0,1):
                bad = deepcopy(receipt)
                bad["samples"][i][j] = int(not bad["samples"][i][j])
                count += refuse(verify_math.validate,bad)
        for key in ("cleanup_confirmed","pin_rechecked"):
            bad = deepcopy(receipt)
            bad["device"][key] = False
            count += refuse(verify_math.validate,bad)
    print("PASS",count,"negative task, installation and physical evidence checks")


if __name__=="__main__":
    run()
