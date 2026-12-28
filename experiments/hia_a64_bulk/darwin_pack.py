"""Export the four AArch64 owner bodies and canonical arguments for a native Darwin adapter."""
from pathlib import Path
from struct import pack
import argparse
import lzma
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from run_bulk import need,pin,canonical
import bulk_cases as cases

ROLES = (8,12,13,14)


def packet(root):
    sys.path.insert(0,str(root))
    from plan import r
    import bulk_route as route
    programs = route.programs(root,r)
    bodies = {str(k):r.n.encoding.reference(r.wide.admit(programs[k])) for k in ROLES}
    entries = dict(roles={k:dict(sha256=pin(raw),size=len(raw)) for k,raw in bodies.items()},
                   files={key:cases.filename(key) for key in cases.SIZES},catalog=cases.CATALOG,
                   labels=list(cases.READS),actors={k:t[0] for k,t in cases.READS.items()})
    raws = [canonical(entries),*bodies.values(),cases.files(root)["unit"]]
    raws.extend(cases.wire(cases.args(label)) for label in cases.READS)
    return b"".join(pack("<I",len(raw))+raw for raw in raws),entries


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    args = p.parse_args()
    data,info = packet(args.root.resolve(strict=True))
    encoded = lzma.compress(data,preset=6)
    with args.output.open("xb") as f:
        f.write(encoded)
    print(info["roles"])
    print(len(data),pin(data),len(encoded),pin(encoded))
