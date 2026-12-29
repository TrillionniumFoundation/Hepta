"""Recheck a single HIA executable against every product of the two-tool matrix."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import json
import os
import runpy
import sys

HERE = Path(__file__).resolve().parent
CAP = Path.cwd()/"examples/hia_selfhost_capacity"
PROGRAMS = ("2ce8afa4b6c2d7373f527e3efb11d146a4e143c19df57008854a095571849625",
            "67658659e04e696bc7de1c2b28e76eb7e0a06185eccb5945cf5fc551029c8f43")
INDEX = "02493629cfe93b9ce2d04b7f3ac2de50a468e2534341f870850d4493df99f516"


def main(exe):
    a = runpy.run_path(str(HERE/"matrix.py"))
    need,digest,invoke = a["need"],a["digest"],a["invoke"]
    actual_program = digest(exe.read_bytes())
    need(actual_program in PROGRAMS,"unreviewed command")
    a["pinned"](exe,actual_program)
    baseline = json.loads((HERE/"matrix-47b4604.json").read_bytes())
    rows = baseline["records"]
    names = a["inventory"]()
    need(a["record"](rows)==INDEX and [r[0] for r in rows]==names,"frozen index")

    def check(row):
        name,pin,syntax,raw_status,route,products = row
        raw = a["pinned"](Path(name),pin)
        if raw_status:
            need(invoke(exe,raw)==(raw_status,digest(b"")),name+" raw refusal")
        need(products,name+" empty reference")
        for prefix,expected in products:
            request = (b"composite\n" if route=="composite" else b"")+prefix.encode()+raw
            code,actual = invoke(exe,request)
            need(code==0 and actual==expected,name+" "+route+" "+str(code)+" "+actual)
        return len(products)

    ctl = runpy.run_path(str(CAP/"inputs/corpus.py"))
    legacy = runpy.run_path(str(CAP/"legacy/corpus.py"))
    history = json.loads((CAP/"residual/audit.json").read_bytes())
    negatives = ctl["controls"](legacy,CAP,history,exe)
    with ThreadPoolExecutor(max_workers=2) as workers:
        count = sum(workers.map(check,rows))
    need(a["inventory"]()==names and digest(exe.read_bytes())==actual_program,"changed during replay")
    need(count==584 and negatives==74,"coverage")
    return dict(schema="hepta.audit.single-native-cli.v1",revision=a["HEAD"],records=INDEX,
                program=actual_program,program_bytes=exe.stat().st_size,programs_supplied=1,
                files=len(names),identical_artifacts=count,legacy_refusals=negatives,
                preserved_raw_refusals=sum(bool(r[3]) for r in rows),
                prefixes=Counter(r[4] for r in rows),outputs_executed=False,
                scope="Same fixed source corpus and same products. No claim of machine refinement.")


if __name__=="__main__":
    if len(sys.argv)!=2 or not sys.flags.isolated or not sys.dont_write_bytecode or sys.flags.optimize:
        raise SystemExit("use python3 -IB single.py PROGRAM")
    print(json.dumps(main(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
