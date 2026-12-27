"""Replay fixed compressed JSON source pages without importing Hepta."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import json
import lzma
from model import digest,require,wire
from compose import SIZES,PAGES,REFERENCE,ENTRY,analyze,snapshot,SCHEMA

BASE=Path(__file__).resolve().parent
FILES=("c2e181f6a98593b01e04fedf134ed90e160ed230628143f701f7b5cc8ea53f66",
       "f932ddb14bae674a45a16c0453d12285e91d8ec689636616cd247e694f8889a5")


def load():
    pages=[]
    for i,pin in enumerate(FILES):
        path=BASE/("page-"+str(i+1)+".json.xz")
        require(path.stat().st_size<200000 and path.resolve()==path,"local archive")
        packed=path.read_bytes()
        require(digest(packed)==pin,"compressed projection")
        raw=lzma.decompress(packed,memlimit=32<<20)
        require(digest(raw)==PAGES[i],"projection identity")
        pages.append(raw)
    fns=[f for p,n in zip(pages,SIZES,strict=True) for f in snapshot(p)["functions"][:n]]
    reference=wire(dict(schema=SCHEMA,module="full_handoff",functions=fns))
    require(digest(reference)==REFERENCE,"whole identity")
    return reference,pages


def run():
    raw,pages=load()
    summary,inventory,rows=analyze(raw,pages,SIZES,ENTRY)
    observed=json.loads((BASE/"audit.json").read_bytes())
    general=dict(observed["general"])
    diff=general.pop("differential")
    require(all(summary["counts"][k]==diff[k] for k in ("functions","blocks","instructions","edges",
            "transferred_capabilities","returns","calls")),"reference counts")
    require(general.pop("whole_accepted") is False and general.pop("whole_compared") is False and
            general.pop("whole_rejections")=={"dict":"E_HIA_LIMIT","wire":"E_HIA_LIMIT"} and
            all(observed[k] is False for k in ("execution_authorized","combined_verified_program_issued",
            "backend_invoked","target_invoked")),"authority boundary")
    require(general==summary,"live comparison report")
    return dict(schema="hia.fixed-composition-replay.v1",whole=REFERENCE,functions=len(rows),columns=[
        "name","zero_based_page","body_sha256","flow_sha256","blocks","calls","direct","closure"],
        inventory=inventory,inventory_sha256=digest(wire(inventory)),official_checker_rerun=False)


if __name__=="__main__":
    print(json.dumps(run(),separators=(",",":"),sort_keys=True))
